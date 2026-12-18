"""Publish the public AEMET municipal forecast for Calvia, without API keys."""
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
import json
import urllib.request
import xml.etree.ElementTree as ET

URL = 'https://www.aemet.es/xml/municipios/localidad_07011.xml'

def parse_forecast(raw, checked_at=None):
    root = ET.fromstring(raw)
    if root.tag != 'root' or root.get('id') != '07011':
        raise ValueError('Wrong municipality or invalid XML')
    issued = datetime.fromisoformat(root.findtext('elaborado', '')).replace(tzinfo=ZoneInfo('Europe/Madrid'))
    checked_at = checked_at or datetime.now(timezone.utc).timestamp()
    if not 0 <= checked_at - issued.timestamp() <= 36 * 3600:
        raise ValueError('Stale or future forecast')
    days = []
    for day in root.findall('prediccion/dia'):
        date = day.get('fecha')
        datetime.strptime(date, '%Y-%m-%d')
        minimum = float(day.findtext('temperatura/minima'))
        maximum = float(day.findtext('temperatura/maxima'))
        if not -80 <= minimum <= maximum <= 60:
            raise ValueError('Invalid temperature range')
        rain = [float(item.text) for item in day.findall('prob_precipitacion') if item.text and item.text.strip()]
        if any(not 0 <= value <= 100 for value in rain):
            raise ValueError('Invalid rain probability')
        skies = [item for item in day.findall('estado_cielo') if item.get('descripcion')]
        sky = next((item for item in skies if item.get('periodo') in (None, '', '00-24')), skies[0] if skies else None)
        days.append({'date': date, 'min': minimum, 'max': maximum, 'rain': max(rain) if rain else None, 'sky': sky.get('descripcion') if sky is not None else None})
    if len(days) < 5 or len({day['date'] for day in days}) != len(days):
        raise ValueError('Incomplete forecast')
    return {'schema': 1, 'source': 'AEMET', 'municipality': 'Calvià', 'municipalityId': '07011', 'url': 'https://www.aemet.es/es/eltiempo/prediccion/municipios/calvia-id07011', 'issuedAt': int(issued.timestamp()), 'checkedAt': int(checked_at), 'days': days}

def main():
    request = urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0 (Homebase public municipal forecast)'})
    with urllib.request.urlopen(request, timeout=25) as response:
        if response.geturl().split('/')[2] != 'www.aemet.es':
            raise ValueError('Unexpected redirect')
        raw = response.read(500001)
        if len(raw) > 500000:
            raise ValueError('Oversized forecast')
    forecast = parse_forecast(raw)
    target = Path(__file__).parent / 'data' / 'forecast-07011.json'
    target.parent.mkdir(exist_ok=True)
    temporary = target.with_suffix('.tmp')
    temporary.write_text(json.dumps(forecast, ensure_ascii=False), encoding='utf-8')
    temporary.replace(target)
    print(f"Published {len(forecast['days'])} days; issued {forecast['issuedAt']}")

if __name__ == '__main__':
    main()
