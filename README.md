# Average export and import prices, Armenia

Average price of any 6-digit HS product that Armenia exports or imports, by partner country and period,
and a comparison with the main exporters/importers of that product and the region.

**Average price = total value ÷ total quantity over the period.** Source: UN Comtrade.

Everything runs in **R**:

| Script | What it does |
|---|---|
| `R/fetch.R` | Downloads Armenia's monthly trade (all 6-digit products, all partners, exports and imports, from 2016) into `data/raw/<year>.csv.gz`. These raw files are not kept in the repository (UN Comtrade allows publishing transformed data, not the raw records): the workflows keep them in the GitHub Actions cache, and if the cache is ever empty the download starts again from 2016 (about 260 calls). Only new months, plus the last 6 months again because data gets revised. |
| `R/fetch_compare.R` | Downloads yearly trade of all reporting countries for the products Armenia trades (last 5 complete years, partners: World + Armenia's 20 main partners) into `data/compare/`. Stops at the free daily limit and continues the next day. |
| `R/build.R` | Prepares the page data in `site/data/` (one file per product) and the Excel/CSV downloads. The page computes prices with the user's filters. |
| `R/check.R` | Quality checks on the new build before it is published (see below). |
| `R/data_date.R` | Keeps the day a dataset last changed (`data/qc/data_date.json`, `data/productivity/data_date.json`). The pages, citations and sitemap show that day, not the day of the build. |

Packages: `httr2`, `jsonlite`, `data.table`, `openxlsx`, `R.utils`.

## Automation (GitHub Actions)
- `update.yml`: every Monday runs `fetch.R`, `build.R` and `check.R`, and publishes `site/` on GitHub Pages only if the checks pass.
- `compare.yml`: every night runs `fetch_compare.R` until the comparison data is complete, then `build.R` and `check.R`, and publishes only if the checks pass.
- `navigator_data.yml`: on 1 January, April, July and October runs `navigator/refresh.py` (downloads the Go-to-Market Navigator's variables again from the World Bank, IMF, ILO, OECD, Eurostat, UN, Tax Foundation and the Anthropic Economic Index, and checks each one) and `navigator/payload.py write` (puts the checked data into `web/navigator/index.html`). The data lives in `data/navigator/` (`values.csv`, `variables.csv`, `countries.csv`; `report.md` says what the last run did). A variable that fails a check keeps its old values. Numbeo, GEM, WEF, Penn World Table 10.01, UN DESA migrant stock and UNCTAD non-tariff measures have no download route and stay as they are. Opens an issue labelled `navigator-data` if anything fails.
- `screenshots.yml`: on the 2nd of every month runs `web/screenshots.py`, which photographs the tools on the live site for `web/assets/tools/*.webp` (the pictures on the Tools and Data pages) and saves only those that changed. Opens an issue labelled `screenshots` if a page fails.
- Both save to `main` and then start `update.yml`, which publishes the site.
- If a check fails, the live page stays as it was, Armenia's new monthly data is not saved (it is downloaded again next week), and a GitHub issue labelled `quality-check` is opened. GitHub emails the owner. The issue closes itself when a later run passes.

## Quality checks (`R/check.R`)
Fail (page not published): missing or broken page files; duplicated rows; negative values; fewer than 90% of the products of the last published build; data that starts later or ends earlier than before; a month that was on the page is gone; a published month whose total changed by more than 50%; more than 5 of the 60 largest products whose price moved more than ×3; fewer than 90% of products with an Armenian name; fewer comparison files than before (−10%).
Warning (published, but reported): months missing in the UN data; a recent month below 40% of the usual level; less than half of the value with a weight; month totals revised by 10–50%; a large product whose price moved more than ×2; the UN download did not work; latest month older than 5 months.
The reference is `data/qc/last_good.json`, the summary of the last published build. Every run writes `data/qc/report.md` and `data/qc/last_run.json`.
- The UN Comtrade key is the repository secret `COMTRADE_API_KEY`.

## Run it yourself
```r
Sys.setenv(COMTRADE_API_KEY = "your key")
source("R/fetch.R"); source("R/fetch_compare.R"); source("R/build.R")
```

## Rules
- Price per kg uses net weight. Price per unit uses the product's own unit (litres, pieces…) when Comtrade gives one.
- Users can remove extreme prices (monthly records more than 3, 5 or 10 times above or below the median) and small shipments.
- Country names in Armenian: Armstat where available, otherwise Unicode CLDR.
- Product names in Armenian: the official EAEU HS nomenclature (ԱՏԳ ԱԱ) published by the State Revenue Committee on exim.src.am, saved in `data/ref/hs6_hy.json` (source details in `data/ref/hs6_hy_source.json`). Codes from older HS versions that no longer exist use the name of their 4-digit heading.

## City prices

The city prices page was removed on 15 December 2026 and is not published. Numbeo data is used in the Go-to-Market Navigator, with credit to Numbeo; the owner holds Numbeo's permission (see `qa/house-rules.md`).

## Productivity page (`/productivity/`)

Armenia against 26 countries (neighbours, former USSR, new EU members, advanced economies), 1990-2025: GDP per person, per worker and per hour, hours, capital per hour, total factor productivity (TFP) and growth accounting. Money values are current US dollars at market exchange rates, the unit of Armenia's Ministry of Economy (2024: $10.33 per hour here, $10.3 in the ministry's report); the Excel file also has a PPP sheet. Armenia's GDP, population, employment and hours come from Armstat (GDP 2000-2025, Labour Force Survey 2008-2024); the other 26 countries use one source, the World Bank and the ILO. Method of the Long-Term Productivity database (Bergeaud, Cette and Lecat 2016): GDP from the World Bank (current US dollars, and 2021 PPP dollars for growth, capital and TFP), hours from the ILO (from 2005; earlier only where the Penn World Table has official hours), capital in two assets (structures 2.5%, equipment 10%), TFP = GDP / (capital^0.3 x hours^0.7). The weekly workflow rebuilds the page with `R/prod_build.R`, then `tests/productivity/recompute.py` recomputes every value independently. If either fails, the productivity page is left out of that run and a GitHub issue says why. The other pages are not affected.

| File | What it does |
|---|---|
| `R/prod_sources.R` | Keeps, for the 27 countries, the columns of the official source files that the build reads (Penn World Table 11.0, Maddison 2023, World Bank WDI, ILO). Run after downloading new source files. |
| `R/prod_armstat.R` | Turns the saved answers of the Armstat statbank API (`sources/armstat_statbank.json`: 6 tables, with their queries and download time) into `sources/armstat.csv`. |
| `R/prod_build.R` | Checks the inputs, builds the series, the cross-checks (Penn World Table, IMF method, ILO) and the published figures for Armenia (IMF, World Bank), runs the checks, then writes `data/productivity/productivity.xlsx`, `productivity.csv`, `report.md` and `site/productivity/`. Stops if a check fails. |
| `tests/productivity/recompute.py` | Recomputes every value (about 19,000) from the sources in plain Python, independently of R, and compares it with the csv and the page data. |
| `tests/productivity/check_100.py` | 100 quality checks in 6 groups (data, Excel and downloads, page content, numbers on screen, interactions, layout and accessibility), against the independent recomputation. Run: `python3 tests/productivity/check_100.py URL .` |
| `tests/productivity/check_page.py` | 24 checks: 5 on the data and 19 in a real browser, against the independent recomputation. |
| `productivity/index.html` | The page. |
| `R/xlsx_save.R` | Saves Excel files so that Excel opens them without a repair message (used by all three tools). |

The comparison with the Long-Term Productivity database (version 2.6) was done once, on 30 November 2026, with a script outside this repository. That database is for non-commercial use and is not republished here.

## Dram exchange rates (`/rates/`)

Buy and sell rates of the dram for the US dollar, euro, rouble, lari and pound at banks and exchange points, day by day since
1 June 2019, against the official rate of the Central Bank. rate.am does not keep past rates. From January 2027 the site is read
every day; for earlier days the only record is the copies that the Internet Archive saved, and it did not save every day. Days
without data stay empty and are never filled in.

| File | What it does |
|---|---|
| `R/rates_daily.R` | Every day (`rates_daily.yml`, with a second try later in the day): reads the two rate.am pages once and saves the rates in `data/rates/live/<year>.csv`, then the site is published again. A page that cannot be read opens a GitHub issue. |
| `R/rates_archive.R` | Every Sunday (`rates_archive.yml`): asks the Internet Archive which rate.am copies exist since June 2019, reads the new ones (one per day and page type; three page designs) and saves every rate in `data/rates/archive/rows/<year>.csv`. |
| `R/rates_cba.R` | In both workflows: the official rate of the Central Bank of Armenia for every day that has market rates, saved in `data/rates/cba.csv`. |
| `R/rates_build.R` | Builds four series (banks and exchange points together, banks cash, exchange points cash, banks non-cash): per day the median rate across organisations (at least 3; a rate more than 10% from the day's median is dropped) and its difference from the CBA rate. Runs the checks, writes `data/rates/report.md`, then `site/rates/` (page, `rates.json`, `days.csv`, `months.csv`, `rates.xlsx`). Stops and leaves the page out if a check fails. |
| `rates/index.html` | The page (Armenian and English). |

Checks: at least 300 days; the three US dollar series present; monthly sell never below buy; no month more than 15% away from the CBA
rate. Warnings: months without the CBA rate, latest copy older than 45 days, a monthly move above 25% (real in December 2014 and
March 2022), more than 5% of rates dropped. Both publishing workflows run `R/rates_build.R` before `web/build.py`.

## Institute website (home page and Tools menu)

The published site is the think tank's website, with the three tools under a **Tools** menu at the top:

| Address | What it is | Source |
|---|---|---|
| `/` | Home page | `web/pages/index.html` |
| `/tools/`, `/data/`, `/research/`, `/outlook/`, `/about/`, `/support/` | Other website pages | `web/pages/<name>/index.html` |
| `/data/armenia/`, `/data/armenia/data/` | Armenia's economy: published figures of Armstat, the Central Bank and the IMF on one page, and its downloads | Written by `python3 web/armenia/make.py` from `web/armenia/source/`; no automatic update. `armenia_live` in `web/config.json` switches it on and off |
| `/tools/trade/`, `/tools/navigator/` | Landing pages of the Export and Import Price Monitor and the Go-to-Market Navigator (the Tools menu and Tools page open these first) | `web/pages/tools/<name>/index.html` |
| `/tools/navigator/start/` | Go-to-Market Navigator, the tool itself | `web/navigator/index.html` |
| `/trade/` | Export and Import Price Monitor, the tool itself | `site/index.html` (unchanged source file) |
| `/productivity/` | Productivity | `productivity/index.html` |

Every link to a tool or its landing page opens a new tab (`web/build.py`, step 3c). A landing page has the full site menu; the tool behind it has only the logo. Armenia's Export Edge has no landing page, so it keeps the menu.

- **Name:** Productica, Institute for Competitiveness and Productivity (short name: Productica). The name, email and menu are in `web/config.json`; change them there only.
- **Charts and releases:** the home page charts, the tool thumbnails and the "Latest releases" list are computed by `web/build.py` from the checked data: `data/qc/last_good.json` (trade), and `data/productivity/productivity.csv`. If some data is missing, the blocks that need it are left out.
- **Build:** `python3 web/build.py` runs in both workflows as the last step before publishing, after every tool is built.
  It copies the trade tool to `/trade/` (old links like `/#220421/x/...` are sent there automatically), writes the
  website pages around the tools, and lists in the Tools menu only the tools that were built in that run.
  If anything is missing it stops, nothing is published, and the live site stays as it was.
- Both workflows publish the whole site, so both must build every page. When you add a page or a tool, add its step to
  **both** `update.yml` and `compare.yml`, before `web/build.py`, and add the tool to `tools` in `web/config.json`.
- Try it locally: build the tools as usual, then run `python3 web/build.py` from the repository root and open `site/`
  through a local server (`python3 -m http.server -d site`). Run it on a fresh build only: it refuses to run twice.
