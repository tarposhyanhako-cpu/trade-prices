"""Make invented test data for the city prices scripts (not real prices).

Writes tests/city/fixtures/ (ignored by git): cities.json, prices/<id>.json, fx.csv,
in the same format as the Numbeo API answers. Cities and positions come from the
GeoNames list (geonamescache); prices are invented from a rough price level per country.
Run:  python3 tests/city/make_fixtures.py  then  CITY_FIXTURES=tests/city/fixtures Rscript R/city_fetch.R
"""
import json, os, random, geonamescache
random.seed(7)
gc = geonamescache.GeonamesCache()
countries = gc.get_countries()
names = {  # item names as Numbeo writes them, with a base price in euros
 "Meal, Inexpensive Restaurant, Restaurants": 15, "Meal for 2 People, Mid-range Restaurant, Three-course, Restaurants": 60,
 "McMeal at McDonalds (or Equivalent Combo Meal), Restaurants": 10, "Cappuccino (regular), Restaurants": 3,
 "Domestic Beer (0.5 liter draught), Restaurants": 5, "Imported Beer (0.33 liter bottle), Restaurants": 5.5,
 "Coke/Pepsi (0.33 liter bottle), Restaurants": 2.8, "Water (0.33 liter bottle), Restaurants": 1.9,
 "Loaf of Fresh White Bread (500g), Markets": 1.8, "Milk (regular), (1 liter), Markets": 1.2, "Eggs (regular) (12), Markets": 3.5,
 "Local Cheese (1kg), Markets": 14, "Chicken Fillets (1kg), Markets": 10, "Beef Round (1kg) (or Equivalent Back Leg Red Meat), Markets": 16,
 "Rice (white), (1kg), Markets": 2.2, "Apples (1kg), Markets": 2.5, "Banana (1kg), Markets": 1.8, "Oranges (1kg), Markets": 2.4,
 "Tomato (1kg), Markets": 3, "Potato (1kg), Markets": 1.3, "Onion (1kg), Markets": 1.4, "Lettuce (1 head), Markets": 1.3,
 "Water (1.5 liter bottle), Markets": 0.9, "Bottle of Wine (Mid-Range), Markets": 8, "Domestic Beer (0.5 liter bottle), Markets": 1.6,
 "Imported Beer (0.33 liter bottle), Markets": 2.2, "Cigarettes 20 Pack (Marlboro), Markets": 7,
 "One-way Ticket (Local Transport), Transportation": 2, "Monthly Pass (Regular Price), Transportation": 55,
 "Taxi Start (Normal Tariff), Transportation": 4, "Taxi 1km (Normal Tariff), Transportation": 1.8,
 "Taxi 1hour Waiting (Normal Tariff), Transportation": 30, "Gasoline (1 liter), Transportation": 1.8,
 "Volkswagen Golf 1.4 90 KW Trendline (Or Equivalent New Car), Transportation": 30000,
 "Toyota Corolla Sedan 1.6l 97kW Comfort (Or Equivalent New Car), Transportation": 28000,
 "Basic (Electricity, Heating, Cooling, Water, Garbage) for 85m2 Apartment, Utilities (Monthly)": 220,
 "Mobile Phone Monthly Plan with Calls and 10GB+ Data, Utilities (Monthly)": 20,
 "Internet (60 Mbps or More, Unlimited Data, Cable/ADSL), Utilities (Monthly)": 35,
 "Fitness Club, Monthly Fee for 1 Adult, Sports And Leisure": 45, "Tennis Court Rent (1 Hour on Weekend), Sports And Leisure": 20,
 "Cinema, International Release, 1 Seat, Sports And Leisure": 12,
 "Preschool (or Kindergarten), Full Day, Private, Monthly for 1 Child, Childcare": 600,
 "International Primary School, Yearly for 1 Child, Childcare": 12000,
 "1 Pair of Jeans (Levis 501 Or Similar), Clothing And Shoes": 90, "1 Summer Dress in a Chain Store (Zara, H&M, ...), Clothing And Shoes": 35,
 "1 Pair of Nike Running Shoes (Mid-Range), Clothing And Shoes": 95, "1 Pair of Men Leather Business Shoes, Clothing And Shoes": 110,
 "Apartment (1 bedroom) in City Centre, Rent Per Month": 1200, "Apartment (1 bedroom) Outside of Centre, Rent Per Month": 900,
 "Apartment (3 bedrooms) in City Centre, Rent Per Month": 2200, "Apartment (3 bedrooms) Outside of Centre, Rent Per Month": 1600,
 "Price per Square Meter to Buy Apartment in City Centre, Buy Apartment Price": 6000,
 "Price per Square Meter to Buy Apartment Outside of Centre, Buy Apartment Price": 4000,
 "Average Monthly Net Salary (After Tax), Salaries And Financing": 2400,
 "Mortgage Interest Rate in Percentages (%), Yearly, for 20 Years Fixed-Rate, Salaries And Financing": 4,
}
rich = {"CH":1.6,"NO":1.4,"DK":1.3,"IS":1.4,"LU":1.3,"US":1.3,"GB":1.2,"IE":1.25,"NL":1.15,"SE":1.1,"FI":1.1,"AT":1.05,"DE":1.0,"FR":1.05,"BE":1.05,
 "IT":0.95,"ES":0.9,"PT":0.85,"GR":0.8,"CY":0.85,"MT":0.85,"SI":0.85,"EE":0.85,"LV":0.75,"LT":0.75,"CZ":0.8,"SK":0.75,"PL":0.7,"HU":0.7,"HR":0.75,
 "RO":0.65,"BG":0.6,"RS":0.6,"TR":0.55,"GE":0.5,"AM":0.55,"AZ":0.5,"RU":0.6,"UA":0.45,"BY":0.5,"KZ":0.5,"CA":1.2,"AU":1.25,"JP":1.0,"KR":1.0,"SG":1.3,"AE":1.1,"IL":1.3}
cont = {"EU":0.85,"AS":0.5,"NA":1.0,"SA":0.5,"AF":0.4,"OC":1.1,"AN":1}
big = sorted([c for c in gc.get_cities().values() if c["population"] > 400000], key=lambda c: -c["population"])[:350]
want = {"Yerevan","Rome","Vienna","Paris","Berlin","Madrid","Lisbon","Athens","Prague","Warsaw","Budapest","Tbilisi","Amsterdam","Zurich","London","Milan","Munich","Gyumri"}
extra = [c for c in gc.get_cities().values() if c["name"] in want and c not in big]
seen=set(); cl=[]
for c in big+extra:
    k=(c["name"],c["countrycode"])
    if k in seen: continue
    seen.add(k); cl.append(c)
d = "tests/city/fixtures"; os.makedirs(d + "/prices", exist_ok=True)
out=[]
for i, c in enumerate(cl, 1):
    cn = countries.get(c["countrycode"], {}).get("name", c["countrycode"])
    out.append(dict(city_id=i, city=c["name"], country=cn, latitude=c["latitude"], longitude=c["longitude"]))
    lvl = rich.get(c["countrycode"], cont.get(countries.get(c["countrycode"], {}).get("continentcode", "AS"), 0.6)) * random.uniform(.9, 1.1)
    prices = [dict(item_id=j, item_name=n, average_price=round(v * (lvl if "Interest" not in n else 1) * random.uniform(.85, 1.15), 2),
                   data_points=random.randint(2, 120)) for j, (n, v) in enumerate(names.items(), 1)]
    json.dump(dict(name=f"{c['name']}, {cn}", currency="EUR", prices=prices, _note="TEST DATA - invented"), open(f"{d}/prices/{i}.json", "w"))
json.dump(dict(cities=out), open(f"{d}/cities.json", "w"))
open(f"{d}/fx.csv", "w").write("iso,amount,rate\nEUR,1,440\nUSD,1,385\n")
print(len(out), "cities")
