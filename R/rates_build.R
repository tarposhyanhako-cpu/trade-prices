# Dram rates page: monthly buy and sell rates of the dram at banks and exchange points, built from the rate.am
# copies that R/rates_archive.R read from the Internet Archive, next to the official rate of the Central Bank (R/rates_cba.R).
#
# Series (rate.am shows several tables; only these three are long enough to follow over time):
#   bank_cash     banks, cash rates                          (rate.am "cash", 2011 onwards)
#   bank_noncash  banks, non-cash rates                      (rate.am "non-cash", 2009 onwards)
#   point_cash    exchange points, cash rates                (rate.am "cash" until 2024, then "retail", the rate for people)
# Copies where the page did not say whether the rates were cash or non-cash (2009-2014) are kept in the archive files
# but left out of the series. Exchange point "corporate" rates (2024 onwards) and bank card rates are left out too.
#
# One day:   for each series and currency, the median buy and sell rate across organisations (at least 3), after
#            dropping a rate more than 10% away from that day's median (an old or mistyped rate) and a sell rate below buy.
# One month: the average of the days of that month that have a copy. The number of days is shown with every month.
# CBA:       the average official rate on the same days, so the market and official rates compare like with like.
#
# Writes data/rates/published/ (rates.json for the page, months.csv, days.csv, rates.xlsx, meta) and data/rates/report.md,
# only when no check fails; then copies the page and data into site/rates/.
invisible(Sys.setlocale("LC_ALL", "C.UTF-8"))
suppressPackageStartupMessages({ library(data.table); library(jsonlite); library(openxlsx) })

IN <- file.path("data", "rates", "archive", "rows")
PUB <- file.path("data", "rates", "published")
REPORT <- file.path("data", "rates", "report.md")
CUR <- c("USD", "EUR", "RUB", "GEL", "GBP")
SERIES <- c("bank_cash", "bank_noncash", "point_cash")
MIN_ORGS <- 3L
MIN_MONTHS <- 24L

fs <- list.files(IN, pattern = "\\.csv$", full.names = TRUE)
if (!length(fs)) { message("Dram rates: no archive rows yet, page not built."); quit(status = 0) }
a <- rbindlist(lapply(fs, fread, encoding = "UTF-8", colClasses = list(character = c("rate_type", "org", "org_code"))), fill = TRUE)
a[is.na(rate_type), rate_type := ""]
a[, series := fcase(kind == "bank" & rate_type == "cash", "bank_cash",
                    kind == "bank" & rate_type == "non-cash", "bank_noncash",
                    kind == "exchange point" & rate_type %in% c("cash", "retail"), "point_cash", default = NA_character_)]
n_rows <- nrow(a); n_copies <- uniqueN(a$snap_ts)
a <- a[!is.na(series) & currency %in% CUR & !is.na(buy) & !is.na(sell) & buy > 0 & sell > 0 & sell >= buy]
a[, `:=`(buy = buy / unit, sell = sell / unit, day = as.IDate(rate_day))]
a <- unique(a, by = c("day", "series", "currency", "org_code"))   # one rate per organisation and day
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
add("series", all(c("bank_cash|USD", "bank_noncash|USD", "point_cash|USD") %in% keep[, paste(series, currency, sep = "|")]),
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
late <- ends[as.numeric(Sys.Date() - as.Date(last)) > 45]
add("fresh", !nrow(late), sprintf("Latest day with rates: %s.%s", paste(ends[, sprintf("%s %s", series, format(last))], collapse = ", "),
    if (nrow(late)) sprintf(" Older than 45 days: %s.", paste(late$series, collapse = ", ")) else ""), warn = TRUE)
# the day the newest copies were read: the pages show it instead of the day of the build
snap <- fread(file.path("data", "rates", "archive", "snapshots.csv"), colClasses = list(character = c("ts", "read_at")))
updated <- substr(max(snap[status == "ok", read_at]), 1, 10)
RATE_SRC <- "rate.am, copies in the Internet Archive; column cba: Central Bank of Armenia"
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
fwrite(d[, .(day, series, currency, organisations = orgs, buy, sell, best_buy, best_sell, cba = r2(cba), source = RATE_SRC)], file.path(PUB, "days.csv"))

# English names for the English page: the newest name the organisation has on rate.am's English pages
# (a name without Armenian or Russian letters); otherwise its Armenian or Russian name written in Latin letters.
translit <- function(x) {
  x <- gsub("\u0548\u0582", "u", x); x <- gsub("\u0578\u0582", "u", x); x <- gsub("\u0587", "ev", x)
  hy <- c("\u0531"="A","\u0532"="B","\u0533"="G","\u0534"="D","\u0535"="E","\u0536"="Z","\u0537"="E","\u0538"="Y","\u0539"="T","\u053A"="Zh",
          "\u053B"="I","\u053C"="L","\u053D"="Kh","\u053E"="Ts","\u053F"="K","\u0540"="H","\u0541"="Dz","\u0542"="Gh","\u0543"="Ch","\u0544"="M",
          "\u0545"="Y","\u0546"="N","\u0547"="Sh","\u0548"="O","\u0549"="Ch","\u054A"="P","\u054B"="J","\u054C"="R","\u054D"="S","\u054E"="V",
          "\u054F"="T","\u0550"="R","\u0551"="Ts","\u0552"="V","\u0553"="P","\u0554"="Q","\u0555"="O","\u0556"="F",
          "\u0410"="A","\u0411"="B","\u0412"="V","\u0413"="G","\u0414"="D","\u0415"="E","\u0401"="Yo","\u0416"="Zh","\u0417"="Z","\u0418"="I",
          "\u0419"="Y","\u041A"="K","\u041B"="L","\u041C"="M","\u041D"="N","\u041E"="O","\u041F"="P","\u0420"="R","\u0421"="S","\u0422"="T",
          "\u0423"="U","\u0424"="F","\u0425"="Kh","\u0426"="Ts","\u0427"="Ch","\u0428"="Sh","\u0429"="Shch","\u042A"="","\u042B"="Y","\u042C"="",
          "\u042D"="E","\u042E"="Yu","\u042F"="Ya")
  low <- setNames(tolower(hy), tolower(names(hy)))
  low[c("\u0581")] <- "ts"   # lower-case forms not covered by tolower() in every locale
  map <- c(hy, low)
  vapply(strsplit(x, ""), function(ch) paste0(ifelse(ch %in% names(map), map[ch], ch), collapse = ""), "")
}
latin <- function(x) !grepl("[\u0531-\u0587\u0400-\u04FF]", x, perl = TRUE)
clean <- function(x) trimws(gsub('"+', '"', gsub("\\s+", " ", x)))
nm <- unique(a[, .(org_code, org = clean(org), day)])[order(-day)]
en_names <- nm[latin(org), .(en = org[1]), by = org_code]
name_en <- function(code, org) {
  e <- en_names$en[match(code, en_names$org_code)]
  ifelse(is.na(e), clean(translit(clean(org))), e)
}

# the latest day of each series: every organisation's rates, as rate.am showed them
latest <- lapply(SERIES, function(s) {
  x <- a[series == s]
  if (!nrow(x)) return(NULL)
  ld <- max(d[series == s]$day)
  x <- x[day == ld]
  w <- dcast(x, org + org_code ~ currency, value.var = c("buy", "sell"))
  list(day = format(ld), en = name_en(w$org_code, w$org), cba = lapply(split(d[series == s & day == ld]$cba, d[series == s & day == ld]$currency), function(v) if (is.na(v)) NULL else round(v, 3)),
       rows = lapply(seq_len(nrow(w)), function(i) c(list(w$org[i]), lapply(CUR, function(cc) {
         b <- w[[paste0("buy_", cc)]][i]; sl <- w[[paste0("sell_", cc)]][i]
         if (is.null(b) || is.na(b)) NULL else c(b, sl) }))))
})
names(latest) <- SERIES

out <- list(built = format(Sys.Date()), updated = updated, first = format(min(d$day)), last = format(last), days = nd, copies = n_copies,
            cur = CUR, series = SERIES, cba = any(!is.na(m$cba)),
            m = lapply(split(m, paste(m$series, m$currency, sep = "|")),
                       function(x) lapply(seq_len(nrow(x)), function(i) list(x$month[i], round(x$buy[i], 3), round(x$sell[i], 3),
                                                                              x$days[i], x$orgs[i], if (is.na(x$cba[i])) NULL else round(x$cba[i], 3)))),
            latest = latest)
writeLines(toJSON(out, auto_unbox = TRUE, null = "null", digits = NA), file.path(PUB, "rates.json"), useBytes = TRUE)

# Excel
lab <- c(bank_cash = "Banks, cash", bank_noncash = "Banks, non-cash", point_cash = "Exchange points, cash")
wb <- createWorkbook()
hs <- createStyle(textDecoration = "bold", border = "bottom")
readme <- c("Dram Strength Monitor: exchange rates at banks and exchange points in Armenia",
            sprintf("Days with rates: %d, from %s to %s. Built %s.", nd, format(min(d$day)), format(last), format(Sys.Date())),
            "",
            "Source: rate.am pages saved by the Internet Archive (web.archive.org), about one copy a week for banks and one for exchange points.",
            "Official rate: Central Bank of Armenia (api.cba.am), on the same days.",
            "",
            "Day: median buy and sell rate across organisations (at least 3), in drams for one unit of the currency.",
            "A rate more than 10% away from the day's median, or a sell rate below the buy rate, is left out.",
            "Month: average of the days of that month that have a copy. 'days' says how many.",
            "Spread: sell minus buy; spread % = spread / average of buy and sell.",
            "Series: Banks, cash (2011 on); Banks, non-cash (2009 on); Exchange points, cash ('cash' until 2024, then 'retail').",
            "Copies that do not say whether rates are cash or non-cash (2009-2014) are left out.",
            "Months without a copy are missing, not filled in.")
addWorksheet(wb, "Read me"); writeData(wb, "Read me", data.frame(x = readme), colNames = FALSE); setColWidths(wb, "Read me", 1, 120)
mx <- m[, .(Month = month, Series = lab[series], Currency = currency, `Days with a copy` = days, `Organisations (most on a day)` = orgs,
            Buy = round(buy, 2), Sell = round(sell, 2), Spread = round(spread, 2), `Spread %` = round(spread_pct, 2), `CBA rate` = round(cba, 2))]
addWorksheet(wb, "Monthly"); writeData(wb, "Monthly", mx, headerStyle = hs); freezePane(wb, "Monthly", firstRow = TRUE); setColWidths(wb, "Monthly", 1:10, "auto")
dx <- d[, .(Day = as.Date(day), Series = lab[series], Currency = currency, Organisations = orgs, `Buy, median` = buy, `Sell, median` = sell,
            `Best buy` = best_buy, `Best sell` = best_sell, `CBA rate` = round(cba, 4))]
addWorksheet(wb, "Daily"); writeData(wb, "Daily", dx, headerStyle = hs); freezePane(wb, "Daily", firstRow = TRUE); setColWidths(wb, "Daily", 1:9, "auto")
lt <- rbindlist(lapply(SERIES, function(s) { ld <- max(d[series == s]$day); a[series == s & day == ld, .(Day = as.Date(day), Series = lab[s], Organisation = org, Currency = currency, Buy = buy, Sell = sell)] }))
addWorksheet(wb, "Latest day"); writeData(wb, "Latest day", lt, headerStyle = hs); freezePane(wb, "Latest day", firstRow = TRUE); setColWidths(wb, "Latest day", 1:6, "auto")
source(file.path("R", "xlsx_save.R")); save_xlsx(wb, file.path(PUB, "rates.xlsx"), stamp = format(last))

writeLines(toJSON(list(built = format(Sys.Date()), updated = updated, first = format(min(d$day)), last = format(last), days = nd), auto_unbox = TRUE), file.path(PUB, "meta.json"))

# ---------- page ----------
site <- file.path("site", "rates")
unlink(site, recursive = TRUE); dir.create(file.path(site, "data"), recursive = TRUE)
if (!file.copy(file.path("rates", "index.html"), file.path(site, "index.html"))) stop("rates/index.html is missing")
invisible(file.copy(list.files(PUB, full.names = TRUE), file.path(site, "data")))
message(paste(readLines(REPORT), collapse = "\n"))
message("Dram rates page written to site/rates/")
