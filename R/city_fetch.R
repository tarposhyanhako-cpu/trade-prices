# City prices: once a month, download the prices of every Numbeo city (all items)
# and the official euro rate of the Central Bank of Armenia (CBA).
#
# Needs NUMBEO_API_KEY (Numbeo API subscription or a key given with Numbeo's
# written permission). Without a key the script does nothing.
# For tests, set CITY_FIXTURES to a folder with cities.json and prices/<city_id>.json
# (same format as the API answers) and fx.csv (iso,amount,rate).
#
# Prices are asked from Numbeo in euros (currency=EUR) and converted to drams with
# the CBA euro rate, so one official rate is used for every city.
#
# Writes:
#   data/city/cities.csv               every Numbeo city: id, name, country, position
#   data/city/raw/<YYYY-MM>.csv.gz     one row per city and item, in euros
#   data/city/fx/<YYYY-MM>.csv         drams per euro (and other currencies), CBA

invisible(Sys.setlocale("LC_ALL", "C.UTF-8"))
suppressPackageStartupMessages({
  library(httr2)
  library(jsonlite)
  library(data.table)
})
`%||%` <- function(a, b) if (is.null(a) || !length(a)) b else a

KEY <- trimws(Sys.getenv("NUMBEO_API_KEY"))
FIX <- trimws(Sys.getenv("CITY_FIXTURES"))
if (KEY == "" && FIX == "") { message("No NUMBEO_API_KEY: city prices are not downloaded."); quit(status = 0) }
SLEEP <- as.numeric(Sys.getenv("CITY_SLEEP", "0.3"))

month <- format(Sys.Date(), "%Y-%m")
DIR <- file.path("data", "city"); RAW <- file.path(DIR, "raw"); FX <- file.path(DIR, "fx")
dir.create(RAW, recursive = TRUE, showWarnings = FALSE); dir.create(FX, recursive = TRUE, showWarnings = FALSE)
out <- file.path(RAW, paste0(month, ".csv.gz"))
if (file.exists(out) && Sys.getenv("CITY_FORCE") != "1" &&
    difftime(Sys.time(), file.mtime(out), units = "days") < 25) {
  message("City prices for ", month, " already downloaded."); quit(status = 0)
}

numbeo <- function(path, params) {
  for (t in 1:5) {
    Sys.sleep(SLEEP)
    resp <- request(paste0("https://www.numbeo.com/api/", path)) |>
      req_url_query(api_key = KEY, !!!params) |>
      req_timeout(60) |> req_error(is_error = function(r) FALSE) |> req_perform()
    st <- resp_status(resp)
    if (st == 200) {
      js <- fromJSON(resp_body_string(resp), simplifyDataFrame = TRUE)
      if (!is.null(js$error)) stop("Numbeo: ", js$error)
      return(js)
    }
    if (st %in% c(429, 500, 502, 503, 504)) { Sys.sleep(10 * t); next }
    stop(sprintf("Numbeo HTTP %d", st))
  }
  stop("Numbeo: too many failed tries")
}

# ---------- 1. every city ----------
cl <- if (FIX != "") fromJSON(file.path(FIX, "cities.json"), simplifyDataFrame = TRUE) else numbeo("cities", list())
cities <- as.data.table(cl$cities)
cities <- cities[, .(city_id, city, country, lat = latitude, lon = longitude)]
fwrite(cities, file.path(DIR, "cities.csv"))
message(sprintf("Numbeo lists %d cities", nrow(cities)))

# ---------- 2. prices of every city, in euros ----------
rows <- vector("list", nrow(cities)); failed <- 0L
for (i in seq_len(nrow(cities))) {
  id <- cities$city_id[i]
  js <- tryCatch(
    if (FIX != "") fromJSON(file.path(FIX, "prices", paste0(id, ".json")), simplifyDataFrame = TRUE)
    else numbeo("city_prices", list(city_id = id, currency = "EUR")),
    error = function(e) NULL)
  if (is.null(js) || !length(js$prices)) { failed <- failed + 1L; next }
  p <- as.data.table(js$prices)
  for (c in c("item_id", "item_name", "average_price", "data_points")) if (!c %in% names(p)) p[[c]] <- NA
  rows[[i]] <- p[!is.na(average_price), .(city_id = id, currency = js$currency %||% "EUR", item_id, item_name,
                                          price = average_price, points = data_points)]
  if (i %% 500 == 0) message(sprintf("  %d of %d cities", i, nrow(cities)))
}
d <- rbindlist(rows, fill = TRUE)
if (!nrow(d)) stop("No city prices could be downloaded")
fwrite(d, out)
message(sprintf("Saved %s: %d prices for %d cities (%d without prices)", out, nrow(d), uniqueN(d$city_id), failed))

# ---------- 3. official exchange rates: Central Bank of Armenia ----------
source(file.path("R", "city_fx.R"))
fx <- NULL
if (FIX != "") {
  fx <- fread(file.path(FIX, "fx.csv"))[, `:=`(date = format(Sys.Date()), source = "test")]
} else {
  fx <- cba_fx(Sys.Date())
}
if (is.null(fx) || !nrow(fx[iso == "EUR"])) stop("No euro rate from the Central Bank of Armenia")
fwrite(fx, file.path(FX, paste0(month, ".csv")))
message(sprintf("CBA rate: 1 EUR = %.2f AMD (%s)", fx[iso == "EUR", rate / amount], fx$date[1]))
