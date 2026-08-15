from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG_DIR = ROOT / "logs"
API_PORT = 2003
GUI_PORT = 8501
API_URL = f"http://127.0.0.1:{API_PORT}/"
GUI_HEALTH_URL = f"http://127.0.0.1:{GUI_PORT}/_stcore/health"
GUI_URL = f"http://127.0.0.1:{GUI_PORT}"


def _print(msg: str = "") -> None:
    print(msg, flush=True)


def _http_get(url: str, timeout: float = 2.0) -> tuple[int | None, str]:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "AquaSpectral-Launcher/3.0.2"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read(4096).decode("utf-8", errors="replace")
            return int(resp.status), body
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read(4096).decode("utf-8", errors="replace")
        except Exception:
            body = ""
        return int(exc.code), body
    except Exception:
        return None, ""


def _api_ready() -> bool:
    status, body = _http_get(API_URL, timeout=1.5)
    if status != 200:
        return False
    try:
        data = json.loads(body)
        return data.get("service") == "AquaSpectral AI API"
    except Exception:
        return "AquaSpectral AI API" in body


def _gui_ready() -> bool:
    status, body = _http_get(GUI_HEALTH_URL, timeout=1.5)
    return status == 200 and "ok" in body.lower()


def _lan_ip() -> str:
    candidates: list[str] = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(1.0)
        s.connect(("8.8.8.8", 80))
        candidates.append(s.getsockname()[0])
        s.close()
    except Exception:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET, socket.SOCK_STREAM):
            candidates.append(info[4][0])
    except Exception:
        pass
    for ip in candidates:
        if ip and not ip.startswith("127.") and not ip.startswith("169.254.") and ip != "0.0.0.0":
            return ip
    return "127.0.0.1"


def _listener_pids(port: int) -> list[int]:
    if os.name != "nt":
        return []
    try:
        out = subprocess.check_output(
            ["netstat", "-ano", "-p", "tcp"],
            text=True,
            encoding="utf-8",
            errors="ignore",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception:
        return []
    pids: set[int] = set()
    needle = f":{port}"
    for line in out.splitlines():
        if needle not in line or "LISTENING" not in line.upper():
            continue
        parts = line.split()
        if len(parts) >= 5:
            try:
                pids.add(int(parts[-1]))
            except ValueError:
                pass
    return sorted(pids)


def _process_cmdline(pid: int) -> str:
    if os.name != "nt":
        return ""
    ps = (
        "$p=Get-CimInstance Win32_Process -Filter \"ProcessId=%d\" -ErrorAction SilentlyContinue; "
        "if($p){[Console]::Write($p.CommandLine)}" % pid
    )
    try:
        return subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", ps],
            text=True,
            encoding="utf-8",
            errors="ignore",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).strip()
    except Exception:
        return ""


def _is_aquaspectral_process(cmdline: str) -> bool:
    low = cmdline.lower()
    root = str(ROOT).lower()
    return (
        (root and root in low)
        or ("uvicorn" in low and "api_server:app" in low)
        or ("streamlit" in low and "app.py" in low)
    )


def _terminate_pid(pid: int, port: int) -> None:
    _print(f"  Stopping previous AquaSpectral PID {pid} on port {port}...")
    subprocess.run(
        ["taskkill", "/F", "/PID", str(pid)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def _wait_port_free(port: int, timeout_s: float = 8.0) -> bool:
    end = time.monotonic() + timeout_s
    while time.monotonic() < end:
        if not _listener_pids(port):
            return True
        time.sleep(0.25)
    return not _listener_pids(port)


def _stop_existing_aquaspectral(port: int, *, strict_unknown: bool) -> int:
    """Stop AquaSpectral listeners on a port, but never kill an unrelated app."""
    pids = _listener_pids(port)
    if not pids:
        _print(f"  Port {port}: free")
        return 0

    stopped = 0
    unknown: list[tuple[int, str]] = []
    for pid in pids:
        cmdline = _process_cmdline(pid)
        if _is_aquaspectral_process(cmdline):
            _terminate_pid(pid, port)
            stopped += 1
        else:
            unknown.append((pid, cmdline))

    if stopped and not _wait_port_free(port):
        # Re-check because a port can briefly remain while Windows tears down a process.
        remaining = _listener_pids(port)
        remaining_known = []
        for pid in remaining:
            cmdline = _process_cmdline(pid)
            if _is_aquaspectral_process(cmdline):
                remaining_known.append(pid)
        if remaining_known:
            _print(f"[ERROR] Previous AquaSpectral process did not release port {port}: {remaining_known}")
            raise SystemExit(19)

    if unknown:
        _print(f"[ERROR] Port {port} is used by another application; it was NOT terminated.")
        for pid, cmd in unknown:
            _print(f"        PID {pid}: {cmd or 'unknown process'}")
        if strict_unknown:
            _print(f"Close that application or free port {port}, then run AquaSpectral again.")
            raise SystemExit(20)
    elif stopped:
        _print(f"  Port {port}: previous AquaSpectral stopped")
    return stopped

def _tail(path: Path, lines: int = 35) -> str:
    try:
        content = path.read_text(encoding="utf-8", errors="replace").splitlines()
        return "\n".join(content[-lines:])
    except Exception:
        return "(log unavailable)"


def _spawn(label: str, args: list[str], stdout_path: Path, stderr_path: Path) -> subprocess.Popen:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    stdout_f = stdout_path.open("w", encoding="utf-8", errors="replace")
    stderr_f = stderr_path.open("w", encoding="utf-8", errors="replace")
    kwargs: dict = {
        "cwd": str(ROOT),
        "stdout": stdout_f,
        "stderr": stderr_f,
        "stdin": subprocess.DEVNULL,
    }
    if os.name == "nt":
        kwargs["creationflags"] = (
            getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
            | getattr(subprocess, "CREATE_NO_WINDOW", 0)
        )
    try:
        proc = subprocess.Popen(args, **kwargs)
    finally:
        stdout_f.close()
        stderr_f.close()
    _print(f"  {label} PID: {proc.pid}")
    return proc


def _wait_ready(label: str, proc: subprocess.Popen, ready_check, timeout_s: float, stderr_path: Path) -> bool:
    end = time.monotonic() + timeout_s
    while time.monotonic() < end:
        if ready_check():
            _print(f"  {label}: READY")
            return True
        rc = proc.poll()
        if rc is not None:
            _print(f"[ERROR] {label} exited early with code {rc}.")
            _print(f"--- {label} error log ---")
            _print(_tail(stderr_path))
            return False
        time.sleep(0.5)
    _print(f"[ERROR] {label} did not become ready within {int(timeout_s)} seconds.")
    _print(f"--- {label} error log ---")
    _print(_tail(stderr_path))
    return False


def _check_runtime_imports() -> None:
    required = ("fastapi", "uvicorn", "streamlit", "folium", "pandas", "requests", "pycountry")
    failed = []
    for name in required:
        try:
            __import__(name)
        except Exception as exc:
            failed.append(f"{name}: {exc}")
    if failed:
        _print("[ERROR] Python environment import check failed:")
        for item in failed:
            _print(f"  - {item}")
        _print("Run RESET_ENV_V3.bat and then START_AQUASPECTRAL_V3.bat again.")
        raise SystemExit(10)


def main() -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--fresh", action="store_true")
    parser.add_argument("--stop-only", action="store_true")
    args, _ = parser.parse_known_args()

    os.chdir(ROOT)
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    if args.stop_only:
        _print("===============================================================")
        _print(" AquaSpectral AI 3.0.2 - stop existing local services")
        _print("===============================================================")
        total = 0
        for port in (API_PORT, GUI_PORT):
            total += _stop_existing_aquaspectral(port, strict_unknown=False)
        if total:
            _print("AquaSpectral local API/GUI processes stopped.")
        else:
            _print("No AquaSpectral listener was found on ports 2003/8501.")
        return 0

    _print("===============================================================")
    _print(" AquaSpectral AI 3.0.2 - verified API + GUI launcher")
    _print("===============================================================")
    _print(f"Project root : {ROOT}")
    _print(f"Python runtime: {sys.version.split()[0]}")
    _check_runtime_imports()

    # A one-click start must run THIS extracted build, never silently reuse an old copy.
    # The launcher only terminates processes identified as AquaSpectral. Unknown apps are protected.
    if args.fresh:
        _print("Clean restart requested. Checking old AquaSpectral listeners...")
        _stop_existing_aquaspectral(API_PORT, strict_unknown=True)
        _stop_existing_aquaspectral(GUI_PORT, strict_unknown=True)
    else:
        # RUN without --fresh remains conservative, but the packaged BAT files use --fresh.
        _stop_existing_aquaspectral(API_PORT, strict_unknown=True)
        _stop_existing_aquaspectral(GUI_PORT, strict_unknown=True)

    api_out = LOG_DIR / "api.stdout.log"
    api_err = LOG_DIR / "api.stderr.log"
    gui_out = LOG_DIR / "gui.stdout.log"
    gui_err = LOG_DIR / "gui.stderr.log"

    _print(f"Starting FastAPI on 0.0.0.0:{API_PORT}...")
    api_proc = _spawn(
        "API",
        [sys.executable, "-m", "uvicorn", "api_server:app", "--host", "0.0.0.0", "--port", str(API_PORT), "--log-level", "info"],
        api_out,
        api_err,
    )
    if not _wait_ready("API", api_proc, _api_ready, 35.0, api_err):
        return 21

    _print(f"Starting Streamlit on 0.0.0.0:{GUI_PORT}...")
    gui_proc = _spawn(
        "GUI",
        [
            sys.executable, "-m", "streamlit", "run", str(ROOT / "app.py"),
            "--server.address", "0.0.0.0",
            "--server.port", str(GUI_PORT),
            "--server.headless", "true",
            "--server.fileWatcherType", "none",
            "--browser.gatherUsageStats", "false",
        ],
        gui_out,
        gui_err,
    )
    if not _wait_ready("GUI", gui_proc, _gui_ready, 45.0, gui_err):
        if api_proc.poll() is None:
            api_proc.terminate()
        return 22

    lan = _lan_ip()
    _print()
    _print("===============================================================")
    _print(" AQUASPECTRAL IS READY - FRESH V3.0.2 INSTANCE")
    _print(f" GUI localhost : http://127.0.0.1:{GUI_PORT}")
    _print(f" API localhost : http://127.0.0.1:{API_PORT}/docs")
    if lan != "127.0.0.1":
        _print(f" GUI LAN       : http://{lan}:{GUI_PORT}")
        _print(f" API LAN       : http://{lan}:{API_PORT}/docs")
    else:
        _print(" GUI LAN       : No non-loopback IPv4 detected")
        _print(" API LAN       : No non-loopback IPv4 detected")
    _print(" Logs          : .\\logs\\api.stderr.log / gui.stderr.log")
    _print("===============================================================")

    try:
        webbrowser.open(GUI_URL, new=2)
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
