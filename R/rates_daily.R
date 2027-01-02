# The rates that rate.am shows right now, for banks and for exchange points: two page views, once per run.
# rate.am does not keep past rates, so a day that is not read on the day itself is lost unless the Internet Archive saved it.
#
# Uses the reader of R/rates_archive.R and saves in the same form in data/rates/live/<year>.csv. rate_day is the day of the
# reading (Yerevan time): the page shows the rates in force at that moment. An organisation that has not confirmed its rate for
# more than 3 days is left out. Reading twice on one day replaces the first reading of that page.
# Writes data/rates/live/warnings.txt and stops with an error when a page gives too few organisations; a page that reads well is saved.
Sys.setenv(RATES_TEST = "1"); source(file.path("R", "rates_archive.R"))
LIVE <- file.path("data", "rates", "live"); dir.create(LIVE, recursive = TRUE, showWarnings = FALSE)
PAGES <- c(bank = "https://www.rate.am/hy/armenian-dram-exchange-rates/banks",
           `exchange point` = "https://www.rate.am/hy/armenian-dram-exchange-rates/exchange-points")
MIN_ORGS <- c(bank = 10, `exchange point` = 10)
CUR <- c("USD", "EUR", "RUB", "GEL", "GBP")
MAX_AGE <- 3

live_rows <- function(rows, k, now, url) {   # the rows of one page that count for the day of the reading
  day <- as.Date(format(now, tz = "Asia/Yerevan"))
  x <- rows[kind == k & currency %in% CUR & rate_type != "card" & as.numeric(day - as.Date(substr(updated, 1, 10))) <= MAX_AGE]
  x[, c("rate_day", "snap_day", "snap_ts", "layout", "url") := list(day, day, format(now, "%Y%m%d%H%M%S", tz = "UTC"), "live", url)]
  x[, .(rate_day, snap_day, snap_ts, kind, org, org_code, rate_type, currency, unit, buy, sell, updated, layout, url)]
}

if (Sys.getenv("RATES_LIVE_TEST") != "1") {
  warn <- character(); got <- list()
  for (k in names(PAGES)) {
    r <- get(PAGES[[k]], tries = 4); now <- Sys.time()
    st <- if (is.null(r)) "no answer" else paste("status", resp_status(r))
    res <- if (!is.null(r) && resp_status(r) == 200) tryCatch(read_copy(resp_body_raw(r), list(kind = k, url_type = NA_character_)), error = function(e) NULL)
    x <- if (!is.null(res$rows)) live_rows(res$rows, k, now, PAGES[[k]])
    n <- if (is.null(x)) 0L else x[currency == "USD" & rate_type %in% c("cash", "retail") & !is.na(buy) & !is.na(sell), uniqueN(org_code)]
    message(k, ": ", st, ", ", n, " organisations with a US dollar cash rate")
    if (n < MIN_ORGS[[k]]) warn <- c(warn, sprintf("rate.am, %s page: %s, only %d organisations with a US dollar cash rate.", k, st, n)) else got[[k]] <- x
    Sys.sleep(PAUSE)
  }
  if (length(got)) {
    nr <- rbindlist(got)
    f <- file.path(LIVE, paste0(format(nr$rate_day[1], "%Y"), ".csv"))
    if (file.exists(f)) {
      old <- fread(f, colClasses = list(character = c("snap_ts", "org_code", "updated")), encoding = "UTF-8")
      old[, c("rate_day", "snap_day") := list(as.Date(rate_day), as.Date(snap_day))]
      nr <- rbind(old[!unique(nr[, .(rate_day, kind)]), on = .(rate_day, kind)], nr)
    }
    setorder(nr, rate_day, kind, rate_type, org, currency); fwrite(nr, f)
  }
  writeLines(warn, file.path(LIVE, "warnings.txt"))
  if (length(warn)) stop(paste(warn, collapse = " "))
}
