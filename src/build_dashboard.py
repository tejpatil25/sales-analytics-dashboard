"""Build the self-contained Sales_Analytics_Dashboard.html from the cleaned Superstore data.

Called from the notebook (Part 4), or from the command line:

    python src/build_dashboard.py

The dashboard needs every one of the 9,994 order lines so that each filter can
re-aggregate in the browser. To keep the file small, repeated text (product names,
customers, cities, order IDs) is stored once in a lookup list and each line refers
to it by position ("dictionary encoding"). Nothing is sampled or rounded: Sales and
Profit keep their full precision.
"""
from __future__ import annotations

import base64
import json
from datetime import date
from pathlib import Path

import pandas as pd

EPOCH = pd.Timestamp('2014-01-01')
SHIP_ORDER = ['Same Day', 'First Class', 'Second Class', 'Standard Class']
FONT_FILES = [
    ('Barlow', 400, 'barlow-400.woff2'),
    ('Barlow', 500, 'barlow-500.woff2'),
    ('Barlow', 600, 'barlow-600.woff2'),
    ('Barlow Semi Condensed', 500, 'barlow-semi-condensed-500.woff2'),
    ('Barlow Semi Condensed', 600, 'barlow-semi-condensed-600.woff2'),
    ('Barlow Semi Condensed', 700, 'barlow-semi-condensed-700.woff2'),
]


def _codes(values: pd.Series, order: list) -> list[int]:
    """Replace each value with its position in `order`."""
    lookup = {v: i for i, v in enumerate(order)}
    codes = values.map(lookup)
    if codes.isna().any():
        raise ValueError(f'{values.name}: value missing from lookup list')
    return codes.astype(int).tolist()


def encode(df: pd.DataFrame) -> tuple[dict, dict]:
    """Return (dims, rows): lookup lists and one column-array per field."""
    df = df.sort_values('Row ID').reset_index(drop=True)

    years = sorted(int(y) for y in df['Order Date'].dt.year.unique())
    regions = sorted(df['Region'].unique())
    segments = sorted(df['Segment'].unique())
    categories = sorted(df['Category'].unique())
    discounts = sorted(float(d) for d in df['Discount'].unique())

    sub_pairs = df[['Sub-Category', 'Category']].drop_duplicates().sort_values(['Category', 'Sub-Category'])
    subcats = [[s, categories.index(c)] for s, c in sub_pairs.itertuples(index=False)]
    sub_index = {s: i for i, (s, _) in enumerate(subcats)}

    state_pairs = df[['State', 'Region']].drop_duplicates().sort_values('State')
    if state_pairs['State'].duplicated().any():
        raise ValueError('a state belongs to more than one region')
    states = [[s, regions.index(r)] for s, r in state_pairs.itertuples(index=False)]
    state_index = {s: i for i, (s, _) in enumerate(states)}

    place_pairs = df[['City', 'State']].drop_duplicates().sort_values(['City', 'State'])
    places = [[c, state_index[s]] for c, s in place_pairs.itertuples(index=False)]
    place_index = {(c, states[s][0]): i for i, (c, s) in enumerate(places)}

    cust = df[['Customer ID', 'Customer Name', 'Segment']].drop_duplicates().sort_values('Customer ID')
    if cust['Customer ID'].duplicated().any():
        raise ValueError('a customer has more than one name or segment')
    customers = [[i, n, segments.index(s)] for i, n, s in cust.itertuples(index=False)]

    prod = df[['Product ID', 'Sub-Category']].drop_duplicates().sort_values('Product ID')
    if prod['Product ID'].duplicated().any():
        raise ValueError('a product ID belongs to more than one sub-category')
    products = [[p, sub_index[s]] for p, s in prod.itertuples(index=False)]

    pnames = sorted(df['Product Name'].unique())
    postal = sorted(df['Postal Code'].unique())
    orders = sorted(df['Order ID'].unique())

    dims = {
        'years': years, 'regions': regions, 'segments': segments, 'categories': categories,
        'subcats': subcats, 'shipModes': SHIP_ORDER, 'states': states, 'places': places,
        'postal': postal, 'customers': customers, 'products': products, 'pnames': pnames,
        'orders': orders, 'discounts': discounts,
    }

    place_codes = [place_index[(c, s)] for c, s in zip(df['City'], df['State'])]
    rows = {
        'id': df['Row ID'].astype(int).tolist(),
        'o': _codes(df['Order ID'], orders),
        'od': (df['Order Date'] - EPOCH).dt.days.astype(int).tolist(),
        'sd': df['Shipping Days'].astype(int).tolist(),
        'sm': _codes(df['Ship Mode'], SHIP_ORDER),
        'c': _codes(df['Customer ID'], [c[0] for c in customers]),
        'pl': place_codes,
        'pc': _codes(df['Postal Code'], postal),
        'pr': _codes(df['Product ID'], [p[0] for p in products]),
        'pn': _codes(df['Product Name'], pnames),
        's': [float(v) for v in df['Sales']],
        'q': df['Quantity'].astype(int).tolist(),
        'd': _codes(df['Discount'].astype(float), discounts),
        'p': [float(v) for v in df['Profit']],
    }

    # Round-trip checks: every line decodes back to its original values
    seg_of_row = [customers[c][2] for c in rows['c']]
    reg_of_row = [states[places[p][1]][1] for p in rows['pl']]
    cat_of_row = [subcats[products[p][1]][1] for p in rows['pr']]
    assert seg_of_row == _codes(df['Segment'], segments)
    assert reg_of_row == _codes(df['Region'], regions)
    assert cat_of_row == _codes(df['Category'], categories)
    assert [subcats[products[p][1]][0] for p in rows['pr']] == df['Sub-Category'].tolist()
    return dims, rows


def font_css(fonts_dir: Path) -> str:
    rules = []
    for family, weight, filename in FONT_FILES:
        data = base64.b64encode((fonts_dir / filename).read_bytes()).decode('ascii')
        rules.append(
            f"@font-face{{font-family:'{family}';font-style:normal;font-weight:{weight};font-display:swap;"
            f"src:url(data:font/woff2;base64,{data}) format('woff2');}}")
    return '\n'.join(rules)


def build_dashboard(df: pd.DataFrame, cleaning_log: pd.DataFrame, insights: list[str],
                    template_path: Path, fonts_dir: Path, out_path: Path,
                    column_use: pd.DataFrame | None = None) -> dict:
    dims, rows = encode(df)
    meta = {
        'built': date.today().isoformat(),
        'source': 'Kaggle "Sample - Superstore"',
        'lines': len(df),
        'originalColumns': 21,
        'country': sorted(df['Country'].unique()),
        'cleaningLog': json.loads(cleaning_log.to_json(orient='records')),
        'insights': list(insights),
        'columnUse': [] if column_use is None else column_use.values.tolist(),
    }
    payload = json.dumps({'meta': meta, 'dims': dims, 'rows': rows}, ensure_ascii=False,
                         separators=(',', ':'))
    payload = payload.replace('</', '<\\/')   # never close the <script> tag early

    html = Path(template_path).read_text(encoding='utf-8')
    for marker in ('/*@FONTS@*/', '@DATA@'):
        if html.count(marker) != 1:
            raise ValueError(f'template must contain {marker} exactly once')
    html = html.replace('/*@FONTS@*/', font_css(Path(fonts_dir))).replace('@DATA@', payload)
    Path(out_path).write_text(html, encoding='utf-8')

    return {
        'output': Path(out_path).name,
        'file size (KB)': round(Path(out_path).stat().st_size / 1024),
        'embedded data (KB)': round(len(payload.encode('utf-8')) / 1024),
        'order lines': len(rows['s']),
        'orders': len(dims['orders']),
        'customers': len(dims['customers']),
        'products (IDs)': len(dims['products']),
        'product names': len(dims['pnames']),
        'city and state places': len(dims['places']),
        'states': len(dims['states']),
    }


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    clean = pd.read_csv(root / 'data' / 'processed' / 'superstore_cleaned.csv',
                        dtype={'Postal Code': str}, parse_dates=['Order Date', 'Ship Date'],
                        encoding='utf-8')
    log = pd.read_csv(root / 'outputs' / 'cleaning_log.csv')
    insights_file = root / 'outputs' / 'insights.csv'
    found = pd.read_csv(insights_file)['Insight'].tolist() if insights_file.exists() else []
    use_file = root / 'outputs' / 'column_usage.csv'
    use = pd.read_csv(use_file) if use_file.exists() else None
    report = build_dashboard(clean, log, found, root / 'src' / 'dashboard_template.html',
                             root / 'assets' / 'fonts', root / 'Sales_Analytics_Dashboard.html', use)
    for k, v in report.items():
        print(f'{k}: {v}')
