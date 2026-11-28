# Average export and import prices, Armenia

Average price of any 6-digit HS product that Armenia exports or imports, by partner country and period,
and a comparison with the main exporters/importers of that product and the region.

**Average price = total value ÷ total quantity over the period.** Source: UN Comtrade.

Everything runs in **R**:

| Script | What it does |
|---|---|
| `R/fetch.R` | Downloads Armenia's monthly trade (all 6-digit products, all partners, exports and imports, from 2016) into `data/raw/<year>.csv.gz`. Only new months, plus the last 6 months again because data gets revised. |
| `R/fetch_compare.R` | Downloads yearly trade of all reporting countries for the products Armenia trades (last 5 complete years, partners: World + Armenia's 20 main partners) into `data/compare/`. Stops at the free daily limit and continues the next day. |
| `R/build.R` | Prepares the page data in `site/data/` (one file per product) and the Excel/CSV downloads. The page computes prices with the user's filters. |
| `R/check.R` | Quality checks on the new build before it is published (see below). |

Packages: `httr2`, `jsonlite`, `data.table`, `openxlsx`, `R.utils`.

## Automation (GitHub Actions)
- `update.yml`: every Monday runs `fetch.R`, `build.R` and `check.R`, and publishes `site/` on GitHub Pages only if the checks pass.
- `compare.yml`: every night runs `fetch_compare.R` until the comparison data is complete, then `build.R` and `check.R`, and publishes only if the checks pass.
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
