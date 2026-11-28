# City prices: turn the latest Numbeo download into page data, in drams,
# check it, and publish it only if the checks pass.
#
# Reads  data/city/raw/<YYYY-MM>.csv.gz, data/city/fx/<YYYY-MM>.csv, data/city/config.json
# Writes data/city/candidate.json      this month's page data
#        data/city/report.md           the check report
#        data/city/published.json      = candidate, only when no check failed
#
# Price in drams = Numbeo average price x (CBA rate / CBA amount) of the city's currency.
# An item with fewer than MIN_POINTS Numbeo entries is kept but marked as uncertain.

invisible(Sys.setlocale("LC_ALL", "C.UTF-8"))
suppressPackageStartupMessages({
  library(data.table)
  library(jsonlite)
})
MIN_POINTS <- 5
DIR <- file.path("data", "city")
files <- sort(list.files(file.path(DIR, "raw"), pattern = "^\\d{4}-\\d{2}\\.csv\\.gz$", full.names = TRUE))
if (!length(files)) { message("No city price data yet."); quit(status = 0) }

cfg <- fromJSON(file.path(DIR, "config.json"), simplifyDataFrame = TRUE)
cities <- as.data.table(cfg$cities); products <- as.data.table(cfg$products)

prices_of <- function(f) {
  m <- sub("\\.csv\\.gz$", "", basename(f))
  raw <- fread(f, encoding = "UTF-8")
  fxf <- file.path(DIR, "fx", paste0(m, ".csv"))
  if (!file.exists(fxf)) return(NULL)
  fx <- fread(fxf)[, .(currency = iso, amd = rate / amount, fx_source = source)]
  raw <- merge(raw, fx, by = "currency", all.x = TRUE)
  # match Numbeo items to our product list
  raw[, product := NA_character_]
  for (i in seq_len(nrow(products))) raw[is.na(product) & grepl(products$match[i], item_name, ignore.case = TRUE, perl = TRUE), product := products$id[i]]
  raw <- raw[!is.na(product) & !is.na(average_price) & average_price > 0]
  raw[, .(month = m, city, product, amd = average_price * amd, low = lowest_price * amd, high = highest_price * amd,
          points = data_points, currency, fx_source, last_update)]
}
cur <- prices_of(tail(files, 1))
prev <- if (length(files) > 1) prices_of(files[length(files) - 1]) else NULL
month <- cur$month[1]

# ---------- checks ----------
checks <- list(); add <- function(id, level, text) checks[[length(checks) + 1]] <<- list(id = id, level = level, text = text)
home <- cfg$home
have <- cur[, .N, by = city]
miss_city <- setdiff(cities$city, have$city)
add("cities", if (home %in% miss_city || length(miss_city) > 3) "fail" else if (length(miss_city)) "warn" else "pass",
    if (length(miss_city)) sprintf("Cities without data: %s.", paste(miss_city, collapse = ", ")) else sprintf("All %d cities have data.", nrow(cities)))
hp <- cur[city == home]
miss_home <- setdiff(products$id, hp$product)
add("home_products", if (length(miss_home) > 4) "fail" else if (length(miss_home)) "warn" else "pass",
    sprintf("%s has %d of %d products%s.", home, nrow(hp), nrow(products), if (length(miss_home)) paste0(" (missing: ", paste(miss_home, collapse = ", "), ")") else ""))
nofx <- unique(cur[is.na(amd), currency])
add("fx", if (length(nofx)) "fail" else "pass", if (length(nofx)) sprintf("No exchange rate for: %s.", paste(nofx, collapse = ", ")) else
    sprintf("Exchange rates: %s.", paste(setdiff(unique(cur$fx_source), "AMD"), collapse = ", ")))
low <- cur[points < MIN_POINTS, .N]
add("data_points", if (low > 0.3 * nrow(cur)) "warn" else "pass", sprintf("%d of %d prices have fewer than %d Numbeo entries (shown as uncertain).", low, nrow(cur), MIN_POINTS))
bad <- cur[!is.finite(amd) | amd <= 0, .N]
add("values", if (bad) "fail" else "pass", sprintf("%d prices are zero, negative or missing.", bad))
if (!is.null(prev)) {
  j <- merge(cur[, .(city, product, amd)], prev[, .(city, product, old = amd)], by = c("city", "product"))
  j[, r := amd / old]
  jumps <- j[r > 2 | r < 0.5]
  add("jumps", if (nrow(jumps) > 0.1 * nrow(j)) "fail" else if (nrow(jumps)) "warn" else "pass",
      if (nrow(jumps)) sprintf("%d prices moved more than x2 since %s: %s.", nrow(jumps), prev$month[1],
                               paste(head(sprintf("%s %s", jumps$city, jumps$product), 12), collapse = "; ")) else
        sprintf("No price moved more than x2 since %s.", prev$month[1]))
}
lv <- vapply(checks, function(x) x$level, ""); ok <- !any(lv == "fail")

# ---------- page data ----------
r0 <- function(x) round(x)
data <- list(
  meta = list(month = month, built = format(Sys.Date()), home = home, source = "Numbeo", min_points = MIN_POINTS,
              fx = setdiff(unique(cur$fx_source), "AMD")),
  cities = lapply(seq_len(nrow(cities)), function(i) list(id = cities$city[i], hy = cities$hy[i], en = cities$en[i],
                                                          cur = cities$cur[i], lat = cities$lat[i], lon = cities$lon[i])),
  products = lapply(seq_len(nrow(products)), function(i) list(id = products$id[i], hy = products$hy[i], en = products$en[i], group = products$group[i])),
  prices = lapply(split(cur, by = "product"), function(d) setNames(lapply(seq_len(nrow(d)), function(i) c(r0(d$amd[i]), d$points[i])), d$city)))
txt <- toJSON(data, auto_unbox = TRUE, digits = NA, null = "null")
writeLines(txt, file.path(DIR, "candidate.json"), useBytes = TRUE)
icon <- c(pass = "✅", warn = "⚠️", fail = "❌")
md <- c(sprintf("## City prices %s: %s", month, if (ok) "passed, published" else "FAILED, the page keeps the last good month"), "",
        "| | Check | Result |", "|---|---|---|",
        vapply(checks, function(x) sprintf("| %s | %s | %s |", icon[[x$level]], x$id, x$text), ""))
writeLines(md, file.path(DIR, "report.md")); cat(md, sep = "\n")
if (nzchar(Sys.getenv("GITHUB_STEP_SUMMARY"))) cat(md, sep = "\n", file = Sys.getenv("GITHUB_STEP_SUMMARY"), append = TRUE)
if (ok) writeLines(txt, file.path(DIR, "published.json"), useBytes = TRUE)
if (!ok) quit(status = 1)
