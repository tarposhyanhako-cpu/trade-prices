"""Published figures used in the mockup of the Armenia economy page: outcomes 2012-2025 and other institutions' forecasts.

Read on 22 December 2026. Nothing here comes from FocusEconomics. IMF: DataMapper (World Economic Outlook and Fiscal
Monitor, October 2026). World Bank: World Development Indicators, update of 16 December 2026. The other forecasts were
read in press reports of the institutions' publications (link beside each), so check them against the originals.
"""
WEO, FM, WDI = "IMF, World Economic Outlook, October 2026", "IMF, Fiscal Monitor, October 2026", "World Bank, World Development Indicators"
_ = lambda s: dict(zip(range(2012, 2026), map(float, s.split())))
OUTCOMES = {
 "gdp_g": (WEO, _("7.2 3.3 3.6 3.2 0.2 7.5 5.2 7.6 -7.1 5.8 12.6 8.3 5.9 7.1")),
 "gdp_usd": (WEO, _("10.946 11.121 11.610 10.553 10.546 11.527 12.458 13.619 12.642 13.879 19.514 24.186 26.099 29.308")),
 "gdp_pc": (WEO, _("3622 3690 3864 3527 3540 3883 4205 4599 4267 4674 6539 7973 8456 9496")),
 "cpi": (WEO, _("2.5 5.7 3.0 3.7 -1.4 1.0 2.5 1.4 1.2 7.2 8.6 2.0 0.3 3.3")),
 "cpi_e": (WEO, _("3.1 5.6 4.6 -0.2 -1.1 2.6 1.8 0.7 3.8 7.6 8.3 -0.6 1.5 3.3")),
 "ca": (WEO, _("-9.7 -7.3 -7.8 -2.7 -1 -1.3 -7.2 -7.1 -4 -3.4 -0.4 -3.5 -6.2 -8.7")),
 "unemp": (WEO, _("17.3 16.2 17.6 18.5 18 17.8 19 18.3 18.2 15.5 13.5 12.4 13.4 12.8")),
 "bal": (WEO, _("-1.4 -1.6 -1.9 -4.8 -5.6 -4.7 -1.8 -1 -5.4 -4.6 -2.1 -2 -3.7 -3.7")),
 "debt": (WEO, _("35.9 37.6 40.8 45.5 53.3 55.1 52.4 51 64.5 60.9 47.1 48.5 48 46.9")),
 "rev": (FM, _("20.3 22.2 22.05 21.49 21.41 21.24 22.29 23.92 25.25 24.09 24.26 24.86 25.16 25.45")),
 "spend": (FM, _("21.75 23.77 23.97 26.32 26.99 25.94 24.05 24.9 30.65 28.69 26.41 26.87 28.85 29.18")),
 "gdp_amd": (WDI, _("4266 4556 4829 5044 5067 5564 6017 6543 6182 6992 8501 9493 10250 11343")),
 "cons": (WDI, _("9.08 1.70 1.60 -7.50 -2.10 14.00 4.80 11.40 -14.00 2.40 7.30 5.80 10.00 9.40")),
 "gov": (WDI, _("-0.84 7.60 -1.20 4.70 -2.40 -2.10 -3.00 12.90 9.20 -6.20 -2.20 10.20 -8.20 3.70")),
 "inv": (WDI, _("-1.72 -7.00 -2.20 2.50 -11.40 9.70 4.80 4.40 -1.50 23.60 14.00 9.00 11.90 14.90")),
 "exp_g": (WDI, _("9.14 8.60 6.40 4.90 21.30 19.30 5.00 18.60 -33.90 18.20 65.50 31.70 27.70 -28.30")),
 "imp_g": (WDI, _("-2.73 0.00 -2.70 -15.30 6.30 24.60 13.30 13.30 -31.90 11.50 41.80 30.70 30.40 -21.50")),
 "agri": (WDI, _("9.50 7.60 6.10 13.20 -5.00 -5.10 -6.90 -5.80 -3.70 -0.80 -2.80 -0.40 1.50 5.20")),
 "lend": (WDI, _("17.23 15.99 16.41 17.59 17.36 14.41 12.79 12.14 11.62 11.76 11.72 12.39 13.15 13.78")),
 "m2": (WDI, _("19.47 14.78 8.34 10.84 17.48 18.47 7.45 11.18 8.96 13.10 16.10 17.40 13.66 17.76")),
 "usd": (WDI, _("401.76 409.63 415.92 477.92 480.49 482.72 482.99 480.45 489.01 503.77 435.67 392.48 392.73 387.01")),
 "x": (WDI, _("1.516 1.636 1.698 1.624 1.892 2.388 2.725 3.306 2.664 3.215 5.912 8.867 13.217 8.440")),
 "m": (WDI, _("3.628 3.832 3.754 2.810 2.869 3.793 4.488 5.028 4.046 4.720 8.250 11.819 16.218 12.286")),
 "remit": (WDI, _("1.915 2.192 2.079 1.491 1.382 1.539 1.488 1.528 1.327 1.557 2.121 1.547 1.400 1.574")),
 "fdi": (WDI, _("4.68 3.11 3.50 1.74 3.17 2.19 2.14 0.74 0.46 2.64 5.00 2.40 0.42 2.42")),
 "res": (WDI, _("1.799 2.252 1.489 1.775 2.204 2.314 2.259 2.850 2.616 3.230 4.112 3.607 3.685 5.088")),
}
_debt = _("7.641 8.681 8.556 8.831 9.856 10.228 10.726 11.884 13.062 14.040 15.931 15.873 16.412 18.733")   # USD billion, World Bank
OUTCOMES["extd"] = ("World Bank (debt) and IMF (GDP), own calculation", {y: _debt[y] / OUTCOMES["gdp_usd"][1][y] * 100 for y in _debt})
OUTCOMES["tb"] = (WDI, {y: OUTCOMES["x"][1][y] - OUTCOMES["m"][1][y] for y in _debt})

_IMF = "https://www.imf.org/external/datamapper/profile/ARM"
_FITCH, _CBA = "https://armbanks.am/en/2026/12/05/284400/", "https://finport.am/full_news.php?id=58529&lang=3"
_SP = "https://zartonkmedia.com/2026/08/24/sp-cuts-armenias-2026-growth-forecast-to-4-9-as-russian-bans-hit-armenian-exports-worth-2-of-gdp/"
_ADB, _EBRD = "https://www.adb.org/where-we-work/armenia/economy", "https://euneighbourseast.eu/news/latest-news/armenia-ebrd-forecasts-economic-growth-to-reach-5-5-per-cent-in-2026-and-2027/"
_EDB = "https://arka.am/en/news/economy/edb-raised-its-2026-economic-growth-forecast-for-armenia-to-6-and-sees-no-reason-to-revise-it/"
# forecaster, indicator, year, value, low, high, published, link
FORECASTS = []
for k, vals in {"gdp_g": "5.5 5.5 5.3 5 5", "gdp_usd": "32.974 34.057 36.087 38.561 41.238", "gdp_pc": "10662 11045 11739 12584 13502", "cpi": "4.6 3.6 3.2 3 3",
                "cpi_e": "4.8 3.5 3 3 3", "ca": "-8.2 -7.7 -6.6 -6 -5.3", "unemp": "12.8 12.7 12.5 12.4 12.3", "bal": "-4 -3.3 -2.8 -1.8 -1.8",
                "debt": "48.1 48.4 48.6 47.5 46.1", "rev": "25.9 26.22 26.26 26.35 26.26", "spend": "29.88 29.5 29.07 28.18 28.06"}.items():
    FORECASTS += [("IMF", k, 2026 + i, float(v), None, None, "October 2026", _IMF) for i, v in enumerate(vals.split())]
FORECASTS += [
 ("Central Bank of Armenia", "gdp_g", 2026, 5.6, None, None, "December 2026", _CBA), ("Central Bank of Armenia", "gdp_g", 2027, None, 4.1, 5.0, "December 2026", _CBA),
 ("Central Bank of Armenia", "bal", 2026, -4.1, None, None, "December 2026", _CBA), ("Central Bank of Armenia", "bal", 2027, -3.5, None, None, "December 2026", _CBA),
 ("Central Bank of Armenia", "ca", 2026, None, -6.7, -6.6, "December 2026", _CBA), ("Central Bank of Armenia", "ca", 2027, None, -7.3, -7.0, "December 2026", _CBA),
 ("Fitch Ratings", "gdp_g", 2026, 5.4, None, None, "December 2026", _FITCH), ("Fitch Ratings", "gdp_g", 2027, 5.5, None, None, "December 2026", _FITCH),
 ("Fitch Ratings", "cpi", 2026, 4.4, None, None, "December 2026", _FITCH), ("Fitch Ratings", "bal", 2026, -3.5, None, None, "December 2026", _FITCH),
 ("Fitch Ratings", "ca", 2027, -7.7, None, None, "December 2026", _FITCH),
 ("S&P Global Ratings", "gdp_g", 2026, 4.9, None, None, "August 2026", _SP), ("S&P Global Ratings", "bal", 2026, -4.2, None, None, "August 2026", _SP),
 ("S&P Global Ratings", "ca", 2026, -8.0, None, None, "August 2026", _SP),
 ("Asian Development Bank", "gdp_g", 2026, 5.5, None, None, "December 2026", _ADB), ("Asian Development Bank", "gdp_g", 2027, 5.5, None, None, "December 2026", _ADB),
 ("Asian Development Bank", "cpi", 2026, 4.6, None, None, "December 2026", _ADB), ("Asian Development Bank", "cpi", 2027, 3.8, None, None, "December 2026", _ADB),
 ("EBRD", "gdp_g", 2026, 5.5, None, None, "June 2026", _EBRD), ("EBRD", "gdp_g", 2027, 5.5, None, None, "June 2026", _EBRD),
 ("Eurasian Development Bank", "gdp_g", 2026, 6.0, None, None, "June 2026", _EDB), ("Eurasian Development Bank", "gdp_g", 2027, 5.7, None, None, "June 2026", _EDB),
]
# where the figure was read, shown beside the link
READ = {_IMF: "IMF", _FITCH: "ArmBanks", _CBA: "Finport", _SP: "Zartonk Media", _ADB: "ADB", _EBRD: "EU Neighbours East", _EDB: "ARKA"}
FORECASTS = [f + (READ[f[7]],) for f in FORECASTS]
# agency, rating, outlook, last decision, link, read at
RATINGS = [("Fitch Ratings", "BB-", "Positive", "December 2026", _FITCH, "ArmBanks"), ("Moody's Ratings", "Ba3", "Positive", "July 2026", "https://armbanks.am/en/2026/07/29/277211/", "ArmBanks"),
           ("S&P Global Ratings", "BB-", "Positive", "August 2026", "https://armbanks.am/en/2026/08/24/278426/", "ArmBanks")]
