"""Check Sales_Analytics_Dashboard.html against pandas in a real (headless) browser.

What it checks:
  1. KPIs, YoY and table counts match pandas for nine filter combinations
  2. Turning off every Region shows the "no data" message, and Reset brings the data back
  3. The trend chart drills down Year > Quarter > Month
  4. Table search ignores accents ("franzosisch" finds "Französisch")
  5. The page does not scroll sideways on a 390 px phone screen
  6. No JavaScript errors and no network requests (the file must work offline)

Setup (one time):
    pip install playwright
    playwright install chromium

Run from the project folder:
    python tests/check_dashboard.py
"""
import asyncio
import re
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import pandas as pd
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / 'Sales_Analytics_Dashboard.html').as_uri()
df = pd.read_csv(ROOT / 'data' / 'processed' / 'superstore_cleaned.csv', dtype={'Postal Code': str})

MINUS = '−'   # the dashboard prints a true minus sign
YEARS = ['2014', '2015', '2016', '2017']

COMBOS = [
    {},
    {'Year': ['2016']},
    {'Year': ['2014']},
    {'Region': ['West']},
    {'Segment': ['Corporate'], 'Category': ['Furniture']},
    {'Year': ['2015', '2017'], 'Region': ['East', 'South'], 'Segment': ['Home Office']},
    {'Year': ['2017'], 'Region': ['Central'], 'Category': ['Technology']},
    {'Year': ['2017'], 'Region': ['South'], 'Segment': ['Consumer'], 'Category': ['Office Supplies']},
    {'Year': ['2014'], 'Region': ['Central'], 'Segment': ['Home Office'], 'Category': ['Furniture']},
]


def dollars(x):
    """Same rounding rule as the dashboard: half-up from the exact 4-decimal value."""
    q = (Decimal(round(abs(x) * 10000)) / 10000).quantize(Decimal('0.01'), ROUND_HALF_UP)
    return (MINUS if x < 0 and q != 0 else '') + f'${q:,}'


def expected(filters):
    """What the dashboard should show for a filter combination, computed with pandas."""
    rows = df.copy()
    for col, values in filters.items():
        rows = rows[rows[col].astype(str).isin(values)]

    # YoY: latest selected year vs the year before, with the other filters applied
    others = df.copy()
    for col, values in filters.items():
        if col != 'Year':
            others = others[others[col].astype(str).isin(values)]
    last = max(int(y) for y in filters.get('Year', YEARS))
    if last == 2014:
        yoy = 'n/a'
    else:
        cur = others.loc[others['Year'] == last, 'Sales'].sum()
        prev = others.loc[others['Year'] == last - 1, 'Sales'].sum()
        change = (cur - prev) / prev * 100
        yoy = ('+' if change > 0 else MINUS) + f'{abs(change):.1f}%'

    margin = rows['Profit'].sum() / rows['Sales'].sum() * 100
    return {
        'lines': f'{len(rows):,}',
        'sales': dollars(rows['Sales'].sum()),
        'profit': dollars(rows['Profit'].sum()),
        'margin': (MINUS if margin < 0 else '') + f'{abs(margin):.1f}%',
        'orders': f"{rows['Order ID'].nunique():,}",
        'yoy': yoy,
        'products': rows['Product ID'].nunique(),
        'places': rows.groupby(['City', 'State']).ngroups,
        'customers': rows['Customer ID'].nunique(),
    }


def chip(page, group, label):
    return page.locator(f'fieldset.fgroup:has(legend:text-is("{group}")) button.chip:not(.all)',
                        has_text=re.compile('^' + re.escape(label) + '$'))


async def apply(page, filters):
    if await page.is_enabled('#resetBtn'):
        await page.click('#resetBtn')
    for group, labels in filters.items():
        for label in labels:
            await chip(page, group, label).click()
    await page.wait_for_timeout(150)


async def table_total(page, selector):
    text = await page.inner_text(selector)
    found = re.search(r'of ([\d,]+)', text) or re.search(r'^([\d,]+)', text)
    return int(found.group(1).replace(',', ''))


async def read_dashboard(page):
    values = await page.locator('#kpis .k-value').all_inner_texts()
    status = await page.inner_text('#rowStatus')
    got = {'lines': re.search(r'Showing ([\d,]+)', status).group(1), 'sales': values[0], 'profit': values[1],
           'margin': values[2], 'orders': values[3], 'yoy': values[4].strip()}
    await page.evaluate("location.hash = 'product'")
    await page.wait_for_timeout(300)
    got['products'] = await table_total(page, '#t-prod .tcount')
    await page.evaluate("location.hash = 'region'")
    await page.wait_for_timeout(300)
    got['places'] = await table_total(page, '#t-city .tcount')
    got['customers'] = await table_total(page, '#t-cust .tcount')
    await page.evaluate("location.hash = 'overview'")
    await page.wait_for_timeout(200)
    return got


async def main():
    failures = []

    def check(name, ok, detail=''):
        print(('PASS ' if ok else 'FAIL ') + name + (f'  {detail}' if detail else ''))
        if not ok:
            failures.append(name)

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={'width': 1440, 'height': 900})
        js_errors, requests = [], []
        page.on('pageerror', lambda e: js_errors.append(str(e)))
        page.on('console', lambda m: js_errors.append(m.text) if m.type == 'error' else None)
        page.on('request', lambda r: requests.append(r.url)
                if not r.url.startswith(('file:', 'data:', 'blob:')) else None)
        await page.goto(URL + '#overview')
        await page.wait_for_timeout(1000)

        # 1. Filter combinations
        for filters in COMBOS:
            await apply(page, filters)
            got, want = await read_dashboard(page), expected(filters)
            diff = {k: (got[k], want[k]) for k in want if got[k] != want[k]}
            check(f'filters {filters or "none"}', not diff,
                  diff if diff else f"{got['sales']} sales, {got['orders']} orders, YoY {got['yoy']}")

        # 2. No-data message
        await apply(page, {'Region': ['West']})
        await chip(page, 'Region', 'West').click()          # now no region is selected
        await page.wait_for_timeout(200)
        check('no-data message appears', await page.is_visible('#empty'), await page.inner_text('#emptyWhy'))
        await page.click('#emptyReset')
        await page.wait_for_timeout(200)
        check('reset restores all lines', 'Showing 9,994 of 9,994' in await page.inner_text('#rowStatus'))

        # 3. Drill-down: Years > click 2016 > click Q4
        await page.click('#trendGran button[data-g="year"]')
        box = await page.locator('#c-trend .overlay').bounding_box()
        await page.mouse.click(box['x'] + box['width'] * 0.625, box['y'] + 150)   # third of four years
        await page.wait_for_timeout(200)
        box = await page.locator('#c-trend .overlay').bounding_box()
        await page.mouse.click(box['x'] + box['width'] * 0.875, box['y'] + 150)   # fourth quarter
        await page.wait_for_timeout(200)
        crumbs = ' '.join((await page.inner_text('#trendCrumbs')).split())
        check('drill-down reaches Q4 2016 months', 'Q4 2016' in crumbs
              and await page.inner_text('#trendTitle') == 'Sales and profit by month', crumbs)

        # 4. Accent-insensitive search
        await page.evaluate("location.hash = 'region'")
        await page.wait_for_timeout(400)
        await page.fill('#t-cust input', 'franzosisch')
        await page.wait_for_timeout(200)
        names = await page.locator('#t-cust tbody td:nth-child(2)').all_inner_texts()
        check('search ignores accents', any('Französisch' in n for n in names), str(names))

        # 5. Phone width
        phone = await browser.new_page(viewport={'width': 390, 'height': 844})
        for name in ['overview', 'product', 'region']:
            await phone.goto(URL + '#' + name)
            await phone.wait_for_timeout(700)
            width = await phone.evaluate('document.documentElement.scrollWidth')
            check(f'no sideways scroll on a phone ({name})', width <= 390, f'page width {width}px')

        # 6. Errors and network
        check('no JavaScript errors', not js_errors, str(js_errors))
        check('no network requests', not requests, str(requests))
        await browser.close()

    print()
    print('All checks passed.' if not failures else f'{len(failures)} check(s) failed.')
    sys.exit(1 if failures else 0)


if __name__ == '__main__':
    asyncio.run(main())
