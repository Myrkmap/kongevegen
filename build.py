"""
build.py — les lag frå QGIS GeoPackage, reprosjekter til WGS84, skriv JS-datafiler.
Køyr frå rota av prosjektet: python build.py
"""
import geopandas as gpd
import json
import sqlite3

GPKG = 'qgis/kongevegen.gpkg'

def get_layer_names():
    conn = sqlite3.connect(GPKG)
    names = [r[0] for r in conn.execute(
        "SELECT table_name FROM gpkg_contents WHERE data_type='features'")]
    conn.close()
    return names

def classify_layers(names):
    """Finn riktig lagnamn uavhengig av eksakte tabelnamn."""
    result = {}
    for name in names:
        lower = name.lower()
        if 'bilde' in lower:
            result['bilde'] = name
        elif 'punkt' in lower:
            result['punkt'] = name
        elif 'stadsnavn' in lower or 'stadnamn' in lower:
            result['stadnamn'] = name
        else:
            result['veg'] = name
    if len(result) != 4:
        raise RuntimeError(f'Forventa 4 lag, fann: {result}')
    return result

def round_coords(coords, p=7):
    if isinstance(coords[0], list):
        return [round_coords(c, p) for c in coords]
    return [round(c, p) for c in coords]

def build_layer(layer_name, var_name, out_path):
    gdf = gpd.read_file(GPKG, layer=layer_name)
    gdf = gdf.to_crs('EPSG:4326').copy()

    # Legg til fid-felt (trengst av MapLibre promoteId)
    gdf.insert(0, 'fid', range(1, len(gdf) + 1))

    # Konverter float-kolumnar som berre har 0.0/1.0 til boolean
    import pandas as pd
    for col in gdf.select_dtypes(include='float').columns:
        vals = gdf[col].dropna().unique()
        if set(vals).issubset({0.0, 1.0}):
            gdf[col] = gdf[col].apply(lambda v: bool(v) if pd.notna(v) else None)

    # Strip mellomrom frå tekstfelt
    for col in gdf.select_dtypes(include=['object', 'string']).columns:
        gdf[col] = gdf[col].apply(lambda v: v.strip() if isinstance(v, str) else v)

    # Fjern interne QGIS-felt som ikkje trengst i kartet
    drop_cols = [c for c in ('objekt_id',) if c in gdf.columns]
    if drop_cols:
        gdf = gdf.drop(columns=drop_cols)

    # Serialiser til GeoJSON og avrund koordinatar
    geojson = json.loads(gdf.to_json(na='null'))
    for feat in geojson['features']:
        geom = feat.get('geometry')
        if geom and geom.get('coordinates'):
            geom['coordinates'] = round_coords(geom['coordinates'])

    js = f'const {var_name} = ' + json.dumps(geojson, ensure_ascii=False) + ';\n'
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(js)

    n = len(geojson['features'])
    print(f'  {var_name}: {n} features -> {out_path}')

layer_names = get_layer_names()
layers = classify_layers(layer_names)

print('Bygger kartdata frå', GPKG)
build_layer(layers['veg'],      'KONGEVEGEN',         'data/kongevegen.js')
build_layer(layers['punkt'],    'KONGEVEGEN_PUNKT',    'data/kongevegen_punkt.js')
build_layer(layers['stadnamn'], 'KONGEVEGEN_STADNAMN', 'data/kongevegen_stadnamn.js')
build_layer(layers['bilde'],    'KONGEVEGEN_BILDE',    'data/kongevegen_bilde.js')
print('Ferdig.')
