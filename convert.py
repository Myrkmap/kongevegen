import json
from pyproj import Transformer

transformer = Transformer.from_crs("EPSG:25832", "EPSG:4326", always_xy=True)

with open('data/kongevegen.geojson', encoding='utf-8') as f:
    data = json.load(f)

def convert_coords(coords):
    if isinstance(coords[0], list):
        return [convert_coords(c) for c in coords]
    lon, lat = transformer.transform(coords[0], coords[1])
    return [round(lon, 7), round(lat, 7)]

for feature in data['features']:
    geom = feature['geometry']
    geom['coordinates'] = convert_coords(geom['coordinates'])
    # Strip leading/trailing whitespace and newlines from string fields
    for key, val in feature['properties'].items():
        if isinstance(val, str):
            feature['properties'][key] = val.strip()

# Remove CRS field (not valid in GeoJSON RFC 7946)
data.pop('crs', None)

js_content = 'const KONGEVEGEN = ' + json.dumps(data, ensure_ascii=False) + ';\n'

with open('data/kongevegen.js', 'w', encoding='utf-8') as f:
    f.write(js_content)

print(f"Done. {len(data['features'])} features converted.")
reserveveg = sum(1 for f in data['features'] if f['properties'].get('Reserveveg') is True)
print(f"Reserveveg: {reserveveg}, Ordinær: {len(data['features']) - reserveveg}")
