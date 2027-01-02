# Official exchange rates of the Central Bank of Armenia (CBA) for the Dram Strength Monitor, every day they were set.
# Source: https://api.cba.am/exchangerates.asmx, operation ExchangeRatesByDateRangeByISO (rates between two days).
# Saves data/rates/cba_daily.csv (day, currency, amount, rate, per_unit). `day` is the day for which the CBA set the rate;
# weekends and holidays have no row. Nothing is filled in.
# The first run asks for everything since 1993, when the dram was introduced. Later runs ask for the last 45 days again,
# so a late correction by the CBA gets in. CBA_ALL=1 asks for everything again.
# The Russian rouble is kept from 1998 (ISO code RUB, after the three zeros were dropped), the euro from 1999.
suppressPackageStartupMessages({ library(httr2); library(data.table); library(xml2) })
OUT <- file.path("data", "rates", "cba_daily.csv")
CUR <- c("USD", "EUR", "RUB")
START <- as.Date("1993-11-22")
today <- as.Date(format(Sys.time(), tz = "Asia/Yerevan", "%Y-%m-%d"))

ask <- function(from, to) {
  body <- sprintf('<?xml version="1.0" encoding="utf-8"?><soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/"><soap:Body><ExchangeRatesByDateRangeByISO xmlns="http://www.cba.am/"><ISOCodes>%s</ISOCodes><DateFrom>%sT00:00:00</DateFrom><DateTo>%sT00:00:00</DateTo></ExchangeRatesByDateRangeByISO></soap:Body></soap:Envelope>',
                  paste(CUR, collapse = ","), from, to)
  request("https://api.cba.am/exchangerates.asmx") |>
    req_headers(`Content-Type` = "text/xml; charset=utf-8", SOAPAction = '"http://www.cba.am/ExchangeRatesByDateRangeByISO"') |>
    req_body_raw(body) |> req_timeout(90) |> req_retry(max_tries = 4, backoff = function(i) 5 * i) |>
    req_perform() |> resp_body_string()
}
read_rates <- function(x) {
  n <- xml_find_all(read_xml(x), "//*[*[local-name()='RateDate'] and *[local-name()='Rate']]")
  v <- function(k) xml_text(xml_find_first(n, sprintf("./*[local-name()='%s']", k)))
  if (!length(n)) return(NULL)
  data.table(day = substr(v("RateDate"), 1, 10), currency = v("ISO"), amount = as.numeric(v("Amount")), rate = as.numeric(v("Rate")))
}

if (!interactive() && Sys.getenv("CBA_TEST") != "1") {
  old <- if (file.exists(OUT) && Sys.getenv("CBA_ALL") != "1") fread(OUT, colClasses = list(character = "day")) else NULL
  from <- if (is.null(old)) START else as.Date(max(old$day)) - 45
  cuts <- seq(from, today, by = "1 year")
  got <- lapply(seq_along(cuts), function(i) {
    a <- cuts[i]; b <- if (i < length(cuts)) cuts[i + 1] - 1 else today
    x <- ask(a, b); r <- read_rates(x)
    if (i == 1) message(substr(x, 1, 1500))
    message(sprintf("%s to %s: %d rates", a, b, if (is.null(r)) 0L else nrow(r)))
    Sys.sleep(1); r
  })
  new <- rbindlist(got)
  if (!nrow(new)) stop("The Central Bank service gave no rates.")
  new <- new[currency %in% CUR & is.finite(rate) & rate > 0 & amount > 0]
  new <- new[!(currency == "RUB" & day < "1998-01-01") & !(currency == "EUR" & day < "1999-01-01")]
  new[, per_unit := round(rate / amount, 6)]
  all <- rbind(new, if (!is.null(old)) old[day < as.character(from)])   # the days asked again replace what was saved
  all <- unique(all, by = c("day", "currency"))
  lost <- if (is.null(old)) 0L else nrow(old[!all, on = .(day, currency)])
  if (lost > 0) stop(sprintf("%d saved rates are missing in the new answer, file not changed.", lost))
  if (!all(CUR %in% all$currency)) stop("A currency is missing, file not changed.")
  setorder(all, day, currency)
  dir.create(dirname(OUT), showWarnings = FALSE, recursive = TRUE)
  fwrite(all, OUT)
  print(all[, .(first = min(day), last = max(day), days = .N), by = currency])
}
