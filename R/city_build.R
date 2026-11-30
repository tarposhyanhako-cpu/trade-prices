# City prices: turn the latest Numbeo download into page data in drams, check it,
# and publish it only if the checks pass.
#
# Reads  data/city/raw/<YYYY-MM>.csv.gz, data/city/fx/<YYYY-MM>.csv, data/city/cities.csv,
#        data/city/config.json, data/ref/partners.json (Armenian country names)
# Writes data/city/candidate/   meta.json, cities.json, p/<item>.json
#        data/city/report.md     the check report
#        data/city/published/    = candidate, only when no check failed
#
# Price in drams = Numbeo average price in euros x CBA rate (drams per euro).
# A price with fewer than min_points Numbeo entries is kept and marked "~" on the page.

invisible(Sys.setlocale("LC_ALL", "C.UTF-8"))
suppressPackageStartupMessages({
  library(data.table)
  library(jsonlite)
})
DIR <- file.path("data", "city")
files <- sort(list.files(file.path(DIR, "raw"), pattern = "^\\d{4}-\\d{2}\\.csv\\.gz$", full.names = TRUE))
if (!length(files)) { message("No city price data yet."); quit(status = 0) }
cfg <- fromJSON(file.path(DIR, "config.json"), simplifyDataFrame = TRUE)
items <- as.data.table(cfg$items)
cities <- fread(file.path(DIR, "cities.csv"), encoding = "UTF-8")
parts <- as.data.table(fromJSON(file.path("data", "ref", "partners.json")))
country_hy <- setNames(parts$hy, parts$en)
country_hy[c("Russia", "Czech Republic", "Turkey", "South Korea", "Moldova", "Iran", "Syria", "Vietnam", "Bosnia And Herzegovina", "United States")] <-
  c("Ռուսաստան", "Չեխիա", "Թուրքիա", "Հարավային Կորեա", "Մոլդովա", "Իրան", "Սիրիա", "Վիետնամ", "Բոսնիա և Հերցեգովինա", "ԱՄՆ")
extra_cn <- c("Democratic Republic of the Congo" = "Կոնգոյի Դեմոկրատական Հանրապետություն", "Congo" = "Կոնգո",
  "The Netherlands" = "Նիդեռլանդներ", "Netherlands" = "Նիդեռլանդներ", "United Kingdom" = "Միացյալ Թագավորություն",
  "United Arab Emirates" = "ԱՄԷ", "North Macedonia" = "Հյուսիսային Մակեդոնիա", "Kosovo (Disputed Territory)" = "Կոսովո",
  "Kosovo" = "Կոսովո", "Hong Kong (China)" = "Հոնկոնգ", "Hong Kong" = "Հոնկոնգ", "Macao (China)" = "Մակաո", "Taiwan" = "Թայվան",
  "Ivory Coast" = "Կոտ դ'Իվուար", "Cote d'Ivoire" = "Կոտ դ'Իվուար", "Palestine" = "Պաղեստին", "Myanmar" = "Մյանմա",
  "Laos" = "Լաոս", "Cape Verde" = "Կաբո Վերդե", "Eswatini" = "Էսվատինի", "Timor-Leste" = "Արևելյան Թիմոր")
country_hy[names(extra_cn)] <- extra_cn

prices_of <- function(f) {
  m <- sub("\\.csv\\.gz$", "", basename(f))
  fxf <- file.path(DIR, "fx", paste0(m, ".csv"))
  if (!file.exists(fxf)) return(NULL)
  fx <- fread(fxf); eur <- fx[iso == "EUR", rate / amount]
  raw <- fread(f, encoding = "UTF-8")
  raw <- raw[!grepl(cfg$exclude, item_name, ignore.case = TRUE)]
  raw[, item := NA_character_]
  raw[as.character(item_id) %in% items$id, item := as.character(item_id)]   # hand-entry table: item ids
  for (i in seq_len(nrow(items))) raw[is.na(item) & grepl(items$match[i], item_name, ignore.case = TRUE, perl = TRUE), item := items$id[i]]
  raw <- raw[!is.na(item) & price > 0 & currency == "EUR"]
  raw <- raw[, .SD[1], by = .(city_id, item)]
  man <- "source" %in% names(raw) && all(raw$source == "manual")
  raw[, .(month = m, city_id, item, amd = price * eur, points = as.numeric(points), label = item_name)][, `:=`(eur = eur, manual = man)][]
}
cur <- prices_of(tail(files, 1))
if (is.null(cur)) stop("No exchange rates for the latest month")
prev <- if (length(files) > 1) prices_of(files[length(files) - 1]) else NULL
month <- cur$month[1]
home <- cities[city == cfg$home & country == "Armenia", city_id][1]

# ---------- checks ----------
checks <- list(); add <- function(id, level, text) checks[[length(checks) + 1]] <<- list(id = id, level = level, text = text)
n_city <- uniqueN(cur$city_id)
manual <- isTRUE(cur$manual[1])
add("cities", if (n_city < (if (manual) 10 else 50)) "fail" else "pass", sprintf("%d cities have prices (of %d cities).", n_city, nrow(cities)))
if (!is.null(prev)) {
  np <- uniqueN(prev$city_id)
  add("cities_vs_last", if (n_city < 0.8 * np) "fail" else "pass", sprintf("Cities with prices: %d now, %d in %s.", n_city, np, prev$month[1]))
}
nh <- cur[city_id == home, .N]
add("home", if (is.na(home) || nh < 0.6 * nrow(items)) "fail" else if (nh < nrow(items)) "warn" else "pass",
    sprintf("%s has %d of %d items.", cfg$home, nh, nrow(items)))
miss_items <- setdiff(items$id, unique(cur$item))
add("items", if (length(miss_items) > 10) "fail" else if (length(miss_items)) "warn" else "pass",
    if (length(miss_items)) sprintf("Items not found in Numbeo: %s.", paste(miss_items, collapse = ", ")) else sprintf("All %d items found.", nrow(items)))
add("fx", if (!length(cur$eur) || !is.finite(cur$eur[1]) || cur$eur[1] < 100 || cur$eur[1] > 1000) "fail" else "pass",
    sprintf("1 euro = %.2f drams (Central Bank of Armenia).", cur$eur[1]))
if (!is.null(prev)) {
  j <- merge(cur[is.na(points) | points >= cfg$min_points, .(city_id, item, amd)], prev[is.na(points) | points >= cfg$min_points, .(city_id, item, old = amd)], by = c("city_id", "item"))
  share <- j[, mean(amd / old > 2 | amd / old < 0.5)]
  add("jumps", if (share > 0.1) "fail" else if (share > 0.02) "warn" else "pass",
      sprintf("%.1f%% of well-reported prices moved more than x2 since %s.", 100 * share, prev$month[1]))
}
# Typing mistakes in the hand-entry table. A wrong decimal point makes one cell 10 times too high or too low
# compared with the rest of that city, so each price is compared with the middle price of its item, corrected for
# the city's own price level (some cities, such as Tehran, are cheap in euros for every item). Flagged: 8 times off.
# A whole column typed in another currency moves the city's level itself: flagged when it is 4 times above or 6 times below.
if (manual) {
  cur[, mid := median(amd), by = item]
  cur[, level := median(amd / mid), by = city_id]
  big <- uniqueN(cur$city_id) >= 5
  odd <- merge(cur[amd / mid / level > 8 | amd / mid / level < 1 / 8], cities[, .(city_id, city)], by = "city_id")
  odd <- odd[big & item %in% cur[, .N, by = item][N >= 5, item]]
  lv <- merge(unique(cur[level > 4 | level < 1 / 6, .(city_id, level)]), cities[, .(city_id, city)], by = "city_id")[big]
  msg <- c(if (nrow(odd)) sprintf("%s, row %s (%s drams; middle price of all cities %s drams; %s is %.2f times that level overall)", odd$city, odd$label,
             format(round(odd$amd), big.mark = ",", trim = TRUE), format(round(odd$mid), big.mark = ",", trim = TRUE), odd$city, odd$level),
           if (nrow(lv)) sprintf("%s, whole column (prices are %.2f times the middle of all cities: check the currency is euros)", lv$city, lv$level))
  add("typing", if (length(msg)) "fail" else "pass",
      if (length(msg)) paste0("Please check these cells in the table: ", paste(msg, collapse = "; "), ".")
      else "No price is 8 times away from the middle price of its item after allowing for the city's price level, and no city looks like a different currency.")
  cur[, level := NULL]
  cur[, mid := NULL]
}
lv <- vapply(checks, function(x) x$level, ""); ok <- !any(lv == "fail")

# ---------- page data ----------
cand <- file.path(DIR, "candidate"); unlink(cand, recursive = TRUE); dir.create(file.path(cand, "p"), recursive = TRUE)
js <- function(x, f) writeLines(toJSON(x, auto_unbox = TRUE, digits = NA, null = "null", na = "null"), f, useBytes = TRUE)
cnt <- cur[, .N, by = city_id]
cc <- merge(cities, cnt, by = "city_id")
source(file.path("R", "city_translit.R"))
chy <- unlist(cfg$city_hy)
# Armenian name: the official one from config, else the name written in Armenian letters (Numbeo names can end in ", NY")
cc[, base := trimws(sub(",.*$", "", city))]
cc[, hy := ifelse(city %in% names(chy), chy[city], ifelse(base %in% names(chy), chy[base], translit_hy(base)))]
cc[, cn_hy := ifelse(country %in% names(country_hy), country_hy[country], translit_hy(country))]
setorder(cc, -N, city)
js(lapply(seq_len(nrow(cc)), function(i) list(cc$city_id[i], cc$city[i], cc$hy[i], cc$country[i], cc$cn_hy[i], round(cc$lat[i], 3), round(cc$lon[i], 3))),
   file.path(cand, "cities.json"))
for (g in split(cur, by = "item")) {
  x <- setNames(lapply(seq_len(nrow(g)), function(i) c(round(g$amd[i], if (g$amd[i] < 100) 1 else 0), g$points[i])), g$city_id)
  js(x, file.path(cand, "p", paste0(g$item[1], ".json")))
}
find_city <- function(n) {
  p <- trimws(strsplit(n, ",")[[1]])
  cities[(city == p[1] | trimws(sub(",.*$", "", city)) == p[1]) & (length(p) < 2 | country == p[length(p)]), city_id][1]
}
dflt <- vapply(cfg$defaults, find_city, 0); dflt <- dflt[dflt %in% cc$city_id]            # only cities that have prices this month
popular <- vapply(cfg$popular, find_city, 0); popular <- popular[popular %in% cc$city_id]
found <- items$id %in% unique(cur$item)
js(list(month = month, built = format(Sys.Date()), home = home, defaults = unname(dflt[!is.na(dflt)]), popular = unname(popular[!is.na(popular)]), default_item = cfg$default_item, max_compare = cfg$max_compare,
        min_points = cfg$min_points, manual = manual, eur = round(cur$eur[1], 2), groups = cfg$groups,
        items = lapply(which(found), function(i) list(id = items$id[i], group = items$group[i], hy = items$hy[i], en = items$en[i]))),
   file.path(cand, "meta.json"))

icon <- c(pass = "✅", warn = "⚠️", fail = "❌")
md <- c(sprintf("## City prices %s: %s", month, if (ok) "passed, published" else "FAILED, the page keeps the last good month"), "",
        "| | Check | Result |", "|---|---|---|",
        vapply(checks, function(x) sprintf("| %s | %s | %s |", icon[[x$level]], x$id, x$text), ""))
writeLines(md, file.path(DIR, "report.md")); cat(md, sep = "\n")
if (nzchar(Sys.getenv("GITHUB_STEP_SUMMARY"))) cat(md, sep = "\n", file = Sys.getenv("GITHUB_STEP_SUMMARY"), append = TRUE)
if (ok) {
  pub <- file.path(DIR, "published"); unlink(pub, recursive = TRUE); dir.create(pub, recursive = TRUE)
  file.copy(file.path(cand, "meta.json"), pub); file.copy(file.path(cand, "cities.json"), pub)
  file.copy(file.path(cand, "p"), pub, recursive = TRUE)
}
if (!ok) quit(status = 1)
