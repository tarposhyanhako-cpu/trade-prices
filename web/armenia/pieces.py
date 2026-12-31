"""Armenia's economy: the published series that both the page (make.py) and the files (book.py) use, and the names of countries and goods."""
import csv, os

import data as d
from data import AC, AL, AM, AQ, CM, S

# growth, by quarter and by year (Armstat from 2013, the IMF before)
g, gy = AQ["gdp_g"].pct(), d.GROWTH
gl = g.last
eai, ind_ = AM["eai"].pct(), AM["indp"].pct()
un, wg = AL["unemp"], AL["wage"]
wy = wg.yoy()
cpi, food, core = d.CPI, d.FOOD, CM["core"].pct()
usd, eur = CM["usd"], CM["eur"]


def productivity():
    """Output per hour of work, from the site's own Productivity Monitor."""
    v = {}
    for r in csv.DictReader(open(os.path.join(os.path.dirname(os.path.dirname(d.HERE)), "data", "productivity", "productivity.csv"), encoding="utf-8")):
        if r["iso3"] == "ARM" and r["variable"] == "gdp_per_hour_ppp" and r["value"]:
            v[r["year"]] = float(r["value"])
    return S(dict(sorted(v.items())), "https://productica.org/productivity/?lang=en", "GDP per hour worked", "Productica, Productivity Monitor")


# trade by country and by group of goods
COUNTRY = {"russia": "Russia", "uae": "United Arab Emirates", "china": "China", "hongkong": "Hong Kong", "switzerland": "Switzerland", "netherlands": "Netherlands", "belarus": "Belarus", "belgium": "Belgium", "georgia": "Georgia",
           "germany": "Germany", "iran": "Iran", "india": "India", "vietnam": "Vietnam", "italy": "Italy", "turkey": "Turkey", "usa": "United States", "france": "France", "egypt": "Egypt"}
GOODS = {"gold": "Gold and precious stones", "ores": "Ores", "electric": "Phones, electrical goods", "tobacco": "Tobacco", "drinks": "Drinks", "clothes": "Clothes", "machines": "Machines", "optical": "Medical and optical devices",
         "iron": "Iron and steel", "fruit": "Fruit and nuts", "aluminium": "Aluminium", "vegetables": "Vegetables", "fuel": "Fuels", "cars": "Cars and other vehicles", "plastic": "Plastics", "medicines": "Medicines", "ironware": "Goods of iron and steel", "furniture": "Furniture"}

# Armenia beside the four countries it borders on: id, name, unit, decimals
NEAR_BY = [("gdp_g", "GDP growth", "% change on the year before", 1), ("gdp_pc", "GDP per person", "US dollars", 0), ("cpi", "Inflation", "%, average of the year", 1),
           ("unemp", "Unemployment rate", "% of the labour force", 1), ("debt", "Public debt", "% of GDP, end of year", 1), ("ca", "Current account", "% of GDP", 1)]
