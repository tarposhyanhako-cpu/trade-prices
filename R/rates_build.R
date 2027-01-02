# Dram Strength Monitor (/rates/): the official rates of the Central Bank of Armenia (CBA), one line per year.
# Input: data/rates/cba_daily.csv, read from the CBA every day by R/rates_cba.R (from January 2000, the first month the service has).
#
# A day without a CBA rate (weekend, holiday) is left out. Nothing is filled in.
# WRONG_2000: eleven days of January 2000, all weekends and one holiday (6 January), for which the service gives other figures (the US
# dollar 4-6% above the days on both sides, the euro up to 13% below). They are left out.
#
# Writes data/rates/published/ (rates.json for the page, days.csv, months.csv, rates.xlsx, meta.json) and data/rates/report.md,
# only when no check fails; then copies the page and data into site/rates/.
invisible(Sys.setlocale("LC_ALL", "C.UTF-8"))
suppressPackageStartupMessages({ library(data.table); library(jsonlite); library(openxlsx) })

PUB <- file.path("data", "rates", "published")
REPORT <- file.path("data", "rates", "report.md")
CUR <- c("USD", "EUR", "RUB")
SRC <- "Central Bank of Armenia"
WRONG_2000 <- sprintf("2000-01-%02d", c(1, 2, 6, 8, 9, 15, 16, 22, 23, 29, 30))

raw <- fread(file.path("data", "rates", "cba_daily.csv"), colClasses = list(character = "day"))
d <- raw[currency %in% CUR & !day %in% WRONG_2000, .(day = as.IDate(day), currency, rate = per_unit)]
setorder(d, currency, day)
d[, year := year(day)]
last <- max(d$day); first <- min(d$day)

# ---------- checks ----------
chk <- list()
add <- function(id, ok, msg, warn = FALSE) chk[[length(chk) + 1]] <<- list(id = id, status = if (ok) "pass" else if (warn) "warn" else "fail", msg = msg)
nd <- uniqueN(d$day)
add("values", d[, all(is.finite(rate) & rate > 0)], "Every rate is a positive number.")
add("single", !anyDuplicated(d, by = c("day", "currency")), "One rate per day and currency.")
add("same_days", nrow(d) == nd * length(CUR), sprintf("%d days, each with a rate for %s.", nd, paste(CUR, collapse = ", ")))
yr <- d[currency == "USD", .N, by = year]
full <- yr[year < year(last)]
add("years", nrow(full) == year(last) - 2000 && all(full$N >= 240),
    sprintf("Full years 2000 to %d, %d to %d days with a rate in each.", year(last) - 1L, min(full$N), max(full$N)))
d[, `:=`(gap = as.integer(day - shift(day)), ch = rate / shift(rate) - 1), by = currency]
add("gaps", d[, max(gap, na.rm = TRUE)] <= 14, sprintf("Longest time without a rate: %d days (New Year holidays).", d[, max(gap, na.rm = TRUE)]))
# a rate that jumps and comes straight back is a typing or service error, not a market move
d[, back := abs(ch) > 0.04 & abs(shift(rate, -1) / shift(rate) - 1) < 0.01, by = currency]
add("spikes", !any(d[currency == "USD"]$back, na.rm = TRUE), sprintf("US dollar: %d days jump by more than 4%% and come straight back.", sum(d[currency == "USD"]$back, na.rm = TRUE)))
big <- d[abs(ch) > 0.25]
add("jumps", !nrow(big), sprintf("%d changes of more than 25%% from one rate to the next.", nrow(big)))
late <- as.numeric(Sys.Date() - as.Date(last))
add("fresh", late <= 14, sprintf("Latest rate: %s, %d days ago.", format(last), as.integer(late)), warn = TRUE)

st <- vapply(chk, `[[`, "", "status")
ok <- !any(st == "fail")
icon <- c(pass = "✅", warn = "⚠️", fail = "❌")
writeLines(c(sprintf("## Dram rates %s: %s", format(Sys.Date()), if (ok) "passed, published" else "failed, page not changed"), "",
             "| | Check | Result |", "|---|---|---|",
             vapply(chk, function(x) sprintf("| %s | %s | %s |", icon[[x$status]], x$id, x$msg), "")), REPORT)
if (!ok) { message(paste(readLines(REPORT), collapse = "\n")); quit(status = 1) }

# ---------- write ----------
unlink(PUB, recursive = TRUE); dir.create(PUB, recursive = TRUE)
fwrite(d[order(day, currency), .(day, currency, rate, source = SRC)], file.path(PUB, "days.csv"))

mo <- d[order(match(currency, CUR), day), .(days = .N, median = round(median(rate), 4)), by = .(month = format(day, "%Y-%m"), currency)]
fwrite(mo[order(month, currency), .(month, currency, days_with_a_rate = days, median_rate = median, source = SRC)], file.path(PUB, "months.csv"))

# days: month and day as a number (315 = 15 March), by year; v: the rates on those days, by currency and year
by_year <- function(x, f) lapply(split(x, by = "year"), f)
out <- list(first = format(first), last = format(last), days = nd, cur = CUR,
            d = by_year(d[currency == "USD"], function(x) I(month(x$day) * 100L + mday(x$day))),
            v = setNames(lapply(CUR, function(k) by_year(d[currency == k], function(x) I(x$rate))), CUR))
writeLines(toJSON(out, auto_unbox = TRUE, digits = NA), file.path(PUB, "rates.json"), useBytes = TRUE)

# Excel
wb <- createWorkbook()
hs <- createStyle(textDecoration = "bold", border = "bottom")
readme <- c("Dram Strength Monitor: official exchange rates of the Central Bank of Armenia",
            sprintf("%d days, from %s to %s. Built %s.", nd, format(first), format(last), format(Sys.Date())),
            "",
            "Source: Central Bank of Armenia, https://api.cba.am/exchangerates.asmx, read every day.",
            "Rate: drams for one unit of the currency. A lower rate means a stronger dram.",
            "Weekends and holidays have no row, because the Central Bank sets no rate for them. Nothing is filled in.",
            sprintf("Left out: %d days of January 2000 (1, 2, 6, 8, 9, 15, 16, 22, 23, 29 and 30), for which the Central Bank service gives figures that do not fit the days around them.", length(WRONG_2000)),
            "Sheet 'Monthly median': the middle one of all daily rates of the month. For a month that is not over, the days so far.",
            "Sheet 'By year': average, lowest and highest rate of the days of each year, and the last rate of the year. The newest year is not complete until its end.")
addWorksheet(wb, "Read me"); writeData(wb, "Read me", data.frame(x = readme), colNames = FALSE); setColWidths(wb, "Read me", 1, 120)
dx <- dcast(d, day ~ factor(currency, CUR), value.var = "rate"); dx[, day := as.Date(day)]; setnames(dx, "day", "Day")
addWorksheet(wb, "Daily"); writeData(wb, "Daily", dx, headerStyle = hs); freezePane(wb, "Daily", firstRow = TRUE); setColWidths(wb, "Daily", 1:4, 14)
yx <- d[order(match(currency, CUR), year, day), .(`Days with a rate` = .N, Average = round(mean(rate), 2), Lowest = min(rate), Highest = max(rate), `Last rate` = rate[.N], `Day of the last rate` = as.Date(day[.N])), by = .(Currency = currency, Year = year)]
mx <- merge(unique(mo[currency == "USD", .(Month = month, `Days with a rate` = days)]), dcast(mo, month ~ factor(currency, CUR), value.var = "median"), by.x = "Month", by.y = "month")
addWorksheet(wb, "Monthly median"); writeData(wb, "Monthly median", mx, headerStyle = hs); freezePane(wb, "Monthly median", firstRow = TRUE); setColWidths(wb, "Monthly median", 1:5, 17)
addWorksheet(wb, "By year"); writeData(wb, "By year", yx, headerStyle = hs); freezePane(wb, "By year", firstRow = TRUE); setColWidths(wb, "By year", 1:8, "auto")
source(file.path("R", "xlsx_save.R")); save_xlsx(wb, file.path(PUB, "rates.xlsx"), stamp = format(last))

writeLines(toJSON(list(built = format(Sys.Date()), first = format(first), last = format(last), days = nd), auto_unbox = TRUE), file.path(PUB, "meta.json"))

# ---------- page ----------
site <- file.path("site", "rates")
unlink(site, recursive = TRUE); dir.create(file.path(site, "data"), recursive = TRUE)
if (!file.copy(file.path("rates", "index.html"), file.path(site, "index.html"))) stop("rates/index.html is missing")
invisible(file.copy(list.files(PUB, full.names = TRUE), file.path(site, "data")))
message(paste(readLines(REPORT), collapse = "\n"))
message("Dram rates page written to site/rates/")
