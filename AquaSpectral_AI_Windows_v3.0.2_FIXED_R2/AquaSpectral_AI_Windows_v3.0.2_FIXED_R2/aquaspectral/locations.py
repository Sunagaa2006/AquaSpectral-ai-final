from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
import re
import time

import pycountry
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

USER_AGENT = 'AquaSpectral-AI/3.0.2 (water-body location discovery)'
WIKIDATA_SPARQL = 'https://query.wikidata.org/sparql'
OVERPASS_ENDPOINTS = (
    'https://overpass-api.de/api/interpreter',
    'https://overpass.kumi.systems/api/interpreter',
)

# Curated demo locations. Values are location metadata only; water-quality results are always fetched live.
CURATED: dict[str, list[dict[str, Any]]] = {
    'IN': [
        {'name':'Thamirabarani River — Tirunelveli/Thoothukudi corridor','type':'River','lat':8.6753,'lon':77.8154},
        {'name':'Vaigai River — Madurai','type':'River','lat':9.9196,'lon':78.1267},
        {'name':'Cauvery River — Erode/Bhavani reach','type':'River','lat':11.4448,'lon':77.6824},
        {'name':'Noyyal River — Tiruppur','type':'River','lat':11.1031,'lon':77.3472},
        {'name':'Yamuna River — Delhi ITO reach','type':'River','lat':28.6273,'lon':77.2527},
        {'name':'Ganga — Varanasi Ghats reach','type':'River','lat':25.3068,'lon':83.0108},
        {'name':'Brahmaputra — Guwahati','type':'River','lat':26.1715,'lon':91.7450},
        {'name':'Godavari — Rajahmundry','type':'River','lat':16.9950,'lon':81.7700},
        {'name':'Krishna — Vijayawada','type':'River','lat':16.5187,'lon':80.6053},
        {'name':'Narmada — Bharuch reach','type':'River','lat':21.6940,'lon':72.9875},
        {'name':'Mahanadi — Cuttack reach','type':'River','lat':20.4865,'lon':85.8840},
        {'name':'Sabarmati — Ahmedabad riverfront','type':'River','lat':23.0401,'lon':72.5706},
        {'name':'Chilika Lake — Odisha','type':'Lake','lat':19.6943,'lon':85.3194},
        {'name':'Vembanad Lake — Kerala','type':'Lake','lat':9.6175,'lon':76.4000},
        {'name':'Dal Lake — Srinagar','type':'Lake','lat':34.1130,'lon':74.8700},
        {'name':'Wular Lake — Kashmir','type':'Lake','lat':34.3300,'lon':74.6200},
        {'name':'Loktak Lake — Manipur','type':'Lake','lat':24.5500,'lon':93.8000},
        {'name':'Sambhar Salt Lake — Rajasthan','type':'Lake','lat':26.9200,'lon':75.0000},
        {'name':'Pulicat Lake — Tamil Nadu/Andhra Pradesh','type':'Lake','lat':13.5600,'lon':80.1800},
        {'name':'Kolleru Lake — Andhra Pradesh','type':'Lake','lat':16.6200,'lon':81.2000},
        {'name':'Hirakud Reservoir — Odisha','type':'Reservoir/Dam','lat':21.5268,'lon':83.8720},
        {'name':'Mettur / Stanley Reservoir — Tamil Nadu','type':'Reservoir/Dam','lat':11.7994,'lon':77.8000},
        {'name':'Nagarjuna Sagar Reservoir','type':'Reservoir/Dam','lat':16.5750,'lon':79.3120},
        {'name':'Sardar Sarovar Reservoir','type':'Reservoir/Dam','lat':21.8300,'lon':73.7500},
        {'name':'Tehri Lake / Dam','type':'Reservoir/Dam','lat':30.3800,'lon':78.4800},
        {'name':'Govind Sagar / Bhakra Reservoir','type':'Reservoir/Dam','lat':31.4100,'lon':76.5200},
        {'name':'Tungabhadra Reservoir','type':'Reservoir/Dam','lat':15.2700,'lon':76.3400},
        {'name':'Krishna Raja Sagara Reservoir','type':'Reservoir/Dam','lat':12.4200,'lon':76.5700},
        {'name':'Ennore Creek — Chennai','type':'Creek/Estuary','lat':13.2173,'lon':80.3168},
    ],
    'CN': [
        {'name':'Yangtze River — Wuhan','type':'River','lat':30.6070,'lon':114.3040},
        {'name':'Yellow River — Zhengzhou reach','type':'River','lat':34.9140,'lon':113.6500},
        {'name':'Pearl River — Guangzhou','type':'River','lat':23.1060,'lon':113.2700},
        {'name':'Poyang Lake','type':'Lake','lat':29.1333,'lon':116.2333},
        {'name':'Dongting Lake','type':'Lake','lat':29.3000,'lon':112.9500},
        {'name':'Taihu Lake','type':'Lake','lat':31.2300,'lon':120.1500},
        {'name':'Qinghai Lake','type':'Lake','lat':36.9000,'lon':100.2000},
        {'name':'Dianchi Lake — Kunming','type':'Lake','lat':24.9000,'lon':102.7000},
        {'name':'Erhai Lake — Dali','type':'Lake','lat':25.8000,'lon':100.2000},
        {'name':'Three Gorges Reservoir','type':'Reservoir/Dam','lat':30.8231,'lon':111.0037},
        {'name':'Danjiangkou Reservoir','type':'Reservoir/Dam','lat':32.6000,'lon':111.5000},
        {'name':'Xiaolangdi Reservoir','type':'Reservoir/Dam','lat':34.9500,'lon':112.4000},
    ],
    'DE': [
        {'name':'Rhine — Cologne','type':'River','lat':50.9390,'lon':6.9630},
        {'name':'Elbe — Hamburg','type':'River','lat':53.5430,'lon':9.9900},
        {'name':'Danube — Regensburg','type':'River','lat':49.0200,'lon':12.1000},
        {'name':'Main — Frankfurt','type':'River','lat':50.1050,'lon':8.6800},
        {'name':'Moselle — Koblenz','type':'River','lat':50.3600,'lon':7.6000},
        {'name':'Spree — Berlin','type':'River','lat':52.5160,'lon':13.4000},
        {'name':'Lake Constance (Bodensee)','type':'Lake','lat':47.6000,'lon':9.4500},
        {'name':'Müritz','type':'Lake','lat':53.4167,'lon':12.6833},
        {'name':'Chiemsee','type':'Lake','lat':47.8700,'lon':12.4500},
        {'name':'Lake Starnberg','type':'Lake','lat':47.9200,'lon':11.3100},
        {'name':'Lake Schwerin','type':'Lake','lat':53.6800,'lon':11.4500},
        {'name':'Edersee Reservoir','type':'Reservoir/Dam','lat':51.1800,'lon':9.0200},
    ],
    'US': [
        {'name':'Mississippi River — New Orleans','type':'River','lat':29.9517,'lon':-90.0624},
        {'name':'Colorado River — Lake Mead inlet','type':'River','lat':36.0150,'lon':-114.7370},
        {'name':'Lake Superior — Duluth','type':'Lake','lat':46.7867,'lon':-92.1005},
        {'name':'Lake Erie — Cleveland','type':'Lake','lat':41.5400,'lon':-81.6900},
        {'name':'Lake Mead / Hoover Dam','type':'Reservoir/Dam','lat':36.0161,'lon':-114.7377},
    ],
    'KR': [
        {'name':'Han River — Seoul','type':'River','lat':37.5265,'lon':126.9330},
        {'name':'Nakdong River — Busan','type':'River','lat':35.1430,'lon':128.9660},
        {'name':'Soyang Lake / Dam','type':'Reservoir/Dam','lat':37.9460,'lon':127.8140},
    ],
    'SG': [
        {'name':'Marina Reservoir','type':'Reservoir','lat':1.2813,'lon':103.8715},
        {'name':'Kallang Basin','type':'Reservoir/Basin','lat':1.3071,'lon':103.8711},
        {'name':'Pandan Reservoir','type':'Reservoir','lat':1.3184,'lon':103.7491},
    ],
    'MY': [
        {'name':'Klang River — Kuala Lumpur','type':'River','lat':3.1466,'lon':101.6958},
        {'name':'Pahang River','type':'River','lat':3.5200,'lon':103.3900},
        {'name':'Kenyir Lake','type':'Reservoir','lat':5.0000,'lon':102.8000},
    ],
    'GB': [
        {'name':'River Thames — London','type':'River','lat':51.5055,'lon':-0.1195},
        {'name':'Loch Ness','type':'Lake','lat':57.3229,'lon':-4.4244},
        {'name':'Windermere','type':'Lake','lat':54.3609,'lon':-2.9362},
    ],
    'FR': [
        {'name':'Seine — Paris','type':'River','lat':48.8582,'lon':2.3370},
        {'name':'Rhône — Lyon','type':'River','lat':45.7580,'lon':4.8320},
        {'name':'Lake Geneva — French shore','type':'Lake','lat':46.4000,'lon':6.5000},
    ],
    'JP': [
        {'name':'Lake Biwa','type':'Lake','lat':35.2500,'lon':136.0833},
        {'name':'Tone River','type':'River','lat':35.9000,'lon':140.5000},
        {'name':'Shinano River — Niigata','type':'River','lat':37.9161,'lon':139.0364},
    ],
    'AU': [
        {'name':'Murray River — Mildura','type':'River','lat':-34.1855,'lon':142.1625},
        {'name':'Lake Eyre / Kati Thanda','type':'Lake','lat':-28.3667,'lon':137.3667},
        {'name':'Lake Argyle','type':'Reservoir','lat':-16.1130,'lon':128.7420},
    ],
    'BR': [
        {'name':'Amazon River — Manaus','type':'River','lat':-3.1350,'lon':-59.9800},
        {'name':'Rio Negro — Manaus','type':'River','lat':-3.1000,'lon':-60.1000},
        {'name':'Itaipu Reservoir','type':'Reservoir/Dam','lat':-25.4081,'lon':-54.5882},
    ],
}

# Approximate location altitude metadata (metres) for the bundled demo values.
# Live terrain elevation is still fetched separately during analysis when internet is available.
DEMO_ALTITUDES: dict[str, list[float]] = {
    'IN': [47,134,181,295,216,80,55,14,11,15,36,53,1,1,1583,1580,768,360,1,2,192,240,179,138,830,500,497,740,1],
    'CN': [23,95,7,18,29,3,3194,1886,1972,175,155,275],
    'DE': [45,6,337,94,65,34,395,62,518,584,38,245],
    'US': [2,330,184,174,372],
    'KR': [12,3,195],
    'SG': [1,2,9],
    'MY': [40,8,145],
    'GB': [5,16,39],
    'FR': [28,165,372],
    'JP': [85,5,2],
    'AU': [50,-15,87],
    'BR': [20,18,220],
}


def countries() -> list[dict[str, str]]:
    rows = []
    for c in pycountry.countries:
        rows.append({'name': c.name, 'alpha_2': c.alpha_2, 'alpha_3': c.alpha_3})
    return sorted(rows, key=lambda x: x['name'])


def curated_locations(alpha2: str) -> list[dict[str, Any]]:
    code = alpha2.upper()
    src = CURATED.get(code, [])
    altitudes = DEMO_ALTITUDES.get(code, [])
    out: list[dict[str, Any]] = []
    for i, row in enumerate(src):
        altitude = float(altitudes[i]) if i < len(altitudes) else 0.0
        out.append(dict(row, altitude_m=altitude, source='AquaSpectral demo values'))
    return out


def _parse_point(text: str) -> tuple[float, float] | None:
    m = re.match(r'Point\(([-+0-9.]+)\s+([-+0-9.]+)\)', str(text))
    if not m:
        return None
    return float(m.group(2)), float(m.group(1))


def _retry_session() -> requests.Session:
    retry = Retry(
        total=2,
        connect=2,
        read=2,
        backoff_factor=0.6,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({'GET', 'POST'}),
        raise_on_status=False,
    )
    s = requests.Session()
    s.headers.update({
        'User-Agent': USER_AGENT,
        'Accept': 'application/sparql-results+json, application/json;q=0.9',
    })
    adapter = HTTPAdapter(max_retries=retry)
    s.mount('https://', adapter)
    s.mount('http://', adapter)
    return s


def _type_from_tags(tags: dict[str, Any]) -> str:
    if tags.get('waterway') == 'river':
        return 'River'
    if tags.get('water') == 'reservoir' or tags.get('landuse') == 'reservoir':
        return 'Reservoir'
    if tags.get('water') == 'lake':
        return 'Lake'
    if tags.get('waterway') == 'dam' or tags.get('man_made') == 'dam':
        return 'Dam'
    return 'Water body'


def _discover_wikidata(alpha2: str, limit: int, timeout: float) -> list[dict[str, Any]]:
    # Keep the query compact because WDQS can be intermittently overloaded.
    q = f'''
SELECT ?item ?itemLabel ?type ?typeLabel ?coord WHERE {{
  ?country wdt:P297 "{alpha2}".
  VALUES ?type {{ wd:Q4022 wd:Q23397 wd:Q131681 wd:Q12323 }}
  ?item wdt:P31 ?type; wdt:P17 ?country; wdt:P625 ?coord.
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
}}
LIMIT {max(1, min(int(limit), 120))}
'''
    s = _retry_session()
    errors: list[str] = []
    # POST is generally friendlier for long SPARQL payloads; GET is retained as a compatibility fallback.
    for method in ('POST', 'GET'):
        try:
            if method == 'POST':
                r = s.post(WIKIDATA_SPARQL, data={'query': q, 'format': 'json'}, timeout=timeout)
            else:
                r = s.get(WIKIDATA_SPARQL, params={'query': q, 'format': 'json'}, timeout=timeout)
            if not r.ok:
                errors.append(f'{method} HTTP {r.status_code}')
                continue
            bindings = r.json().get('results', {}).get('bindings', [])
            type_map = {'Q4022':'River','Q23397':'Lake','Q131681':'Reservoir','Q12323':'Dam'}
            rows: list[dict[str, Any]] = []
            seen = set()
            for b in bindings:
                coord = _parse_point((b.get('coord') or {}).get('value', ''))
                if not coord:
                    continue
                lat, lon = coord
                name = (b.get('itemLabel') or {}).get('value') or 'Unnamed water body'
                type_uri = (b.get('type') or {}).get('value', '')
                qid = type_uri.rsplit('/', 1)[-1]
                key = (str(name).casefold(), round(lat, 5), round(lon, 5))
                if key in seen:
                    continue
                seen.add(key)
                rows.append({
                    'name': name,
                    'type': type_map.get(qid, (b.get('typeLabel') or {}).get('value', 'Water body')),
                    'lat': float(lat),
                    'lon': float(lon),
                    'altitude_m': None,
                    'source': 'Wikidata live discovery',
                })
            if rows:
                return rows[:limit]
            errors.append(f'{method} returned zero geocoded rows')
        except Exception as exc:
            errors.append(f'{method}: {exc}')
    raise RuntimeError('Wikidata discovery failed: ' + ' | '.join(errors[-3:]))


def _discover_overpass(alpha2: str, limit: int, timeout: float) -> list[dict[str, Any]]:
    # Fallback provider: named rivers/lakes/reservoirs/dams from OpenStreetMap within the selected ISO country.
    query = f'''[out:json][timeout:20];
area["ISO3166-1"="{alpha2}"]["boundary"="administrative"]->.country;
(
  nwr["waterway"="river"]["name"](area.country);
  nwr["natural"="water"]["name"](area.country);
  nwr["landuse"="reservoir"]["name"](area.country);
  nwr["waterway"="dam"]["name"](area.country);
  nwr["man_made"="dam"]["name"](area.country);
);
out center {max(1, min(int(limit) * 3, 300))};'''
    s = _retry_session()
    errors: list[str] = []
    for endpoint in OVERPASS_ENDPOINTS:
        try:
            r = s.post(endpoint, data={'data': query}, timeout=max(timeout, 20.0))
            if not r.ok:
                errors.append(f'{endpoint}: HTTP {r.status_code}')
                continue
            rows: list[dict[str, Any]] = []
            seen = set()
            for e in r.json().get('elements', []):
                tags = e.get('tags') or {}
                name = tags.get('name') or tags.get('name:en')
                if not name:
                    continue
                lat, lon = e.get('lat'), e.get('lon')
                if lat is None or lon is None:
                    center = e.get('center') or {}
                    lat, lon = center.get('lat'), center.get('lon')
                if lat is None or lon is None:
                    continue
                key = (str(name).casefold(), round(float(lat), 4), round(float(lon), 4))
                if key in seen:
                    continue
                seen.add(key)
                rows.append({
                    'name': str(name),
                    'type': _type_from_tags(tags),
                    'lat': float(lat),
                    'lon': float(lon),
                    'altitude_m': None,
                    'source': 'OpenStreetMap live discovery',
                })
                if len(rows) >= limit:
                    break
            if rows:
                return rows
            errors.append(f'{endpoint}: zero named geocoded rows')
        except Exception as exc:
            errors.append(f'{endpoint}: {exc}')
        time.sleep(0.15)
    raise RuntimeError('OpenStreetMap discovery failed: ' + ' | '.join(errors[-2:]))


def discover_water_bodies(alpha2: str, limit: int = 60, timeout: float = 18.0) -> dict[str, Any]:
    """Discover geocoded water bodies for any ISO country with provider fallback.

    Primary: Wikidata Query Service. Fallback: OpenStreetMap/Overpass mirrors.
    """
    alpha2 = alpha2.upper().strip()
    limit = max(1, min(int(limit), 120))
    checked = datetime.now(timezone.utc).isoformat()
    attempts: list[str] = []

    try:
        rows = _discover_wikidata(alpha2, limit, timeout)
        return {
            'available': True, 'checked_utc': checked, 'locations': rows,
            'count': len(rows), 'source': 'Wikidata Query Service',
            'provider_fallback_used': False, 'attempts': attempts,
        }
    except Exception as exc:
        attempts.append(str(exc))

    try:
        rows = _discover_overpass(alpha2, limit, timeout)
        return {
            'available': True, 'checked_utc': checked, 'locations': rows,
            'count': len(rows), 'source': 'OpenStreetMap / Overpass fallback',
            'provider_fallback_used': True, 'attempts': attempts,
        }
    except Exception as exc:
        attempts.append(str(exc))

    return {
        'available': False,
        'checked_utc': checked,
        'locations': [],
        'count': 0,
        'error': 'Live location providers did not respond successfully. ' + ' | '.join(attempts[-2:]),
        'source': 'Wikidata + OpenStreetMap fallback',
        'provider_fallback_used': True,
        'attempts': attempts,
    }
