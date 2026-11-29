# Official exchange rates of the Central Bank of Armenia (CBA), used by the city prices scripts.
# cba_rates(date): every CBA rate on one day (iso, amount, rate, date, source), or NULL.
# cba_fx(day):     the rates of `day`, or of the closest earlier day with rates (up to 7 days back).
suppressPackageStartupMessages({
  library(httr2)
  library(data.table)
})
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
cba_fx <- function(day = Sys.Date()) {
  for (k in 0:7) {
    fx <- tryCatch(cba_rates(format(as.Date(day) - k)), error = function(e) NULL)
    if (!is.null(fx) && nrow(fx[iso == "EUR"])) return(fx)
  }
  NULL
}
