# Dram rates page: daily buy and sell rates of the dram at banks and exchange points since 1 June 2019, next to the official
# rate of the Central Bank (R/rates_cba.R). Two sources of the same rate.am pages:
#   data/rates/live/          read from rate.am every day by R/rates_daily.R (from January 2027)
#   data/rates/archive/rows/  copies that the Internet Archive happened to save (R/rates_archive.R); not every day has one
#
# Series:
#   all_cash      banks and exchange points together, cash rates: the median of all of them (the page opens with it)
#   bank_cash     banks, cash rates
#   point_cash    exchange points, cash rates                (rate.am "cash" until 2024, then "retail", the rate for people)
#   bank_noncash  banks, non-cash rates
# Exchange point "corporate" rates (2024 onwards) and bank card rates are left out.
#
# One day:   for each series and currency, the median buy and sell rate across organisations (at least 3), after
#            dropping a rate more than 10% away from that day's median (an old or mistyped rate) and a sell rate below buy.
#            all_cash needs at least 3 banks and 3 exchange points on the same day: exchange points work with a smaller gap than
#            banks, so a day with only one of the two would move the median without any change in the market.
# One month: the average of the days of that month that have data. The number of days is shown with every month.
# CBA:       the official rate on the same day (on a day without one, the closest earlier day's).
# A day without data stays empty. Nothing is filled in.
#
# Writes data/rates/published/ (rates.json for the page, days.csv, months.csv, rates.xlsx, meta) and data/rates/report.md,
# only when no check fails; then copies the page and data into site/rates/.
invisible(Sys.setlocale("LC_ALL", "C.UTF-8"))
suppressPackageStartupMessages({ library(data.table); library(jsonlite); library(openxlsx) })

IN <- file.path("data", "rates", c("live", "archive/rows"))
START <- as.IDate("2019-06-01")
PUB <- file.path("data", "rates", "published")
REPORT <- file.path("data", "rates", "report.md")
CUR <- c("USD", "EUR", "RUB", "GEL", "GBP")
SERIES <- c("all_cash", "bank_cash", "point_cash", "bank_noncash")
MIN_ORGS <- 3L
MIN_MONTHS <- 24L

fs <- list.files(IN, pattern = "\\.csv$", full.names = TRUE)
if (!length(fs)) { message("Dram rates: no rows yet, page not built."); quit(status = 0) }
a <- rbindlist(lapply(fs, fread, encoding = "UTF-8", colClasses = list(character = c("rate_type", "org", "org_code", "snap_ts", "updated"))), fill = TRUE)
a <- a[as.IDate(rate_day) >= START]
setorder(a, -snap_ts)   # when a day was read more than once, the latest reading counts
a[is.na(rate_type), rate_type := ""]
a[, series := fcase(kind == "bank" & rate_type == "cash", "bank_cash",
                    kind == "bank" & rate_type == "non-cash", "bank_noncash",
                    kind == "exchange point" & rate_type %in% c("cash", "retail"), "point_cash", default = NA_character_)]
a <- a[!is.na(series) & currency %in% CUR & !is.na(buy) & !is.na(sell) & buy > 0 & sell > 0 & sell >= buy]
a[, `:=`(buy = buy / unit, sell = sell / unit, day = as.IDate(rate_day))]
a[is.na(org_code) | org_code == "", org_code := org]
a <- unique(a, by = c("day", "series", "currency", "org_code"))   # one rate per organisation and day
both <- a[series %in% c("bank_cash", "point_cash"), .(b = sum(series == "bank_cash"), p = sum(series == "point_cash")), by = .(day, currency)][b >= MIN_ORGS & p >= MIN_ORGS]
al <- a[series %in% c("bank_cash", "point_cash")][both[, .(day, currency)], on = .(day, currency)][, series := "all_cash"]
a <- rbind(a, al)
a[, mid := (buy + sell) / 2][, dmed := median(mid), by = .(day, series, currency)]
dropped <- a[abs(mid / dmed - 1) > 0.10]
a <- a[abs(mid / dmed - 1) <= 0.10]

d <- a[, .(orgs = .N, buy = median(buy), sell = median(sell), best_buy = max(buy), best_sell = min(sell)), by = .(day, series, currency)]
d <- d[orgs >= MIN_ORGS]

# official rate on the same days
cba_f <- file.path("data", "rates", "cba.csv")
cba <- if (file.exists(cba_f)) fread(cba_f, colClasses = list(character = c("asked_day", "rate_day", "currency"))) else NULL
if (!is.null(cba) && nrow(cba)) {
  cba <- cba[, .(day = as.IDate(asked_day), currency, cba = rate / amount)]
  d <- merge(d, cba, by = c("day", "currency"), all.x = TRUE)
} else d[, cba := NA_real_]
setorder(d, series, currency, day)

d[, month := format(day, "%Y-%m")]
m <- d[, .(days = .N, orgs = max(orgs), buy = mean(buy), sell = mean(sell),
           cba = if (all(!is.na(cba))) mean(cba) else NA_real_), by = .(series, currency, month)]
keep <- m[, .N, by = .(series, currency)][N >= MIN_MONTHS]
m <- m[keep[, .(series, currency)], on = .(series, currency)]
d <- d[keep[, .(series, currency)], on = .(series, currency)]
m[, `:=`(spread = sell - buy, spread_pct = 100 * (sell - buy) / ((sell + buy) / 2))]
setorder(m, series, currency, month)

# ---------- checks ----------
chk <- list()
add <- function(id, ok, msg, warn = FALSE) chk[[length(chk) + 1]] <<- list(id = id, status = if (ok) "pass" else if (warn) "warn" else "fail", msg = msg)
nd <- uniqueN(d$day)
add("days", nd >= 300, sprintf("%d days with rates from at least %d organisations.", nd, MIN_ORGS))
add("series", all(paste0(SERIES, "|USD") %in% keep[, paste(series, currency, sep = "|")]),
    sprintf("Series kept (at least %d months): %s.", MIN_MONTHS, paste(keep[, paste(series, currency)], collapse = ", ")))
add("order", m[, all(sell >= buy)], "Monthly sell rate is never below the buy rate.")
cmp <- m[!is.na(cba)]
far <- cmp[abs((buy + sell) / 2 / cba - 1) > 0.15]
add("cba", !nrow(far), if (!nrow(cmp)) "No CBA rates yet: the page shows the market rates only." else
    sprintf("%d of %d months are more than 15%% away from the CBA rate%s.", nrow(far), nrow(cmp),
            if (nrow(far)) paste0(": ", paste(head(far[, paste(series, currency, month)], 10), collapse = ", ")) else ""))
cba_cov <- if (nrow(m)) mean(!is.na(m$cba)) else 0
add("cba_cover", cba_cov >= 0.9, sprintf("%.0f%% of months have the CBA rate on all their days.", 100 * cba_cov), warn = TRUE)
last <- max(d$day)
ends <- d[, .(last = max(day)), by = series]   # each series by itself: one that stops must not hide behind the others
late <- ends[as.numeric(Sys.Date() - as.Date(last)) > 3]
add("fresh", !nrow(late), sprintf("Latest day with rates: %s.%s", paste(ends[, sprintf("%s %s", series, format(last))], collapse = ", "),
    if (nrow(late)) sprintf(" Older than 3 days: %s.", paste(late$series, collapse = ", ")) else ""), warn = TRUE)
updated <- { z <- max(a$snap_ts); paste(substr(z, 1, 4), substr(z, 5, 6), substr(z, 7, 8), sep = "-") }   # the day of the newest reading
RATE_SRC <- "rate.am, read daily and from copies in the Internet Archive; column cba: Central Bank of Armenia"
jump <- m[, .(month, series, currency, ch = (buy / shift(buy) - 1)), by = .(series, currency)][abs(ch) > 0.25]
add("jumps", !nrow(jump), sprintf("%d months where the buy rate moved more than 25%% from the month before%s.", nrow(jump),
    if (nrow(jump)) paste0(" (", paste(head(jump[, paste(series, currency, month)], 8), collapse = ", "), ")") else ""), warn = TRUE)
add("dropped", nrow(dropped) / (nrow(dropped) + nrow(a)) < 0.05,
    sprintf("%d of %d rates dropped as more than 10%% away from the day's median.", nrow(dropped), nrow(dropped) + nrow(a)), warn = TRUE)

st <- vapply(chk, `[[`, "", "status")
ok <- !any(st == "fail")
icon <- c(pass = "✅", warn = "⚠️", fail = "❌")
writeLines(c(sprintf("## Dram rates %s: %s", format(Sys.Date()), if (ok) "passed, published" else "failed, page not changed"), "",
             "| | Check | Result |", "|---|---|---|",
             vapply(chk, function(x) sprintf("| %s | %s | %s |", icon[[x$status]], x$id, x$msg), "")), REPORT)
if (!ok) { message(paste(readLines(REPORT), collapse = "\n")); quit(status = 1) }

# ---------- write ----------
unlink(PUB, recursive = TRUE); dir.create(PUB, recursive = TRUE)
r2 <- function(x) round(x, 4)
fwrite(m[, .(month, series, currency, days, organisations = orgs, buy = r2(buy), sell = r2(sell), spread = r2(spread),
             spread_pct = round(spread_pct, 3), cba = r2(cba), source = RATE_SRC)], file.path(PUB, "months.csv"))
fwrite(d[, .(day, series, currency, organisations = orgs, buy, sell, cba = r2(cba), buy_minus_cba = r2(buy - cba), sell_minus_cba = r2(sell - cba), best_buy, best_sell, source = RATE_SRC)], file.path(PUB, "days.csv"))

# one row per day: day, buy, sell, organisations, official rate
live_f <- list.files(IN[1], pattern = "^[0-9]{4}\\.csv$", full.names = TRUE)
live_from <- if (length(live_f)) min(unlist(lapply(live_f, function(f) format(fread(f, select = "rate_day")$rate_day)))) else NULL
out <- list(updated = updated, first = format(min(d$day)), last = format(last), days = nd, live = live_from, cur = CUR, series = SERIES,
            n = lapply(split(d[currency == "USD"], by = "series"), function(x) as.list(table(format(x$day, "%Y")))),
            d = lapply(split(d, paste(d$series, d$currency, sep = "|")),
                       function(x) lapply(seq_len(nrow(x)), function(i) list(format(x$day[i]), round(x$buy[i], 3), round(x$sell[i], 3), x$orgs[i],
                                                                              if (is.na(x$cba[i])) NULL else round(x$cba[i], 3)))))
writeLines(toJSON(out, auto_unbox = TRUE, null = "null", digits = NA), file.path(PUB, "rates.json"), useBytes = TRUE)

# Excel
lab <- c(all_cash = "Banks and exchange points, cash", bank_cash = "Banks, cash", bank_noncash = "Banks, non-cash", point_cash = "Exchange points, cash")
wb <- createWorkbook()
hs <- createStyle(textDecoration = "bold", border = "bottom")
readme <- c("Dram Strength Monitor: exchange rates at banks and exchange points in Armenia",
            sprintf("Days with rates: %d, from %s to %s. Built %s.", nd, format(min(d$day)), format(last), format(Sys.Date())),
            "",
            "Source: rate.am. Read from the site every day since January 2027; before that, from the copies of its pages that the Internet Archive (web.archive.org) saved.",
            "The Archive did not save every day. A day without data is missing, not filled in.",
            "Official rate: Central Bank of Armenia (api.cba.am), on the same days.",
            "",
            "Day: median buy and sell rate across organisations (at least 3), in drams for one unit of the currency.",
            "A rate more than 10% away from the day's median, or a sell rate below the buy rate, is left out.",
            "Banks and exchange points, cash: the median of all of them together, on days with at least 3 banks and 3 exchange points.",
            "Buy and sell minus CBA: the rate minus the Central Bank official rate of the same day, in drams.",
            "Month: average of the days of that month that have data. 'Days' says how many.",
            "Spread: sell minus buy; spread % = spread / average of buy and sell.")
addWorksheet(wb, "Read me"); writeData(wb, "Read me", data.frame(x = readme), colNames = FALSE); setColWidths(wb, "Read me", 1, 120)
dx <- d[, .(Day = as.Date(day), Series = lab[series], Currency = currency, Organisations = orgs, `Buy, median` = buy, `Sell, median` = sell,
            `CBA rate` = round(cba, 4),
            `Buy minus CBA` = round(buy - cba, 4), `Sell minus CBA` = round(sell - cba, 4), `Best buy` = best_buy, `Best sell` = best_sell)]
addWorksheet(wb, "Daily"); writeData(wb, "Daily", dx, headerStyle = hs); freezePane(wb, "Daily", firstRow = TRUE); setColWidths(wb, "Daily", 1:11, "auto")
mx <- m[, .(Month = month, Series = lab[series], Currency = currency, `Days with data` = days, `Organisations (most on a day)` = orgs,
            Buy = round(buy, 2), Sell = round(sell, 2), Spread = round(spread, 2), `Spread %` = round(spread_pct, 2), `CBA rate` = round(cba, 2))]
addWorksheet(wb, "Monthly"); writeData(wb, "Monthly", mx, headerStyle = hs); freezePane(wb, "Monthly", firstRow = TRUE); setColWidths(wb, "Monthly", 1:10, "auto")
source(file.path("R", "xlsx_save.R")); save_xlsx(wb, file.path(PUB, "rates.xlsx"), stamp = format(last))

writeLines(toJSON(list(built = format(Sys.Date()), updated = updated, first = format(min(d$day)), last = format(last), days = nd), auto_unbox = TRUE), file.path(PUB, "meta.json"))

# ---------- page ----------
site <- file.path("site", "rates")
unlink(site, recursive = TRUE); dir.create(file.path(site, "data"), recursive = TRUE)
if (!file.copy(file.path("rates", "index.html"), file.path(site, "index.html"))) stop("rates/index.html is missing")
invisible(file.copy(list.files(PUB, full.names = TRUE), file.path(site, "data")))
message(paste(readLines(REPORT), collapse = "\n"))
message("Dram rates page written to site/rates/")
