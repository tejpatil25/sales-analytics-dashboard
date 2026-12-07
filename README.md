# Sales Analytics Dashboard

An end-to-end analytics project on the Kaggle "Sample - Superstore" dataset: a cleaning and analysis notebook in pandas, 13 static charts in Matplotlib and Seaborn, and an interactive business intelligence report that is a single HTML file and works offline.

**Author:** Tejal Patil, B.Tech Artificial Intelligence and Data Science

**Data:** 9,994 order lines, 5,009 orders, 793 customers, 21 columns, orders placed from 3 January 2014 to 30 December 2017

| Headline (no filters) | Value |
|---|---|
| Sales | $2,297,200.86 |
| Profit | $286,397.02 |
| Margin | 12.5% |
| Orders | 5,009 |
| Customers | 793 |
| Sales growth, 2017 vs 2016 | +20.4% |

![Overview page](docs/screenshot_overview.png)

---

## 1. What is in the folder

```
Sales_Analytics_Dashboard/
├── Sales_Analytics_Dashboard.html   the interactive report (double-click to open)
├── Sales_Analytics.ipynb            cleaning, analysis and charts, run top to bottom with outputs
├── README.md                        this file
├── requirements.txt                 Python packages for the notebook
├── data/
│   ├── raw/Sample - Superstore.csv          original file, untouched
│   └── processed/superstore_cleaned.csv     cleaned data: 9,994 rows, 21 original + 8 new columns
├── charts/                          13 PNG charts saved by the notebook
├── outputs/
│   ├── cleaning_log.csv             every cleaning step, values changed, rows after
│   ├── non_ascii_characters.csv     every non-ASCII character left in the data, by row
│   ├── insights.csv                 the 20 written findings
│   ├── column_usage.csv             where each of the 21 columns is used
│   └── tables/                      full analysis tables (all 1,862 products, 604 city places, 793 customers...)
├── src/
│   ├── build_dashboard.py           packs the cleaned data into the HTML template
│   └── dashboard_template.html      the dashboard's HTML, CSS and JavaScript
├── tests/
│   └── check_dashboard.py           browser test: dashboard numbers vs pandas
├── assets/fonts/                    Barlow typeface (SIL Open Font License, OFL.txt)
└── docs/                            screenshots of the three dashboard pages
```

## 2. How to run it

**To view the dashboard:** double-click `Sales_Analytics_Dashboard.html`. It opens in any modern browser (Chrome, Edge, Firefox, Safari). It needs no internet connection, no server and no installation, because the data, fonts, styles and JavaScript are all inside the one file.

**To rerun the analysis:**

```bash
pip install -r requirements.txt
jupyter notebook Sales_Analytics.ipynb
```

Then choose *Kernel > Restart & Run All*. The notebook reads `data/raw/Sample - Superstore.csv` and rewrites everything else: the cleaned CSV, the charts, the output tables and the dashboard HTML. If the raw file is missing, the notebook stops and says where to put it.

To rebuild only the dashboard from the cleaned CSV: `python src/build_dashboard.py`.

## 3. Using the dashboard

The report is styled as a set of folders: three tabs sit on top of one white sheet.

| Page | What it shows |
|---|---|
| **Overview** | KPI cards for Sales, Profit, Margin %, Orders and year-over-year sales growth; sales and profit for all 48 months with drill-down; sales by category and by segment; a month-by-year heatmap; the five highest-sales months; the ship mode table |
| **Product** | Profit for all 17 sub-categories (loss-makers in red); top 10 products; a discount versus profit scatter of all 9,994 lines; a table of all 12 discount levels; a searchable table of all 1,862 products |
| **Region** | The four regions with best and worst by profit and margin; margin by region and category; all 49 states as ranked bars; a searchable table of all 604 city and state places; a searchable table of all 793 customers |

**Filters.** Year, Region, Segment and Category sit at the top and apply to every KPI, chart and table on all three pages. Each filter starts on *All*. Click one option to focus on it, click others to add them, and click a selected option to remove it. You can also click a category, segment or region row in a chart to filter the whole report to it. If a filter has nothing selected, the report shows a clear message and a *Reset filters* button instead of empty charts.

**Drill-down.** In the trend chart choose *Years*, click a year to see its four quarters, then click a quarter to see its three months. The breadcrumb above the chart takes you back up. Clicking a heatmap cell opens that quarter in the trend chart.

**Exact values.** Every chart has tooltips with exact dollar values. The trend chart has a *Show table* button, and every data table can be searched, sorted by clicking a column heading, and downloaded as CSV. Search ignores accents, so "franzosisch" finds "Französisch".

**About the data.** The button in the top right opens a panel with the cleaning log, the data notes and where each column is used.

**Year-over-year growth.** This compares the latest selected year with the year before it, using the same region, segment and category filters. 2014 is the first year in the data, so it shows *n/a*.

## 4. Data cleaning

Every step logs the number of rows remaining and the number of values the rule changed. No row was removed: the dataset has 9,994 rows at the start and at the end.

| Step | Rule | Values changed | Rows after |
|---|---|---:|---:|
| 1 | Load the file as cp1252 (it is not valid UTF-8); confirm 21 columns, 0 ragged lines, 0 missing values in 209,874 cells | 0 | 9,994 |
| 2a | Replace non-breaking spaces (byte 0xA0) with normal spaces: 427 characters in 225 Product Name values | 225 | 9,994 |
| 2b | Trim leading and trailing spaces from all text (16 Product Name values) | 16 | 9,994 |
| 2c | Log the remaining non-ASCII characters (kept as written) | 0 | 9,994 |
| 3 | Set types; pad 438 four-digit postal codes back to five digits; parse 19,988 dates as M/D/YYYY | 438 | 9,994 |
| 4 | Remove exact duplicates and duplicate Row IDs (none found) | 0 | 9,994 |
| 5 | Add Shipping Days = Ship Date minus Order Date (range 0 to 7) | 9,994 new values | 9,994 |
| 6 | Add Profit Margin % = Profit / Sales x 100 (asserted Sales > 0 on every row) | 9,994 new values | 9,994 |
| 7 | Add Year, Quarter, Month and Year-Month | 39,976 new values | 9,994 |
| 8 | Add Is Loss (1,871 lines) and Is Break-even (65 lines) flags | 19,988 new values | 9,994 |
| 9 | Save the cleaned CSV: 21 original + 8 new columns, UTF-8 | 0 | 9,994 |

For steps 5 to 8, "values changed" counts the new values created.

**Precision.** Sales and Profit keep all their decimal places (4,001 Sales values have three or four). The notebook adds up the original text with Python's `Decimal` before converting to float, to prove nothing is lost: the Sales total is exactly 2,297,200.8603. Numbers are rounded only for display, half-up from the exact four-decimal value, and the dashboard uses the same rule.

**Loading the cleaned CSV yourself.** Use `pd.read_csv(path, dtype={'Postal Code': str})` so the postal codes keep their leading zeros.

### Data quality findings

1. **Customer names also contain non-ASCII characters.** 89 Customer Name values contain ö, ü or ä (for example "Roy Französisch"). After the non-breaking-space fix, 53 Product Name values still contain real characters: curly quotes, é, à and ¾. All are kept as written and logged in `outputs/non_ascii_characters.csv`. Separately, 32 product names contain a double space inside the name; these are also kept as written.
2. **531 city names are 604 different places.** 57 city names exist in more than one state: Springfield and Columbia each appear in 4 states. Grouping by city name alone would merge different cities, so the city table has one row per city and state (604 rows), which covers all 531 names.
3. **32 Product IDs carry two different names**, and 16 names appear under two IDs. This is a known quirk of the source file. The product table is keyed by Product ID (1,862 rows), and an ID with two names shows both, separated by " | ".
4. **Row IDs 3406 and 3407 are identical except for Row ID** (the same chair in order US-2014-150119). They are not exact duplicates, and an order can list the same item twice, so both are kept. Removing one would also break the required totals.

## 5. Where every column is used

| Column | Notebook | Dashboard |
|---|---|---|
| Row ID | Row key; duplicate check | Scatter tooltip for each line |
| Order ID | Order count (5,009); per-order shipping days | Orders KPI; order counts in tables; scatter tooltip |
| Order Date | Year, Quarter, Month, Year-Month; 48-month trend; seasonality | Year filter; trend drill-down; heatmap |
| Ship Date | Shipping Days | Average shipping days in the ship mode table |
| Ship Mode | Ship mode table (all 4) | Ship mode table |
| Customer ID | Customer count (793); customer table | Searchable customer table; customer counts |
| Customer Name | Customer table | Searchable customer table |
| Segment | Segment table and chart | Segment filter; segment chart |
| Country | Audited only | Footer and data notes only |
| City | City table (604 places, 531 names) | Searchable city table |
| State | All 49 states ranked | Ranked state bars; city table |
| Postal Code | Padded to 5 digits; listed per city | Postal codes column in the city table |
| Region | Region comparison; region by category | Region filter; region comparison; region by category grid |
| Product ID | Product table (1,862); top 10 | Searchable product table; top 10 tooltip |
| Product Name | Text fixes; product table; top 10 | Top 10 chart; product table; scatter tooltip |
| Category | Category table | Category filter; category chart; colours in top 10 and scatter |
| Sub-Category | Profit for all 17 | Sub-category profit chart; product table |
| Sales | Every total, chart and table | Every KPI, chart and table |
| Quantity | Units in summary tables | Units in KPIs and tables |
| Discount | Scatter; 12-level table | Scatter; discount table; product table |
| Profit | Every total, margin and loss flag | Every KPI, chart and table |

**Why Country is not charted:** it is "United States" on all 9,994 rows, so a chart or filter would show one bar or one option. It is kept in the cleaned data and stated in the dashboard footer and data notes.

## 6. Key findings

The notebook writes these from all 9,994 lines with no filters. Each one sits under its supporting table in the notebook.

1. Across 2014 to 2017 the store sold $2,297,200.86 and kept $286,397.02 as profit, a 12.5% margin on 5,009 orders from 793 customers.
2. Sales dipped 2.8% in 2015, then grew 29.5% in 2016 and 20.4% in 2017, reaching $733,215.26.
3. The best month was November 2017 with $118,447.83 in sales; 2 of the 48 months ended with a loss (Jul 2014, Jan 2015).
4. Technology is the largest category with $836,154.03 in sales (36.4%) and a 17.4% margin, while Furniture sells $741,999.80 but keeps only 2.5%.
5. Consumer customers bring 50.6% of sales from 409 customers; Home Office is the smallest segment at 18.7% of sales but has the best margin, 14.0%.
6. Standard Class carries 59.8% of orders and takes 5.00 days on average, against 0.05 days for Same Day.
7. 3 of the 17 sub-categories lose money: Tables (-$17,725.48), Bookcases (-$3,472.56) and Supplies (-$1,189.10). Together they lose $22,387.14.
8. Copiers earn the most profit of any sub-category, $55,617.82, at a 37.2% margin.
9. The Canon imageCLASS 2200 Advanced Copier is the top product with $61,599.82 in sales, 2.2 times the second product; 301 of the 1,862 products lost money overall.
10. The lowest discount at which average profit per line turns negative is 30% (-$45.68 per line, with 91.6% of lines at a loss); at 20% it is still $24.70.
11. Lines discounted 30% or more are 13.9% of all lines but lose $135,376.06 in total; at 32%, 45%, 50%, 60%, 70% and 80% every single line lost money.
12. By profit, West is the best region ($108,418.45) and Central the worst ($39,706.36).
13. By margin, West is the best region (14.9%) and Central the worst (7.9%).
14. The weakest region and category pair is Central Furniture: $163,797.16 in sales and a -1.8% margin (-$2,871.05).
15. California leads with $76,381.39 profit; 10 of 49 states lose money, worst Texas (-$25,729.36) and Ohio (-$16,971.38).
16. New York City is the top city with $256,368.16 in sales; Philadelphia, Pennsylvania loses the most, -$13,837.77, and 138 of the 604 city places lose money overall.
17. Sean Miller is the biggest customer by sales ($25,043.05) but Tamara Chand brings the most profit ($8,981.32); 155 of 793 customers are loss-making overall.
18. November is the strongest calendar month ($352,461.07 across four years); September, November and December together bring 42.9% of all sales, while January and February bring 6.7%.
19. The five highest-sales months are November 2017, December 2016, September 2017, December 2017 and September 2014.
20. Shipping time and profit margin are not related: Pearson r = -0.012 and Spearman rho = 0.004 across 9,994 lines.

**What it means for the business:** discounting is the clearest lever. Every discount level from 30% upward loses money on the average line, and those lines lose $135,376 in total, almost half of the profit the store keeps. Furniture, and Tables in particular, is where the losses gather, especially in the Central region. Shipping speed is not the problem: margin is the same whether an order ships the same day or in a week.

## 7. Design decisions

- **Why one HTML file?** The dashboard had to open with a double-click on any computer and work offline. There are no CDN libraries: every chart is drawn with plain SVG or canvas in about 1,200 lines of hand-written JavaScript. The 9,994 lines are embedded as compact JSON, with repeated text such as product names stored once and referenced by number. The whole file is about 1 MB.
- **Why aggregate in the browser?** Each filter change recomputes every number from the 9,994 lines, so all pages always agree with each other and with pandas.
- **Ranked bars instead of a map.** An offline US map would need outside geographic boundary data, so the 49 states are ranked bars, sortable by profit, sales or margin.
- **Average shipping days per order.** Every line in an order shares one ship date and ship mode, so the average is taken over the 5,009 orders. The per-line average is shown next to it in the notebook (the two differ by less than 0.01 days for every mode).
- **Scatter spread.** The 12 discount levels are discrete, so dots are spread sideways inside each level to stop them hiding each other. Their discount value is exact. A *Zoom to ±$1,000* button helps with the dense middle; lines outside that range are pinned to the edge and counted.
- **Colour.** Sales is blue, profit is teal and loss is red, and loss always sits on the negative side of a zero line, so the meaning does not depend on colour alone. The three categories keep one colour each everywhere: walnut for Furniture, manila amber for Office Supplies and violet for Technology. The hues differ in lightness as well as colour, so they stay distinguishable for colour-blind readers.
- **Type.** Barlow and Barlow Semi Condensed, embedded in the file under the SIL Open Font License.
- **Accessibility.** Charts and tabs work with the keyboard (Tab, arrow keys, Enter), every chart's values are also available in a table, and animations switch off when the computer asks for reduced motion. The layout adapts to phone screens.

## 8. How the work was checked

- The notebook uses `assert` to stop if any count or total differs from the expected value: 9,994 rows, 21 columns, 0 ragged lines, 0 missing values, all distinct counts, and the totals $2,297,200.86, $286,397.02, 5,009 orders and 793 customers.
- After building the dashboard, the notebook reads the data back out of the HTML file and recomputes the totals.
- `tests/check_dashboard.py` opens the dashboard in a headless Chromium browser (Playwright) and compares it with pandas for nine filter combinations: Sales, Profit, Margin, Orders, YoY, line count, and the number of products, city places and customers. All match to the cent. It also checks the no-data message, the drill-down, accent-insensitive search, the phone layout, and that the page has no JavaScript errors and makes no network requests.

  To run it:

  ```bash
  pip install playwright
  playwright install chromium
  python tests/check_dashboard.py
  ```

## 9. Tools

Python 3, pandas, NumPy, Matplotlib, Seaborn, Jupyter; HTML, CSS and JavaScript (no frameworks or chart libraries); Playwright for the browser test.
