"""Download the complexity data from the public API of Harvard's Atlas of Economic Complexity.

  python3 complexity/fetch.py RAW_DIR        (about 3 minutes; stays under the API's 120 requests a minute)

API guide: https://github.com/harvard-growth-lab/api-docs/blob/main/atlas.md
The raw answers (about 140 MB) are not kept in this repository, only what complexity/build.py makes from them.
"""
import json, os, sys, time, urllib.request
RAW = sys.argv[1]
os.makedirs(f"{RAW}/cpy", exist_ok=True)

def ask(query):
    r = urllib.request.Request("https://atlas.hks.harvard.edu/api/graphql", json.dumps({"query": query}).encode(),
                               {"content-type": "application/json"})
    d = json.load(urllib.request.urlopen(r, timeout=90))
    if d.get("errors"):
        raise SystemExit(d["errors"])
    return d["data"]

def save(name, query):
    json.dump(ask(query), open(f"{RAW}/{name}.json", "w"))

save("metadata", "{metadata{ingestionDate mirrorDataVersion ingestionDataVersion year endYear}}")
save("countries", "{locationCountry{countryId iso3Code nameShortEn}}")
save("flags_all", "{dataFlags{countryId inRankings inCp}}")
save("country_year_hs92", "{countryYear(productClass:HS92){countryId year eci eciFixed coi growthProj}}")
save("country_year_hs12", "{countryYear(productClass:HS12){countryId year eci eciFixed coi growthProj}}")
save("products_hs92_4", "{productHs92(productLevel:4){productId code nameShortEn topParent{nameShortEn}}}")
save("product_year_hs92_4", "{productYear(productClass:HS92,productLevel:4){productId year exportValue pci}}")
save("armenia_products_hs92_4", "{countryProductYear(productClass:HS92,productLevel:4,countryId:51){productId year exportValue importValue exportRca}}")
save("armenia_distance_hs92_4", "{countryProductYear(productClass:HS92,productLevel:4,countryId:51,yearMin:2024,yearMax:2024){productId distance}}")
# The four countries of the chapter on how others climbed, all years
os.makedirs(f"{RAW}/bench", exist_ok=True)
for n, i in (("LTU", 440), ("CRI", 188), ("TUN", 788), ("VNM", 704)):
    save(f"bench/{n}", "{countryProductYear(productClass:HS92,productLevel:4,countryId:%d){productId year exportValue importValue exportRca}}" % i)
for f in json.load(open(f"{RAW}/flags_all.json"))["dataFlags"]:
    if f["inRankings"]:
        i = int(f["countryId"].split("-")[1])
        save(f"cpy/{i}", "{countryProductYear(productClass:HS92,productLevel:4,countryId:%d,yearMin:2019,yearMax:2024)"
                         "{productId year exportValue importValue exportRca}}" % i)
        time.sleep(0.6)
