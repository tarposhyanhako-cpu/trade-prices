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
cba_rates <- function(date) {
  body <- sprintf('<?xml version="1.0" encoding="utf-8"?><soap:Envelope xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/"><soap:Body><ExchangeRatesByDate xmlns="http://www.cba.am/"><date>%sT00:00:00</date></ExchangeRatesByDate></soap:Body></soap:Envelope>', date)
  resp <- request("https://api.cba.am/exchangerates.asmx") |>
    req_headers(`Content-Type` = "text/xml; charset=utf-8", SOAPAction = '"http://www.cba.am/ExchangeRatesByDate"') |>
    req_body_raw(body) |> req_timeout(60) |> req_error(is_error = function(r) FALSE) |> req_perform()
  if (resp_status(resp) != 200) return(NULL)
  x <- resp_body_string(resp)
  blocks <- regmatches(x, gregexpr("<ExchangeRate>.*?</ExchangeRate>", x))[[1]]
  if (!length(blocks)) return(NULL)
  tag <- function(b, t) sub(sprintf(".*<%s>([^<]*)</%s>.*", t, t), "\\1", b)
  r <- data.table(iso = vapply(blocks, tag, "", t = "ISO"), amount = as.numeric(vapply(blocks, tag, "", t = "Amount")),
                  rate = as.numeric(vapply(blocks, tag, "", t = "Rate")), date = date, source = "CBA")
  r[!is.na(rate) & rate > 0]
}
fx <- NULL
if (FIX != "") {
  fx <- fread(file.path(FIX, "fx.csv"))[, `:=`(date = format(Sys.Date()), source = "test")]
} else {
  for (k in 0:7) { fx <- tryCatch(cba_rates(format(Sys.Date() - k)), error = function(e) NULL); if (!is.null(fx)) break }
}
if (is.null(fx) || !nrow(fx[iso == "EUR"])) stop("No euro rate from the Central Bank of Armenia")
fwrite(fx, file.path(FX, paste0(month, ".csv")))
message(sprintf("CBA rate: 1 EUR = %.2f AMD (%s)", fx[iso == "EUR", rate / amount], fx$date[1]))
