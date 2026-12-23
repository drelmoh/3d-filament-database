import csv, json, re, shutil, subprocess, urllib.parse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path

HERE = Path(__file__).parent
RAW = 'https://raw.githubusercontent.com/'
STUDIO = RAW + 'bambulab/BambuStudio/master/resources/profiles/BBL/filament/'
CODES = STUDIO + 'filaments_color_codes.json'
SPOOLMAN = RAW + 'Donkie/SpoolmanDB/main/filaments/bambulab.json'
FAN = RAW + 'piitaya/bambu-filaments/main/filaments.json'
PAGES = {'bambu': 'https://github.com/bambulab/BambuStudio/tree/master/resources/profiles/BBL/filament',
         'spoolmandb': 'https://github.com/Donkie/SpoolmanDB', 'bambu-filaments': 'https://github.com/piitaya/bambu-filaments'}
PROFILE_NAMES = {'ASA Aero': 'ASA-Aero', 'Support for PLA/PETG': 'Support For PLA-PETG', 'Support for PA/PET': 'Support For PA PET',
                 'Support for PLA': 'Support For PLA', 'Support for ABS': 'Support for ABS'}
SPOOL_GROUPS = {
    'PLA Basic': ('PLA', '{color_name}'), 'PLA Matte': ('PLA', 'Matte {color_name}'), 'PLA Silk': ('PLA', 'Silk {color_name}'),
    'PLA Silk+': ('PLA', 'Silk+ {color_name}'), 'PLA Metal': ('PLA', '{color_name} Metallic'), 'PLA Galaxy': ('PLA', '{color_name} Galaxy'),
    'PLA Sparkle': ('PLA', '{color_name} Sparkle'), 'PLA Glow': ('PLA', 'Glow {color_name}'), 'PLA Translucent': ('PLA', 'Translucent {color_name}'),
    'PLA Lite': ('PLA', 'Lite {color_name}'), 'PLA Aero': ('PLA', 'Aero {color_name}'), 'PLA Pure': ('PLA', 'Pure {color_name}'),
    'PLA Palette': ('PLA', 'Palette {color_name}'), 'PLA Tough+': ('PLA', 'Tough+ {color_name}'), 'PLA Marble': ('PLA', '{color_name}'),
    'PLA Wood': ('PLA+WOOD', '{color_name}'), 'PETG Basic': ('PETG', '{color_name}'), 'PETG Translucent': ('PETG', '{color_name}'),
    'PETG Matte': ('PETG', 'Matte {color_name}'), 'PETG HF': ('PETG', 'HF {color_name}'), 'PC FR': ('PC', 'FR {color_name}'),
    'TPU for AMS': ('TPU', 'For AMS {color_name}'), 'TPU 95A HF': ('TPU-95A', 'HF {color_name}'), 'TPU 90A': ('TPU-90A', '{color_name}'),
    'TPU 85A': ('TPU-85A', '{color_name}'), 'TPU 75A (2.85mm)': ('TPU-75A', '{color_name}'), 'ASA Aero': ('ASA', '{color_name}'),
    'Support for ABS': ('ABS', 'Support for {color_name}'), 'Support for PA/PET': ('PA', 'Support for {color_name}'),
    'Support for PLA': ('PLA', 'Support for PLA {color_name}'), 'Support for PLA/PETG': ('PLA', 'Support for PLA/PETG {color_name}')}
PATTERNS = {'单色': 'solid', '渐变色': 'gradient', '多拼色': 'multicolor'}


def fetch(url, needed=True):
    r = subprocess.run(['curl', '-sSLf', '-m', '30', '--retry', '2', url], capture_output=True)
    if r.returncode:
        if needed:
            raise SystemExit('Could not download ' + url)
        return None
    return json.loads(r.stdout)


def profile(kind):
    data = fetch(STUDIO + urllib.parse.quote('Bambu ' + PROFILE_NAMES.get(kind, kind) + ' @base.json'), False)
    found, depth = {}, 0
    while data and depth < 6:
        for key, value in data.items():
            found.setdefault(key, value[0] if isinstance(value, list) and value else value)
        parent = data.get('inherits')
        data = fetch(STUDIO + urllib.parse.quote(parent + '.json'), False) if parent else None
        depth += 1
    return found


def number(value):
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return int(v) if v == int(v) else v


def calculator_type(kind):
    if kind.startswith('Support') or kind == 'PVA':
        return 'Support'
    if kind.startswith('PLA'):
        return {'PLA Matte': 'PLA Matte', 'PLA Silk': 'PLA Silk', 'PLA Silk+': 'PLA Silk', 'PLA Wood': 'PLA Wood', 'PLA-CF': 'PLA-CF'}.get(kind, 'PLA')
    if kind == 'PETG-CF':
        return kind
    for name in ('PETG', 'ABS', 'ASA', 'TPU'):
        if kind.startswith(name):
            return name
    if kind.startswith('PC'):
        return 'PC'
    return 'PA' if kind[:3] in ('PA6', 'PAH', 'PPA') else 'Other'


def color(value):
    h = value.lstrip('#').upper()
    alpha = h[6:] or 'FF'
    return ('#FFFFFF' if alpha == '00' else '#' + h[:6]), alpha != 'FF'


def slug(kind):
    return re.sub(r'[^a-z0-9]+', '-', kind.lower().replace('+', ' plus')).strip('-')


def swatch(rows):
    cols, w, h = 4, 200, 74
    lines = -(-len(rows) // cols)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{cols * w}" height="{lines * h + 10}" font-family="Arial, sans-serif" font-size="12"><rect width="100%" height="100%" fill="#fff"/>']
    for i, r in enumerate(rows):
        x, y = i % cols * w + 10, i // cols * h + 10
        part = 180 / len(r['colors'])
        for n, c in enumerate(r['colors']):
            out.append(f'<rect x="{x + n * part:g}" y="{y}" width="{part:g}" height="38" fill="{c}"/>')
        out.append(f'<rect x="{x}" y="{y}" width="180" height="38" fill="none" stroke="#999"/><text x="{x}" y="{y + 54}" fill="#111">{escape(r["name"])}</text>')
    return ''.join(out) + '</svg>\n'


codes, spool, fan = fetch(CODES)['data'], fetch(SPOOLMAN)['filaments'], fetch(FAN)
kinds = list(dict.fromkeys(x['fila_type'] for x in codes))
with ThreadPoolExecutor(6) as pool:
    profiles = dict(zip(kinds, pool.map(profile, kinds)))
fan_weights = defaultdict(set)
for x in fan:
    if x['weight'] and x['weight'] != 250:
        fan_weights[x['product']].add(x['weight'])

types = {}
for kind in kinds:
    want = SPOOL_GROUPS.get(kind, (kind, '{color_name}'))
    groups = [g for g in spool if (g['material'], g['name']) == want]
    group = {'PLA Marble': lambda g: g.get('pattern') == 'marble', 'PETG Translucent': lambda g: g.get('translucent') is True,
             'ASA Aero': lambda g: g['density'] < 1}.get(kind)
    if group:
        groups = [g for g in groups if group(g)]
    g, p = (groups or [None])[0], profiles[kind]
    get = lambda k: number(p.get(k))
    sizes = sorted({w['weight'] for w in g['weights']} if g else fan_weights[kind])
    types[kind] = {
        'calculatorType': calculator_type(kind), 'spoolWeights': sizes,
        'emptySpoolWeight': g['weights'][0].get('spool_weight') if g else None,
        'diameter': 2.85 if '2.85' in kind else 1.75,
        'density': get('filament_density') or (g and g['density']),
        'nozzleTemp': get('nozzle_temperature') or (g and g['extruder_temp']),
        'nozzleTempMin': get('nozzle_temperature_range_low'), 'nozzleTempMax': get('nozzle_temperature_range_high'),
        'bedTemp': get('textured_plate_temp') or (g and g['bed_temp']),
        'guideCostPerKgUsd': get('filament_cost'),
        'settingsSource': 'bambu' if p else 'spoolmandb' if g else None, 'spoolSource': 'spoolmandb' if g else 'bambu-filaments' if sizes else None}

rows, fixes = [], []
by_code = {x['sku']: x for x in fan if x['sku']}
for x in codes:
    pairs = [color(c) for c in x['fila_color']]
    name = x['fila_color_name']['en'].strip()
    rows.append({'brand': 'Bambu Lab', 'code': x['fila_color_code'], 'type': x['fila_type'], 'name': name, 'colors': [c for c, _ in pairs],
                 'pattern': PATTERNS[x['fila_color_type']], 'seeThrough': any(a for _, a in pairs) or 'Translucent' in x['fila_type'], 'source': 'bambu'})
    other = by_code.get(x['fila_color_code'])
    if other and {color(c)[0] for c in other['color_hexes']} != {c for c, _ in pairs}:
        fixes.append((x['fila_type'], name, ' '.join(c for c, _ in pairs), ' '.join(color(c)[0] for c in other['color_hexes'])))
known = {r['code'] for r in rows}
names = {(r['type'], r['name'].lower()) for r in rows}
for x in fan:
    if x['sku'] in known or (x['product'], (x['color_name'] or '').lower()) in names:
        continue
    known.add(x['sku'])
    names.add((x['product'], x['color_name'].lower()))
    pairs = [color(c) for c in x['color_hexes']]
    rows.append({'brand': 'Bambu Lab', 'code': x['sku'] or None, 'type': x['product'], 'name': x['color_name'], 'colors': [c for c, _ in pairs],
                 'pattern': 'solid' if len(pairs) == 1 else 'multicolor', 'seeThrough': any(a for _, a in pairs), 'source': 'bambu-filaments'})

order = sorted(kinds, key=str.lower)
rows.sort(key=lambda r: (r['type'].lower(), r['name'].lower(), r['code'] or ''))
assert rows and all(r['type'] in types and r['name'] and re.fullmatch(r'(#[0-9A-F]{6} ?)+', ' '.join(r['colors'])) for r in rows)
dump = lambda d, **k: json.dumps(d, ensure_ascii=False, **k) + '\n'
(HERE / 'filaments.json').write_text(dump({'version': 1, 'sources': PAGES, 'types': {k: types[k] for k in order}, 'filaments': rows}, indent=1), 'utf-8')
small = {'version': 1, 'types': {k: [types[k]['calculatorType'], types[k]['spoolWeights']] for k in order},
         'filaments': [[r['brand'], r['type'], r['name'], r['colors'], r['code']] for r in rows]}
(HERE / 'filament-list.json').write_text(dump(small, separators=(',', ':')), 'utf-8')
with open(HERE / 'filaments.csv', 'w', newline='', encoding='utf-8') as f:
    out = csv.writer(f)
    keys = ['calculatorType', 'spoolWeights', 'emptySpoolWeight', 'diameter', 'density', 'nozzleTemp', 'nozzleTempMin', 'nozzleTempMax', 'bedTemp', 'guideCostPerKgUsd']
    out.writerow(['brand', 'code', 'type', 'name', 'colors', 'pattern', 'seeThrough'] + keys + ['source'])
    for r in rows:
        t = types[r['type']]
        out.writerow([r['brand'], r['code'], r['type'], r['name'], ' '.join(r['colors']), r['pattern'], r['seeThrough']]
                     + [' or '.join(map(str, t[k])) if isinstance(t[k], list) else t[k] for k in keys] + [r['source']])

folder = HERE / 'types'
shutil.rmtree(folder, ignore_errors=True)
folder.mkdir()
show = lambda v, unit='': 'Unknown' if v in (None, []) else (' or '.join(f'{x:,}' for x in v) if isinstance(v, list) else str(v)) + unit
credit = {'bambu': f'[Bambu Lab]({PAGES["bambu"]})', 'spoolmandb': f'[SpoolmanDB]({PAGES["spoolmandb"]})', 'bambu-filaments': f'[Bambu Filaments]({PAGES["bambu-filaments"]})', None: 'None found'}
table = []
for kind in order:
    t, mine = types[kind], [r for r in rows if r['type'] == kind]
    (folder / (slug(kind) + '.svg')).write_text(swatch(mine), 'utf-8')
    span = f'{t["nozzleTempMin"]} to {t["nozzleTempMax"]} °C' if t['nozzleTempMin'] else show(t['nozzleTemp'], ' °C')
    text = f'''# Bambu Lab {kind}

![Colors of {kind}]({slug(kind)}.svg)

| Detail | Value |
|---|---|
| Spool weight | {show(t["spoolWeights"], " g")} |
| Empty spool | {show(t["emptySpoolWeight"], " g")} |
| Diameter | {t["diameter"]} mm |
| Density | {show(t["density"], " g/cm³")} |
| Nozzle temperature | {span} |
| Bed temperature (textured plate) | {show(t["bedTemp"], " °C")} |
| Cost guide | {"Unknown" if t["guideCostPerKgUsd"] is None else f"${t['guideCostPerKgUsd']:.2f} per kg"} |

Settings: {credit[t["settingsSource"]]}. Spool weight: {credit[t["spoolSource"]]}.

| Color | Color code | Product code | Kind | Source |
|---|---|---|---|---|
''' + ''.join(f'| {r["name"]} | {", ".join("`" + c + "`" for c in r["colors"])} | {r["code"] or "Unknown"} | {r["pattern"].capitalize()} | {credit[r["source"]]} |\n' for r in mine)
    (folder / (slug(kind) + '.md')).write_text(text, 'utf-8')
    table.append(f'| [{kind}](types/{slug(kind)}.md) | {len(mine)} | {show(t["spoolWeights"], " g")} | {span} | {show(t["density"])} |')
template = (HERE / 'README.template.md').read_text('utf-8')
n = Counter(r['source'] for r in rows)
(HERE / 'README.md').write_text(template.replace('{TOTAL}', str(len(rows))).replace('{TYPES}', str(len(kinds))).replace('{OFFICIAL}', str(n['bambu'])).replace('{FAN}', str(n['bambu-filaments']))
    .replace('{TABLE}', '\n'.join(table)).replace('{FIXES}', '\n'.join(f'| {a} {b} | {c} | {d} |' for a, b, c, d in fixes)), 'utf-8')
print(len(rows), len(kinds), dict(n), 'fixes', len(fixes))
for k in order:
    print(k, list(types[k].values()))
print('same type and name', [k for k, v in Counter((r['type'], r['name']) for r in rows).items() if v > 1])
print('fan only', [(r['type'], r['name'], r['code'], r['colors']) for r in rows if r['source'] != 'bambu'])
