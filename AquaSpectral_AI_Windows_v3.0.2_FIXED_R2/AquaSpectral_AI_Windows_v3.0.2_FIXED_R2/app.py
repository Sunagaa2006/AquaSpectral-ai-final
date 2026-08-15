from __future__ import annotations

import json
import socket
from datetime import datetime, timezone
from pathlib import Path

import folium
import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components

from aquaspectral.algorithms import apply_linear_calibration, classify_quality, compute_indices
from aquaspectral.geo_utils import coordinate_display, decimal_from_direction
from aquaspectral.insights import impurity_proxies, recommendations
from aquaspectral.live_context import live_context, provider_health, fetch_elevation, fetch_industrial_context
from aquaspectral.locations import countries, curated_locations, discover_water_bodies
from aquaspectral.reporting import append_history, build_report_payload, load_history, report_json_bytes
from aquaspectral.satellite import SatelliteError, analyze_location, api_health

ROOT = Path(__file__).resolve().parent
CALIBRATION_PATH = ROOT / 'config' / 'calibration.json'
HISTORY_PATH = ROOT / 'data' / 'analysis_history.jsonl'
DOCS = ROOT / 'docs'

st.set_page_config(
    page_title='AquaSpectral AI 3.0.2 — Global Water Intelligence',
    page_icon='🌊',
    layout='wide',
    initial_sidebar_state='expanded',
)

st.markdown(
    r'''
<style>
:root {--aqua:#53d8ff;--deep:#07111f;--panel:#0b1829;--muted:#91a9bd;--line:rgba(127,185,226,.20);}
[data-testid="stAppViewContainer"]{background:radial-gradient(circle at 14% 0%,#102d48 0,#07111f 38%,#050c16 100%);}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#081524,#0a1728);border-right:1px solid var(--line);}
.block-container{padding-top:1.1rem;max-width:1600px;padding-bottom:2rem;}
.aq-top{display:flex;gap:18px;align-items:center;padding:18px 22px;border:1px solid var(--line);border-radius:22px;background:linear-gradient(135deg,rgba(17,55,90,.91),rgba(6,18,32,.95));box-shadow:0 18px 60px rgba(0,0,0,.24);margin-bottom:12px;}
.aq-logo{width:66px;height:66px;min-width:66px;border-radius:19px;display:flex;align-items:center;justify-content:center;background:linear-gradient(145deg,#50d7ff,#1576b7);box-shadow:0 0 28px rgba(83,216,255,.28);font-size:34px;}
.aq-kicker{font-size:.76rem;color:#74ddff;letter-spacing:.13em;text-transform:uppercase;font-weight:700;}
.aq-title{font-size:2.2rem;line-height:1.08;font-weight:800;color:#f7fbff;margin:3px 0 5px;}
.aq-sub{font-size:.98rem;color:#b8cad8;max-width:980px;}
.live-pill{display:inline-block;padding:5px 10px;border-radius:999px;border:1px solid rgba(89,237,164,.35);background:rgba(31,125,82,.18);color:#8ff0bc;font-size:.75rem;font-weight:700;letter-spacing:.04em;}
.offline-pill{display:inline-block;padding:5px 10px;border-radius:999px;border:1px solid rgba(255,132,132,.35);background:rgba(140,48,48,.18);color:#ffaaaa;font-size:.75rem;font-weight:700;}
.aq-card{border:1px solid var(--line);border-radius:16px;background:linear-gradient(180deg,rgba(14,31,51,.96),rgba(8,20,35,.96));padding:16px;min-height:128px;box-shadow:0 10px 30px rgba(0,0,0,.12);}
.aq-label{color:#8aa6ba;text-transform:uppercase;letter-spacing:.08em;font-size:.72rem;font-weight:700;}
.aq-value{color:white;font-size:1.7rem;font-weight:780;margin:5px 0 2px;}
.aq-note{color:#91a8ba;font-size:.80rem;}
.good{color:#74e7a8}.warn{color:#ffd06e}.bad{color:#ff9090}.cyan{color:#6edbff}
.proof{border-left:3px solid #59d9ff;padding:10px 14px;background:rgba(12,36,57,.72);border-radius:7px;margin:6px 0;}
.small{font-size:.82rem;color:#94aabd}.mono{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;}
hr{border-color:rgba(120,170,210,.16)!important;}
</style>
''',
    unsafe_allow_html=True,
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def local_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            return '127.0.0.1'


@st.cache_data(ttl=30, show_spinner=False)
def satellite_health_cached():
    return api_health()


@st.cache_data(ttl=30, show_spinner=False)
def all_provider_health_cached():
    return provider_health()


@st.cache_data(ttl=90, show_spinner=False)
def run_analysis_cached(lat, lon, altitude, lookback, cloud, radius, allow_nearby):
    return analyze_location(
        lat=float(lat), lon=float(lon), altitude_m=float(altitude),
        lookback_days=int(lookback), max_cloud_pct=int(cloud),
        sample_radius_m=int(radius), allow_nearby_water=bool(allow_nearby),
    )


@st.cache_data(ttl=120, show_spinner=False)
def live_context_cached(lat, lon, industrial_radius_m):
    return live_context(float(lat), float(lon), int(industrial_radius_m))


@st.cache_data(ttl=600, show_spinner=False)
def discover_cached(alpha2, limit):
    return discover_water_bodies(alpha2, limit=int(limit))


def load_calibration() -> dict:
    try:
        return json.loads(CALIBRATION_PATH.read_text(encoding='utf-8'))
    except Exception:
        return {}


def fmt(v, digits=3):
    if v is None:
        return '—'
    try:
        return f'{float(v):.{digits}f}'
    except Exception:
        return str(v)


def risk_class(score: float) -> str:
    return 'good' if score < 40 else ('warn' if score < 70 else 'bad')


def result_card(label: str, value: str, note: str = '', cls: str = ''):
    st.markdown(
        f'<div class="aq-card"><div class="aq-label">{label}</div><div class="aq-value {cls}">{value}</div><div class="aq-note">{note}</div></div>',
        unsafe_allow_html=True,
    )


def build_map(result, context=None):
    m = folium.Map(location=[result.target_lat, result.target_lon], zoom_start=14, tiles=None, control_scale=True)
    folium.TileLayer(
        tiles='https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
        attr='© OpenStreetMap contributors', name='Street Map', overlay=False, control=True,
    ).add_to(m)
    folium.TileLayer(
        tiles='https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
        attr='Esri World Imagery', name='Reference Satellite Basemap', overlay=False, control=True, max_zoom=19,
    ).add_to(m)
    if result.scene.tile_url:
        try:
            folium.TileLayer(
                tiles=result.scene.tile_url,
                attr='Sentinel-2 L2A / Microsoft Planetary Computer',
                name=f'LIVE FETCH scene {result.scene.acquired_utc[:10]}', overlay=True, control=True, opacity=.76,
            ).add_to(m)
        except Exception:
            pass

    popup = (
        f'<b>AquaSpectral target</b><br>{result.target_lat:.6f}, {result.target_lon:.6f}'
        f'<br>Scene: {result.scene.acquired_utc}<br>Item: {result.scene.item_id}'
    )
    folium.Marker(
        [result.target_lat, result.target_lon], popup=popup, tooltip='Analysis target',
        icon=folium.Icon(color='green' if result.center_is_water else 'orange', icon='tint'),
    ).add_to(m)

    for i, sample in enumerate(result.samples):
        if sample.distance_m <= 0.5:
            continue
        state = 'cloud/invalid' if sample.is_cloud else ('water' if sample.is_water else 'non-water')
        color = 'gray' if sample.is_cloud else ('blue' if sample.is_water else 'orange')
        folium.CircleMarker(
            [sample.lat, sample.lon], radius=4, color=color, fill=True, fill_opacity=.85,
            tooltip=f'Sample {i}: {state} • {sample.distance_m:.1f} m',
        ).add_to(m)

    if context:
        industry = (context.get('industrial_context') or {}).get('features') or []
        for f in industry[:15]:
            folium.CircleMarker(
                [f['lat'], f['lon']], radius=5, color='red', fill=True, fill_opacity=.65,
                tooltip=f"Industrial context: {f.get('name')} • {f.get('distance_km')} km",
                popup=f"<b>{f.get('name')}</b><br>{f.get('category')}<br>{f.get('distance_km')} km from target",
            ).add_to(m)
    folium.LayerControl(collapsed=False).add_to(m)
    return m


def build_target_map(lat: float, lon: float, label: str = 'Selected target'):
    m = folium.Map(location=[lat, lon], zoom_start=14, tiles=None, control_scale=True)
    folium.TileLayer(
        tiles='https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
        attr='© OpenStreetMap contributors', name='Street Map', overlay=False, control=True,
    ).add_to(m)
    folium.TileLayer(
        tiles='https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
        attr='Esri World Imagery', name='Satellite Basemap', overlay=False, control=True, max_zoom=19,
    ).add_to(m)
    folium.Marker([lat, lon], tooltip=label, popup=f'<b>{label}</b><br>{lat:.6f}, {lon:.6f}', icon=folium.Icon(color='blue', icon='tint')).add_to(m)
    folium.LayerControl(collapsed=False).add_to(m)
    return m


# Apply a preset selected in the Locations tab before widgets are rendered.
pending = st.session_state.pop('pending_target', None)
if pending:
    st.session_state['lat_abs'] = abs(float(pending['lat']))
    st.session_state['lat_dir'] = 'N' if float(pending['lat']) >= 0 else 'S'
    st.session_state['lon_abs'] = abs(float(pending['lon']))
    st.session_state['lon_dir'] = 'E' if float(pending['lon']) >= 0 else 'W'
    st.session_state['selected_location_name'] = pending.get('name', 'Selected location')
    if pending.get('altitude_m') is not None:
        st.session_state['altitude_m'] = float(pending.get('altitude_m') or 0.0)

st.session_state.setdefault('lat_abs', 11.1085)
st.session_state.setdefault('lat_dir', 'N')
st.session_state.setdefault('lon_abs', 77.3411)
st.session_state.setdefault('lon_dir', 'E')
st.session_state.setdefault('selected_location_name', 'Custom coordinate')
st.session_state.setdefault('altitude_m', 0.0)

online, online_msg = satellite_health_cached()
status_html = '<span class="live-pill">● LIVE SATELLITE API CONNECTED</span>' if online else '<span class="offline-pill">● SATELLITE API OFFLINE</span>'
st.markdown(
    f'''
<div class="aq-top">
  <div class="aq-logo">≋</div>
  <div>
    <div class="aq-kicker">Global water intelligence • real internet data • verifiable provenance</div>
    <div class="aq-title">AquaSpectral AI 3.0.2</div>
    <div class="aq-sub">Live Sentinel‑2 L2A water screening with acquisition-time proof, directional coordinates, global water-body presets, current environmental context, industrial proximity intelligence and tamper-evident reports.</div>
    <div style="margin-top:9px">{status_html}</div>
  </div>
</div>
''',
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown('## 🌐 Live Target')
    if online:
        st.success('Sentinel STAC reachable')
    else:
        st.error('Sentinel API not reachable')
        st.caption(online_msg)

    st.caption(f"Selected: **{st.session_state.get('selected_location_name')}**")
    with st.form('analysis_form'):
        st.markdown('### Directional coordinates')
        a, b = st.columns([2.3, 1])
        with a:
            st.number_input('Latitude degrees', min_value=0.0, max_value=90.0, step=0.0001, format='%.6f', key='lat_abs')
        with b:
            st.selectbox('Lat', ['N', 'S'], key='lat_dir')
        a, b = st.columns([2.3, 1])
        with a:
            st.number_input('Longitude degrees', min_value=0.0, max_value=180.0, step=0.0001, format='%.6f', key='lon_abs')
        with b:
            st.selectbox('Lon', ['E', 'W'], key='lon_dir')
        altitude = st.number_input('Altitude metadata (m)', step=1.0, key='altitude_m', help='Auto-filled for demo locations. Live terrain elevation is fetched separately during analysis when internet is available.')

        st.markdown('### Satellite selection')
        lookback = st.select_slider('Look-back window', options=[14, 30, 60, 90, 120, 180, 365], value=120, format_func=lambda x:f'{x} days')
        cloud = st.slider('Max scene cloud cover', 5, 90, 40, 5, format='%d%%')
        radius = st.select_slider('Water sampling radius', options=[0,10,20,30,50,75,100,150], value=30, format_func=lambda x:'Exact pixel' if x==0 else f'±{x} m')
        industrial_radius = st.select_slider('Industrial context radius', options=[3000,5000,10000,15000,25000], value=10000, format_func=lambda x:f'{x/1000:g} km')
        allow_nearby = st.checkbox('Smart nearby-water recovery for shoreline targets', value=True, help='If the exact coordinate falls on a bank or mixed pixel, AquaSpectral can search nearby clear-water samples and transparently report the distance used.')
        analyze_clicked = st.form_submit_button('🛰️ RUN LIVE SATELLITE ANALYSIS', type='primary', use_container_width=True)

    lat = decimal_from_direction(st.session_state['lat_abs'], st.session_state['lat_dir'], 'latitude')
    lon = decimal_from_direction(st.session_state['lon_abs'], st.session_state['lon_dir'], 'longitude')
    coord_now = coordinate_display(lat, lon, altitude)
    st.caption(coord_now.latitude_dms)
    st.caption(coord_now.longitude_dms)
    st.caption(f'Altitude: {altitude:.1f} m')
    st.markdown('---')
    st.caption(f'Server local time: {datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")}')
    st.caption(f'UTC: {datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")}')

if analyze_clicked:
    # Clear stale results so a failed new target can never display the previous location as if it succeeded.
    for _k in [
        'analysis_result','analysis_context','analysis_indices','analysis_assessment','analysis_calibrated',
        'analysis_payload','analysis_proxies','analysis_recs','analysis_coord'
    ]:
        st.session_state.pop(_k, None)
    st.session_state['analysis_error'] = None
    st.session_state['failed_target'] = {'lat': lat, 'lon': lon, 'name': st.session_state.get('selected_location_name', 'Selected target')}

    if not online:
        st.session_state['analysis_error'] = 'Live satellite API is unavailable. Retry when the provider connection is restored.'
        st.error(st.session_state['analysis_error'])
    else:
        try:
            with st.spinner('Fetching recent Sentinel-2 scenes, searching clear water pixels, reading multispectral bands and loading live context...'):
                result = run_analysis_cached(lat, lon, altitude, lookback, cloud, radius, allow_nearby)
                context = live_context_cached(lat, lon, industrial_radius)

            if not result.aggregate_bands:
                raise SatelliteError('No usable water pixels were available for quality screening at this target.')

            indices = compute_indices(result.aggregate_bands)
            assessment = classify_quality(indices, result.water_confidence)
            cfg = load_calibration()
            calibrated = {
                'turbidity_ntu': apply_linear_calibration(indices.ndti, cfg.get('turbidity_ntu', {})),
                'chlorophyll_a_ug_l': apply_linear_calibration(indices.ndci, cfg.get('chlorophyll_a', {})),
            }
            coord = coordinate_display(lat, lon, altitude)
            proxies = impurity_proxies(indices.to_dict(), assessment.to_dict())
            recs = recommendations(assessment.to_dict(), context.get('industrial_context'), context.get('weather'))
            payload = build_report_payload(
                result.to_dict(), indices.to_dict(), assessment.to_dict(), calibrated,
                coordinate_display=coord.to_dict(), live_context=context,
                impurity_proxies=proxies, recommendations=recs,
            )
            append_history(HISTORY_PATH, payload)

            st.session_state.update({
                'analysis_result': result, 'analysis_context': context,
                'analysis_indices': indices, 'analysis_assessment': assessment,
                'analysis_calibrated': calibrated, 'analysis_payload': payload,
                'analysis_proxies': proxies, 'analysis_recs': recs,
                'analysis_coord': coord, 'analysis_error': None,
            })
        except (SatelliteError, ValueError) as exc:
            st.session_state['analysis_error'] = str(exc)
            st.error(str(exc))
        except Exception as exc:
            st.session_state['analysis_error'] = f'Live analysis failed: {exc}'
            st.error(st.session_state['analysis_error'])

result = st.session_state.get('analysis_result')
context = st.session_state.get('analysis_context') or {}
indices = st.session_state.get('analysis_indices')
assessment = st.session_state.get('analysis_assessment')
calibrated = st.session_state.get('analysis_calibrated') or {}
payload = st.session_state.get('analysis_payload')
proxies = st.session_state.get('analysis_proxies') or []
recs = st.session_state.get('analysis_recs') or []
coord = st.session_state.get('analysis_coord')

tabs = st.tabs(['🛰️ Live Monitor','📍 Locations','🏭 Quality & Industry','✅ Evidence / Proof','💾 Saved Data','⚡ API & Docs'])

with tabs[0]:
    if result is None:
        st.markdown('### Ready for a live lookup')
        st.write('Choose a location name from the **Locations** tab or enter coordinates in the sidebar, then run the analysis.')
        analysis_error = st.session_state.get('analysis_error')
        if analysis_error:
            st.warning(analysis_error)
        target = st.session_state.get('failed_target') or {'lat': lat, 'lon': lon, 'name': st.session_state.get('selected_location_name','Selected target')}
        st.markdown('### 🗺️ Selected target map')
        components.html(build_target_map(float(target['lat']), float(target['lon']), str(target.get('name') or 'Selected target'))._repr_html_(), height=560)
        st.caption('The target map remains available even if a satellite scene or quality sample is temporarily unavailable.')
    else:
        st.markdown(f'### 📍 {result.place_name}')
        c1,c2,c3,c4 = st.columns(4)
        with c1: result_card('Latitude', coord.latitude_dms, f'{result.target_lat:.6f}° decimal', 'cyan')
        with c2: result_card('Longitude', coord.longitude_dms, f'{result.target_lon:.6f}° decimal', 'cyan')
        live_elev = (context.get('elevation') or {}).get('elevation_m')
        with c3: result_card('Altitude / Elevation', f'{(live_elev if live_elev is not None else result.altitude_m):.1f} m', 'Live terrain API' if live_elev is not None else 'Entered metadata')
        with c4: result_card('Water confidence', f'{result.water_confidence*100:.1f}%', f'{result.water_sample_count}/{result.valid_sample_count} usable samples', 'good' if result.water_confidence>=.6 else 'warn')
        if result.used_nearby_water or getattr(result, 'effective_sample_radius_m', 0) > getattr(result, 'requested_sample_radius_m', 0):
            st.info(' • '.join(result.notes))

        st.markdown('#### 🛰️ Latest satellite evidence')
        a,b,c,d,e = st.columns(5)
        a.metric('Scene acquired UTC', result.scene.acquired_utc[:19].replace('T',' '))
        b.metric('Scene age', '—' if result.scene.scene_age_hours is None else (f'{result.scene.scene_age_hours/24:.1f} days' if result.scene.scene_age_hours>=24 else f'{result.scene.scene_age_hours:.1f} h'))
        c.metric('Scene cloud', '—' if result.scene.cloud_cover_pct is None else f'{result.scene.cloud_cover_pct:.1f}%')
        d.metric('Scenes tested', result.tested_scene_count)
        e.metric('Exact pixel water', 'YES' if result.center_is_water else 'NO')
        st.markdown(
            f'<div class="proof"><b>LIVE SOURCE PROOF</b><br><span class="small">Provider: {result.scene.source_provider} • Collection: {result.scene.collection} • Item: <span class="mono">{result.scene.item_id}</span><br>Catalogue latest seen: {result.latest_catalog_scene_utc or "—"} • Scene used: {result.scene.acquired_utc} • API checked: {result.scene.queried_utc or "—"}</span></div>',
            unsafe_allow_html=True,
        )

        if assessment and indices:
            st.markdown('### 🌊 Water intelligence')
            q1,q2,q3,q4 = st.columns(4)
            with q1: result_card('AquaSpectral Grade', assessment.grade, 'Remote-sensing screening grade', risk_class(assessment.risk_score))
            with q2: result_card('Spectral Risk', f'{assessment.risk_score:.1f}/100', 'Trend/triage score; not regulatory', risk_class(assessment.risk_score))
            with q3: result_card('Turbidity Signal', assessment.turbidity_level, f'NDTI {fmt(indices.ndti)}')
            with q4: result_card('Chlorophyll Signal', assessment.chlorophyll_level, f'NDCI {fmt(indices.ndci)}')
            st.progress(max(0,min(100,int(round(assessment.risk_score)))))
            st.write(assessment.interpretation)
            i1,i2,i3,i4 = st.columns(4)
            i1.metric('NDWI • Water', fmt(indices.ndwi))
            i2.metric('MNDWI • Water', fmt(indices.mndwi))
            i3.metric('NDTI • Turbidity', fmt(indices.ndti))
            i4.metric('NDCI • Chlorophyll', fmt(indices.ndci))

        st.markdown('### 🗺️ Monitoring map')
        components.html(build_map(result, context)._repr_html_(), height=690)
        if not result.scene.tile_url:
            st.caption('Sentinel scene tile overlay was not returned by the provider; the base map, target and sampled-water markers are still available.')

        weather = context.get('weather') or {}
        if weather.get('available'):
            st.markdown('### ⛅ Current internet context')
            w1,w2,w3,w4,w5 = st.columns(5)
            w1.metric('Temperature', '—' if weather.get('temperature_c') is None else f"{weather['temperature_c']} °C")
            w2.metric('Cloud cover now', '—' if weather.get('cloud_cover_pct') is None else f"{weather['cloud_cover_pct']}%")
            w3.metric('Rain now', '—' if weather.get('rain_mm') is None else f"{weather['rain_mm']} mm")
            w4.metric('Wind', '—' if weather.get('wind_speed_kmh') is None else f"{weather['wind_speed_kmh']} km/h")
            w5.metric('Humidity', '—' if weather.get('relative_humidity_pct') is None else f"{weather['relative_humidity_pct']}%")
            st.caption(f"Current context observation time: {weather.get('observation_time_utc')} UTC • fetched {weather.get('checked_utc')} • {weather.get('source')}")

with tabs[1]:
    st.markdown('### 🌍 Locations')
    st.write('Select a country, choose a water-body name, and load it directly into Live Monitor. Coordinates do not need to be typed manually for listed locations.')
    country_rows = countries()
    names = [f"{c['name']} ({c['alpha_2']})" for c in country_rows]
    default_idx = next((i for i,c in enumerate(country_rows) if c['alpha_2']=='IN'), 0)
    selected_label = st.selectbox('Country', names, index=default_idx)
    selected_country = country_rows[names.index(selected_label)]
    alpha2 = selected_country['alpha_2']
    cur = curated_locations(alpha2)

    x,y = st.columns([1,1])
    with x:
        st.markdown('#### For Demo Values')
        if cur:
            cur_df = pd.DataFrame(cur).rename(columns={'name':'Location Name','type':'Type','lat':'Latitude','lon':'Longitude','altitude_m':'Altitude (m)','source':'Source'})
            st.dataframe(cur_df[['Location Name','Type','Latitude','Longitude','Altitude (m)']], hide_index=True, use_container_width=True, height=330)
            st.caption('Demo values provide location coordinates and altitude metadata only. Satellite results are still fetched live.')
        else:
            st.info('No stored demo values for this country. Live locations can be loaded from the internet on the right.')

    with y:
        st.markdown('#### Live Internet Discovery')
        discover_limit = st.slider('Maximum live locations', 10, 100, 50, 10)
        country_changed = st.session_state.get('locations_country') != alpha2
        if country_changed:
            st.session_state['locations_country'] = alpha2
            st.session_state.pop('discovery', None)
            st.session_state.pop('discovery_country', None)

        # Countries without stored demo values automatically attempt live discovery once.
        auto_discover = (not cur) and country_changed
        do_discover = st.button('🌐 Load / Refresh Live Locations', use_container_width=True)
        if do_discover or auto_discover:
            with st.spinner('Finding named rivers, lakes, reservoirs and dams from live internet sources...'):
                st.session_state['discovery'] = discover_cached(alpha2, discover_limit)
                st.session_state['discovery_country'] = alpha2

        discovery = (st.session_state.get('discovery') or {}) if st.session_state.get('discovery_country') == alpha2 else {}
        if discovery and discovery.get('available'):
            src = discovery.get('source','Live provider')
            st.success(f"Found {discovery.get('count',0)} geocoded locations • {src}")
            if discovery.get('provider_fallback_used'):
                st.caption('Primary location provider did not respond, so AquaSpectral automatically used its fallback provider.')
        elif discovery and not discovery.get('available'):
            st.warning('Live discovery is temporarily unavailable from both configured providers. Demo values remain usable, and **Load / Refresh Live Locations** retries the request.')
            with st.expander('Provider diagnostic'):
                st.code(discovery.get('error','Unknown live-discovery error'), language=None)

    live_rows = discovery.get('locations') or []
    if live_rows:
        st.markdown('#### Live locations found')
        live_df = pd.DataFrame(live_rows).rename(columns={'name':'Location Name','type':'Type','lat':'Latitude','lon':'Longitude','source':'Source'})
        visible_cols = [c for c in ['Location Name','Type','Latitude','Longitude','Source'] if c in live_df.columns]
        st.dataframe(live_df[visible_cols], hide_index=True, use_container_width=True, height=350)

    # Combine demo + live results, de-duplicate, and present a direct name selector.
    combined = []
    seen_locations = set()
    for row in cur + live_rows:
        key = (str(row.get('name','')).casefold(), round(float(row.get('lat',0)),5), round(float(row.get('lon',0)),5))
        if key in seen_locations:
            continue
        seen_locations.add(key)
        combined.append(row)

    if combined:
        st.markdown('#### Select Monitoring Location')
        f1, f2 = st.columns([1,2])
        with f1:
            type_options = ['All'] + sorted({str(r.get('type','Water body')) for r in combined})
            loc_type = st.selectbox('Water-body type', type_options)
        filtered = [r for r in combined if loc_type == 'All' or str(r.get('type')) == loc_type]
        filtered = sorted(filtered, key=lambda r: str(r.get('name','')).casefold())
        with f2:
            labels = [str(r.get('name') or 'Unnamed water body') for r in filtered]
            # Disambiguate duplicate display names without making the primary UX coordinate-based.
            counts = {name: labels.count(name) for name in set(labels)}
            display_labels = [name if counts[name] == 1 else f"{name} — {filtered[i].get('type','Water body')}" for i,name in enumerate(labels)]
            selected_loc_label = st.selectbox('Select Location Name', display_labels, help='Type a few letters while this dropdown is open to jump directly to a location name.')
        selected_loc = filtered[display_labels.index(selected_loc_label)]

        k1,k2,k3,k4 = st.columns(4)
        k1.metric('Latitude', f"{float(selected_loc['lat']):.6f}°")
        k2.metric('Longitude', f"{float(selected_loc['lon']):.6f}°")
        alt_value = selected_loc.get('altitude_m')
        k3.metric('Altitude', 'Live on load' if alt_value is None else f"{float(alt_value):.0f} m")
        k4.metric('Type', selected_loc.get('type','Water body'))
        st.caption(f"Source: {selected_loc.get('source','AquaSpectral location source')}")

        if st.button('➡️ Load Selected Location into Live Monitor', type='primary', use_container_width=True):
            selected_for_load = dict(selected_loc)
            if selected_for_load.get('altitude_m') is None:
                with st.spinner('Loading terrain altitude for the selected location...'):
                    elev = fetch_elevation(float(selected_for_load['lat']), float(selected_for_load['lon']))
                selected_for_load['altitude_m'] = float(elev.get('elevation_m')) if elev.get('available') and elev.get('elevation_m') is not None else 0.0
            st.session_state['pending_target'] = selected_for_load
            st.rerun()
    else:
        st.info('Choose a country with demo values or load live locations to populate the location-name selector.')

with tabs[2]:
    if result is None or assessment is None:
        st.info('Run a live satellite analysis first. This tab then combines water-condition signals with nearby industrial/wastewater context.')
    else:
        st.markdown('### 🧪 Water Quality Intelligence')
        st.dataframe(pd.DataFrame(proxies), hide_index=True, use_container_width=True)
        st.caption('This dashboard section focuses on the water indicators that are actually produced by the Sentinel-2 analysis.')

        industry = context.get('industrial_context') or {}
        st.markdown('### 🏭 Nearby Industrial & Wastewater Context')
        if industry.get('available'):
            m1,m2 = st.columns(2)
            m1.metric('Mapped features inside radius', industry.get('feature_count',0))
            m2.metric('Search radius', f"{int(industry.get('radius_m', industrial_radius))/1000:g} km")
            feat = industry.get('features') or []
            if feat:
                idf = pd.DataFrame(feat)
                cols = [c for c in ['name','category','distance_km','operator'] if c in idf.columns]
                st.dataframe(idf[cols], hide_index=True, use_container_width=True)
            else:
                st.success('Live map search completed; no mapped industrial/wastewater features were returned inside the selected radius.')
            st.caption(f"{industry.get('source','Live map source')} • checked {industry.get('checked_utc','')}" )
        else:
            st.warning('Live industrial-context provider did not respond. You can retry this section without rerunning the satellite analysis.')
            if st.button('🔄 Retry Industrial Context', use_container_width=True):
                with st.spinner('Retrying live industrial/wastewater map providers...'):
                    refreshed = fetch_industrial_context(result.target_lat, result.target_lon, industrial_radius)
                context = dict(context)
                context['industrial_context'] = refreshed
                st.session_state['analysis_context'] = context
                st.session_state['analysis_recs'] = recommendations(assessment.to_dict(), refreshed, context.get('weather'))
                st.rerun()
            with st.expander('Provider diagnostic'):
                st.code(industry.get('error','Unknown provider error'), language=None)

        st.markdown('### 🤖 Decision Intelligence — Improvement Actions')
        for rec in st.session_state.get('analysis_recs', recs):
            icon = '🔴' if rec['priority']=='High' else ('🟠' if rec['priority']=='Medium' else ('🟢' if rec['priority']=='Routine' else '🔎'))
            st.markdown(f"**{icon} {rec['priority']}** — {rec['action']}  \n*Reason:* {rec['why']}")

with tabs[3]:
    st.markdown('### ✅ Evidence & provenance chain')
    if result is not None:
        proof_rows = [
            {'Evidence':'Provider','Value':result.scene.source_provider},
            {'Evidence':'Collection','Value':result.scene.collection},
            {'Evidence':'Scene / item ID','Value':result.scene.item_id},
            {'Evidence':'Satellite acquisition UTC','Value':result.scene.acquired_utc},
            {'Evidence':'Newest catalogue scene seen','Value':result.latest_catalog_scene_utc},
            {'Evidence':'Scene age hours','Value':result.scene.scene_age_hours},
            {'Evidence':'STAC query checked UTC','Value':result.scene.queried_utc},
            {'Evidence':'Analysis search started UTC','Value':result.search_started_utc},
            {'Evidence':'Analysis search completed UTC','Value':result.search_completed_utc},
            {'Evidence':'Scenes tested before usable pixel','Value':result.tested_scene_count},
            {'Evidence':'Report SHA-256','Value':(payload or {}).get('sha256')},
        ]
        st.dataframe(pd.DataFrame(proof_rows), hide_index=True, use_container_width=True)
        if result.scene.preview_url:
            try:
                st.image(result.scene.preview_url, caption=f"Provider scene preview • {result.scene.item_id}", use_container_width=True)
            except Exception:
                pass
        if payload:
            st.download_button('📥 Download complete evidence JSON', data=report_json_bytes(payload), file_name=f"AquaSpectral_Evidence_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json", mime='application/json', use_container_width=True)
            with st.expander('Raw evidence payload'):
                st.json(payload)
    else:
        st.caption('Run a live analysis to generate scene-level proof.')

    st.markdown('### 🌐 Live provider health proof')
    if st.button('Refresh all provider proof', use_container_width=True):
        all_provider_health_cached.clear()
    health_rows = all_provider_health_cached()
    st.dataframe(pd.DataFrame(health_rows)[['name','online','http_status','latency_ms','checked_utc','message']], hide_index=True, use_container_width=True)

with tabs[4]:
    st.markdown('### 💾 Saved monitoring data')
    history = load_history(HISTORY_PATH, limit=500)
    if history:
        hdf = pd.DataFrame(history)
        if result is not None and {'latitude','longitude','risk_score','saved_utc'}.issubset(hdf.columns):
            try:
                near = hdf[(pd.to_numeric(hdf['latitude'], errors='coerce') - result.target_lat).abs() < 0.01]
                near = near[(pd.to_numeric(near['longitude'], errors='coerce') - result.target_lon).abs() < 0.01].copy()
                if len(near) >= 2:
                    near['saved_utc'] = pd.to_datetime(near['saved_utc'], errors='coerce')
                    near['risk_score'] = pd.to_numeric(near['risk_score'], errors='coerce')
                    near = near.dropna(subset=['saved_utc','risk_score']).sort_values('saved_utc')
                    if len(near) >= 2:
                        st.markdown('#### Current-location risk trend')
                        st.line_chart(near.set_index('saved_utc')[['risk_score']], use_container_width=True)
                        delta = float(near['risk_score'].iloc[-1] - near['risk_score'].iloc[-2])
                        st.caption(f'Latest change vs previous saved analysis: {delta:+.1f} risk-score points.')
            except Exception:
                pass
        st.dataframe(hdf, hide_index=True, use_container_width=True)
        st.download_button('Download saved history CSV', data=hdf.to_csv(index=False).encode('utf-8'), file_name='AquaSpectral_saved_monitoring_data.csv', mime='text/csv', use_container_width=True)
        st.caption('Each saved row includes the save date/time, area, directional coordinates, altitude/elevation, satellite acquisition timestamp, scene ID and quality indicators.')
    else:
        st.caption('No analyses saved yet. Every successful live analysis is automatically added here.')

with tabs[5]:
    ip = local_ip()
    st.markdown('### ⚡ Local API — Port 2003')
    a,b,c = st.columns(3)
    a.metric('Detected system IPv4', ip)
    b.metric('API port', '2003')
    c.metric('GUI port', '8501')
    st.code(f'http://{ip}:2003/docs', language=None)
    st.code(f'http://{ip}:8501', language=None)
    try:
        r = requests.get('http://127.0.0.1:2003/', timeout=1.2)
        if r.ok:
            st.success('Local AquaSpectral FastAPI backend is running on port 2003.')
        else:
            st.warning(f'Local API responded with HTTP {r.status_code}.')
    except Exception:
        st.warning('Local API is not detected in this launch session. Use START_AQUASPECTRAL_V3.bat, which starts both API and GUI.')

    st.markdown('#### Main REST endpoints')
    st.dataframe(pd.DataFrame([
        {'Method':'GET','Endpoint':'/health','Purpose':'Internet/provider status + live proof'},
        {'Method':'POST','Endpoint':'/v1/analyze','Purpose':'Full live satellite + context analysis'},
        {'Method':'GET','Endpoint':'/v1/coordinates','Purpose':'Directional coordinate formatting'},
        {'Method':'GET','Endpoint':'/v1/locations/countries','Purpose':'All ISO countries'},
        {'Method':'GET','Endpoint':'/v1/locations/presets','Purpose':'Curated country water locations'},
        {'Method':'GET','Endpoint':'/v1/locations/discover','Purpose':'Live river/lake/reservoir/dam discovery'},
        {'Method':'GET','Endpoint':'/v1/history','Purpose':'Saved monitoring history'},
    ]), hide_index=True, use_container_width=True)

    st.markdown('### 📚 Project documentation')
    docs = sorted(DOCS.glob('*.md')) if DOCS.exists() else []
    for doc in docs:
        with st.expander(doc.name.replace('_',' ').replace('.md','').title()):
            try:
                st.markdown(doc.read_text(encoding='utf-8')[:12000])
            except Exception as exc:
                st.caption(str(exc))

st.markdown('---')
st.caption('AquaSpectral AI 3.0.2 • Live Sentinel‑2 L2A screening • Smart shoreline recovery • Global location discovery • Current internet context • FastAPI :2003')
