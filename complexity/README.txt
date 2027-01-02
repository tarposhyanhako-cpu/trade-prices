Armenia's Economic Complexity Report 2026: data and method
Productica, Institute for Competitiveness and Productivity, productica.org. Data version of 17 August 2026, trade data up to 2024.

FILES
ranks.csv          Score and rank in the Economic Complexity Index, 146 countries, 1996 to 2024 (1992 product classification)
rank_periods.csv   Median rank of each country in five periods, its rank in 2024 and the change
armenia_goods.csv  Armenia by year: number of goods with strong exports, complex goods of its own and also imported, exports in million US dollars
rank_tests.csv     Armenia's rank after goods that are also imported are removed, 2021 to 2024
facts.json         Numbers quoted in the report, with the ranks of 1992 to 1995, the largest exports
                   of 2024 (Figure 2), the complex goods of 2024 and 1997 by name (Tables 1 and 2), exports of foil and rubber
                   by year (Figure 3), the eleven goods within reach (Table 3) and the early estimate for 2025
fetch.py           Downloads the raw data from the Growth Lab's public interface
build.py           Makes all the files above from the raw data (the customs figures come from UN Comtrade files kept by Productica)

DEFINITIONS
Rank             Countries ordered by the Growth Lab's published score (field eciFixed) among the countries in its ranking
Complex good     Product Complexity Index above 0, the average of all goods in that year
Strong export   Revealed comparative advantage of 1 or more in the Growth Lab's data. For 2024 a plain comparison of shares gives 24 complex goods, not 42
Also imported    Imports of the good are worth at least half of the exports of it, in the Growth Lab's data or (Table 1) in Armenia's customs records

Early estimate   The method applied to exports that countries already reported to UN Comtrade for 2025, with product
                 scores of 2024, among the 105 countries of the ranking that reported both 2024 and 2025

Goods within reach  Complex goods that Armenia does not yet export strongly and that pass three tests. Near: in the nearest
                 quarter by the Growth Lab's distance and by Productica's own count without also-imported goods. Demand:
                 imports of 147 countries grew from 2022 to 2024. Rivals: at most 20 ranked countries export the good strongly.

LIMITS
Ranks before 1996 come from an older classification (SITC) and rest on recorded exports of $12 to $86 million.
Past ranks change whenever the Growth Lab revises its method, as it did in 2026.
The re-ranking follows the published score closely (correlation 0.99) without copying it.
Tests with customs records add Armenia's own import records for Armenia only, not for other countries.

SOURCES AND TERMS
Growth Lab at Harvard University, The Atlas of Economic Complexity, atlas.hks.harvard.edu, built on UN Comtrade. Accessed 31 December 2026.
UN Comtrade, Armenia's reported trade, 2021 to 2025.
Please cite the Atlas and UN Comtrade as well as Productica. The scores remain under the Growth Lab's own terms.
