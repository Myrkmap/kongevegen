import json
from pyproj import Transformer

transformer = Transformer.from_crs("EPSG:25832", "EPSG:4326", always_xy=True)

def convert_coords(coords):
    if isinstance(coords[0], list):
        return [convert_coords(c) for c in coords]
    lon, lat = transformer.transform(coords[0], coords[1])
    return [round(lon, 7), round(lat, 7)]

def convert_file(in_path, out_path, var_name):
    with open(in_path, encoding='utf-8') as f:
        data = json.load(f)

    for feature in data['features']:
        geom = feature.get('geometry')
        if geom is not None and geom.get('coordinates') is not None:
            geom['coordinates'] = convert_coords(geom['coordinates'])
        for key, val in feature['properties'].items():
            if isinstance(val, str):
                feature['properties'][key] = val.strip()

    data.pop('crs', None)
    js_content = f'const {var_name} = ' + json.dumps(data, ensure_ascii=False) + ';\n'

    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(js_content)

    print(f"Done: {in_path} -> {out_path} ({len(data['features'])} features)")

convert_file('data/kongevegen.geojson',         'data/kongevegen.js',         'KONGEVEGEN')
convert_file('data/kongevegen_punkt.geojson',    'data/kongevegen_punkt.js',    'KONGEVEGEN_PUNKT')
convert_file('data/kongevegen_stadnamn.geojson', 'data/kongevegen_stadnamn.js', 'KONGEVEGEN_STADNAMN')
convert_file('data/kongevegen_bilde.geojson',    'data/kongevegen_bilde.js',    'KONGEVEGEN_BILDE')
