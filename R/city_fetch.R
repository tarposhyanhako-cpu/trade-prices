# City prices: download this month's prices from the Numbeo API and the official
# exchange rates of the Central Bank of Armenia (CBA).
#
# Needs NUMBEO_API_KEY (paid Numbeo API subscription). Without a key the script
# does nothing. For tests, set CITY_FIXTURES to a folder with <City>.json files
# (same format as the API answer) and fx.csv (iso,amount,rate).
#
# Runs at most once a month: if this month's file exists and is newer than
# 25 days, it stops (set CITY_FORCE=1 to download again).
#
# Writes:
#   data/city/raw/<YYYY-MM>.csv.gz   one row per city and Numbeo item
#   data/city/fx/<YYYY-MM>.csv       AMD per unit of each currency (CBA)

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

cfg <- fromJSON("data/city/config.json", simplifyDataFrame = TRUE)
month <- format(Sys.Date(), "%Y-%m")
RAW <- file.path("data", "city", "raw"); FX <- file.path("data", "city", "fx")
dir.create(RAW, recursive = TRUE, showWarnings = FALSE); dir.create(FX, recursive = TRUE, showWarnings = FALSE)
out <- file.path(RAW, paste0(month, ".csv.gz"))
if (file.exists(out) && Sys.getenv("CITY_FORCE") != "1" &&
    difftime(Sys.time(), file.mtime(out), units = "days") < 25) {
  message("City prices for ", month, " already downloaded."); quit(status = 0)
}

# ---------- Numbeo ----------
numbeo <- function(path, params) {
  for (t in 1:4) {
    Sys.sleep(1)
    resp <- request(paste0("https://www.numbeo.com/api/", path)) |>
      req_url_query(api_key = KEY, !!!params) |>
      req_timeout(60) |> req_error(is_error = function(r) FALSE) |> req_perform()
    st <- resp_status(resp)
    if (st == 200) {
      js <- fromJSON(resp_body_string(resp), simplifyDataFrame = TRUE)
      if (!is.null(js$error)) stop("Numbeo: ", js$error)
      return(js)
    }
    if (st %in% c(429, 500, 502, 503, 504)) { Sys.sleep(15 * t); next }
    stop(sprintf("Numbeo HTTP %d", st))
  }
  stop("Numbeo: too many failed tries")
}
city_prices <- function(city, country) {
  if (FIX != "") return(fromJSON(file.path(FIX, paste0(city, ".json")), simplifyDataFrame = TRUE))
  js <- tryCatch(numbeo("city_prices", list(city = city, country = country)), error = function(e) NULL)
  if (is.null(js) || !length(js$prices)) js <- numbeo("city_prices", list(query = paste(city, country, sep = ", ")))
  js
}

rows <- list(); failed <- c()
for (i in seq_len(nrow(cfg$cities))) {
  cc <- cfg$cities[i, ]
  js <- tryCatch(city_prices(cc$city, cc$country), error = function(e) { message("  ", cc$city, ": ", conditionMessage(e)); NULL })
  if (is.null(js) || !length(js$prices)) { failed <- c(failed, cc$city); next }
  p <- as.data.table(js$prices)
  for (c in c("item_id", "item_name", "average_price", "lowest_price", "highest_price", "data_points")) if (!c %in% names(p)) p[[c]] <- NA
  rows[[cc$city]] <- p[, .(month = month, city = cc$city, currency = js$currency %||% NA_character_,
                           item_id, item_name, average_price, lowest_price, highest_price, data_points,
                           contributors12months = js$contributors12months %||% NA,
                           last_update = sprintf("%s-%02d", js$yearLastUpdate %||% NA, as.integer(js$monthLastUpdate %||% NA)))]
  message(sprintf("  %s: %d items in %s", cc$city, nrow(p), js$currency %||% "?"))
}
if (!length(rows)) stop("No city could be downloaded")
fwrite(rbindlist(rows, fill = TRUE), out)
message("Saved ", out, if (length(failed)) paste0(" (missing: ", paste(failed, collapse = ", "), ")") else "")

# ---------- official exchange rates: Central Bank of Armenia ----------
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
  d <- data.table(iso = vapply(blocks, tag, "", t = "ISO"), amount = as.numeric(vapply(blocks, tag, "", t = "Amount")),
                  rate = as.numeric(vapply(blocks, tag, "", t = "Rate")), date = date, source = "CBA")
  d[!is.na(rate) & rate > 0]
}
fx <- NULL
if (FIX != "") {
  fx <- fread(file.path(FIX, "fx.csv"))[, `:=`(date = format(Sys.Date()), source = "test")]
} else {
  for (k in 0:7) { fx <- tryCatch(cba_rates(format(Sys.Date() - k)), error = function(e) NULL); if (!is.null(fx)) break }
}
need <- setdiff(unique(rbindlist(rows, fill = TRUE)$currency), c("AMD", NA))
miss <- setdiff(need, fx$iso)
if (length(miss) && FIX == "") {
  # Currencies the CBA does not publish: Numbeo's own rate, marked as such
  nb <- tryCatch(numbeo("currency_exchange_rates", list()), error = function(e) NULL)
  if (!is.null(nb) && length(nb$exchange_rates)) {
    r <- as.data.table(nb$exchange_rates)            # one_usd_to_currency per currency
    usd <- fx[iso == "USD", rate / amount]
    if (length(usd)) fx <- rbind(fx, r[currency %in% miss, .(iso = currency, amount = 1, rate = usd / one_usd_to_currency,
                                                           date = format(Sys.Date()), source = "Numbeo")], fill = TRUE)
  }
}
fwrite(rbind(data.table(iso = "AMD", amount = 1, rate = 1, date = format(Sys.Date()), source = "AMD"), fx, fill = TRUE),
       file.path(FX, paste0(month, ".csv")))
message("Exchange rates saved: ", nrow(fx), " currencies")

