# Bank and exchange point rates of the dram, rebuilt from the copies of rate.am pages
# that the Internet Archive (web.archive.org) saved since 2009.
#
# 1. Asks the Archive which copies of the rate.am rate pages exist (home page, banks, exchange points,
#    in Armenian, English and Russian).
# 2. Keeps one copy per day and page type from RATES_FROM on, and downloads only copies not read before.
# 3. Reads the rates table. rate.am changed its design twice, so there are three readers:
#      2009-2011  table "list_tbl"   (bank, then buy and sell for each currency)
#      2012-2024  table "rb"         (bank, branches, time of the bank's last change, buy and sell
#                                     for the 4 currencies chosen in the column headers)
#      2024-      Next.js page       (rates sit in the page data as text, for cash, non-cash and card)
# 4. Saves every rate in data/rates/archive/rows/<year>.csv and the list of copies read in
#    data/rates/archive/snapshots.csv, so the next run starts where this one stopped.
#
# Settings (environment): RATES_MAX_MINUTES (default 300) stops the run in time to save;
# RATES_LIMIT (default 0 = no limit) reads at most this many new copies, for test runs;
# RATES_SAMPLE: day (default) or week, one copy per day or per week; RATES_FROM (default 2009-08-01): the first day read;
# RATES_LIST=1 only counts the days that have a copy;
# RATES_PAUSE (default 1.5) seconds between two downloads, to be polite to the Archive.
invisible(Sys.setlocale("LC_ALL", "C.UTF-8"))
suppressPackageStartupMessages({ library(httr2); library(jsonlite); library(data.table); library(xml2) })

OUT <- file.path("data", "rates", "archive")
dir.create(file.path(OUT, "rows"), recursive = TRUE, showWarnings = FALSE)
MAX_MIN <- as.numeric(Sys.getenv("RATES_MAX_MINUTES", "300"))
LIMIT <- as.integer(Sys.getenv("RATES_LIMIT", "0"))
PAUSE <- as.numeric(Sys.getenv("RATES_PAUSE", "1.5"))
T0 <- Sys.time()
UA <- "Mozilla/5.0 (compatible; exchange-rate-monitor/1.0)"
SAMPLE <- Sys.getenv("RATES_SAMPLE", "day")
FROM <- as.Date(Sys.getenv("RATES_FROM", "2009-08-01"))

# ---------- helpers ----------
# a rate of 0 means the bank does not trade that currency: kept as empty
num <- function(x) { x <- gsub("[^0-9.,-]", "", x); x <- gsub(",", ".", x); v <- suppressWarnings(as.numeric(x)); v[!is.na(v) & v <= 0] <- NA; v }
txt <- function(n) trimws(gsub("\\s+", " ", xml_text(n)))
yerevan <- function(ts) as.POSIXct(ts, format = "%Y%m%d%H%M%S", tz = "UTC")

get <- function(url, query = NULL, tries = 6) {
  req <- request(url) |> req_user_agent(UA) |> req_timeout(180) |>
    req_retry(max_tries = tries, is_transient = function(r) resp_status(r) %in% c(429, 500, 502, 503, 504),
              backoff = function(i) min(300, 15 * 2^(i - 1))) |> req_error(is_error = function(r) FALSE)
  if (length(query)) req <- req_url_query(req, !!!query, .multi = "explode")
  tryCatch(req_perform(req), error = function(e) NULL)
}

# ---------- readers ----------
or_na <- function(a) if (is.null(a) || !length(a)) NA else a
"%||%" <- function(a, b) if (is.null(a)) b else a
MON <- c("Հնվ" = 1, "Փտր" = 2, "Մրտ" = 3, "Ապր" = 4, "Մյս" = 5, "Մայ" = 5, "Հնս" = 6, "Հլս" = 7, "Օգս" = 8, "Սպտ" = 9,
         "Սեպ" = 9, "Հկտ" = 10, "Նյմ" = 11, "Նոյ" = 11, "Դկտ" = 12, "Դեկ" = 12,
         "jan" = 1, "feb" = 2, "mar" = 3, "apr" = 4, "may" = 5, "jun" = 6, "jul" = 7, "aug" = 8, "sep" = 9, "oct" = 10, "nov" = 11, "dec" = 12,
         "янв" = 1, "фев" = 2, "мар" = 3, "апр" = 4, "мая" = 5, "май" = 5, "июн" = 6, "июл" = 7, "авг" = 8, "сен" = 9, "окт" = 10, "ноя" = 11, "дек" = 12)
# "02 Հնս, 20:00" -> date, in the year of the copy (or the year before when the month is later than the copy's month)
upd_date <- function(s, snap) {
  out <- rep(as.Date(NA), length(s))
  for (i in seq_along(s)) {
    x <- s[i]; if (is.na(x) || !nzchar(x)) next
    d <- suppressWarnings(as.integer(sub("^\\s*([0-9]{1,2}).*", "\\1", x)))
    w <- tolower(sub("^\\s*[0-9]{1,2}\\s*([^ ,.0-9]+).*", "\\1", x))
    k <- which(startsWith(w, tolower(names(MON))) | startsWith(tolower(names(MON)), substr(w, 1, 3)))
    if (is.na(d) || !length(k)) next
    mo <- MON[[k[1]]]; y <- as.integer(format(snap, "%Y")); if (mo > as.integer(format(snap, "%m"))) y <- y - 1
    out[i] <- tryCatch(as.Date(sprintf("%d-%02d-%02d", y, mo, d)), error = function(e) NA)
  }
  out
}
cur <- function(x) {   # "1 USD" -> unit 1, code USD; "10 JPY" -> 10, JPY
  m <- regmatches(x, regexec("([0-9]+)\\s*([A-Z]{3})", x))[[1]]
  if (length(m)) list(unit = as.numeric(m[2]), code = sub("RUR", "RUB", m[3])) else NULL
}

# tables of 2009-2024: one row per bank, then buy and sell for each currency column
read_table <- function(tb, doc) {
  rows <- xml_find_all(tb, "./tr | ./tbody/tr | ./thead/tr")
  if (length(rows) < 3) return(NULL)
  head <- xml_find_all(rows[[1]], "./td | ./th")
  cc <- list()
  for (h in head) {
    sel <- xml_find_first(h, ".//select")
    lab <- if (!inherits(sel, "xml_missing")) {
      o <- xml_find_first(sel, ".//option[@selected]"); if (inherits(o, "xml_missing")) o <- xml_find_first(sel, ".//option"); txt(o)
    } else txt(h)
    if (grepl("^[0-9]+\\s*[A-Z]{3}$", lab) || !inherits(sel, "xml_missing")) { x <- cur(lab); if (!is.null(x)) cc[[length(cc) + 1]] <- x }
  }
  k <- length(cc); if (!k) return(NULL)
  out <- list()
  for (r in rows[-1]) {
    td <- xml_find_all(r, "./td"); n <- length(td)
    if (n < 2 * k + 2 || !grepl("^[0-9]+\\.?$", txt(td[[1]]))) next
    bank <- xml_find_first(r, "./td[contains(@class,'bank')]")
    name <- if (!inherits(bank, "xml_missing")) txt(bank) else txt(td[[2]])
    a <- xml_find_first(r, ".//a[contains(@href,'/bank/') or contains(@href,'/exchange-point')]")
    code <- if (!inherits(a, "xml_missing")) sub(".*/([^/?#]+)/?$", "\\1", xml_attr(a, "href")) else NA_character_
    dt <- xml_find_first(r, "./td[contains(@class,'date')]")
    vals <- vapply(td[(n - 2 * k + 1):n], txt, "")
    v <- num(vals)
    if (all(is.na(v))) next
    out[[length(out) + 1]] <- data.table(org = name, org_code = code, updated = if (inherits(dt, "xml_missing")) NA_character_ else txt(dt),
      currency = vapply(cc, function(z) z$code, ""), unit = vapply(cc, function(z) z$unit, 0),
      buy = v[seq(1, 2 * k, 2)], sell = v[seq(2, 2 * k, 2)])
  }
  rbindlist(out)
}
radio_type <- function(doc) {
  ids <- xml_attr(xml_find_all(doc, "//input[@type='radio'][@checked]"), "id")
  if (any(grepl("rdCr$", ids))) return("cross")
  if (any(grepl("rbNonCash$", ids))) return("non-cash")
  if (any(grepl("rbCardTransaction$", ids))) return("card")
  if (any(grepl("rbCash$", ids))) return("cash")
  NA_character_
}

# pages since 2024: Next.js keeps the data in self.__next_f.push([1,"..."]) pieces, as lines "id:json";
# a value "$1a" points to the line with id 1a
read_next <- function(html) {
  m <- regmatches(html, gregexpr('self\\.__next_f\\.push\\(\\[1,("(?:[^"\\\\]|\\\\.)*")\\]\\)', html, perl = TRUE))[[1]]
  if (!length(m)) return(NULL)
  s <- vapply(m, function(x) fromJSON(sub('^self\\.__next_f\\.push\\(\\[1,(.*)\\]\\)$', "\\1", x)), "", USE.NAMES = FALSE)
  lines <- strsplit(paste(s, collapse = ""), "\n", fixed = TRUE)[[1]]
  lines <- lines[grepl("^[0-9a-f]+:[\\[{]", lines)]
  id <- sub(":.*", "", lines)
  val <- lapply(sub("^[0-9a-f]+:", "", lines), function(x) tryCatch(fromJSON(x, simplifyVector = FALSE), error = function(e) NULL))
  names(val) <- id
  ref <- function(x, depth = 0) {
    if (depth > 8) return(x)
    if (is.character(x) && length(x) == 1 && grepl("^\\$[0-9a-f]+$", x)) { y <- val[[substring(x, 2)]]; return(if (is.null(y)) NULL else ref(y, depth + 1)) }
    if (is.list(x)) return(lapply(x, ref, depth = depth + 1))
    x
  }
  orgs <- list()
  for (v in val) if (is.list(v) && !is.null(v$code) && !is.null(v$name)) orgs[[v$code]] <- v
  out <- list()
  for (v in val) {
    if (!is.list(v) || is.null(names(v)) || !length(v)) next
    if (!all(vapply(v, function(z) is.character(z) && length(z) == 1 && grepl("^\\$[0-9a-f]+$", z), TRUE))) next
    for (code in names(v)) {
      o <- ref(v[[code]])
      if (!is.list(o) || is.null(o$rates) || is.null(o$lastUpdated)) next
      upd <- format(as.POSIXct(as.numeric(o$lastUpdated) / 1000, origin = "1970-01-01", tz = "Asia/Yerevan"), "%Y-%m-%d %H:%M")
      for (cc in names(o$rates)) {
        if (grepl("/", cc)) next
        x <- cur(paste(1, cc)); if (is.null(x)) next
        for (ty in names(o$rates[[cc]])) {
          z <- o$rates[[cc]][[ty]]
          out[[length(out) + 1]] <- data.table(org = if (!is.null(orgs[[code]])) orgs[[code]]$name else code, org_code = code,
            org_kind = if (!is.null(orgs[[code]]$organizationType)) orgs[[code]]$organizationType else NA_character_,
            updated = upd, currency = x$code, unit = 1,
            rate_type = switch(ty, CASH = "cash", CLEARING = "non-cash", CARD = , CARDTRANSACTION = "card", tolower(ty)),
            buy = num(or_na(z$buy)), sell = num(or_na(z$sell)))
        }
      }
    }
  }
  r <- rbindlist(out, fill = TRUE)
  if (nrow(r)) r[!is.na(buy) | !is.na(sell)] else NULL
}

read_copy <- function(raw, row) {
  html <- rawToChar(raw); Encoding(html) <- "UTF-8"
  if (!validUTF8(html)) html <- iconv(rawToChar(raw), "windows-1251", "UTF-8")
  if (grepl("self.__next_f.push", html, fixed = TRUE)) {
    r <- read_next(html); if (is.null(r) || !nrow(r)) return(list(layout = "next", rows = NULL))
    r[, kind := fifelse(!is.na(org_kind) & org_kind != "BANK", "exchange point", row$kind)][, org_kind := NULL]
    return(list(layout = "next", rows = r))
  }
  doc <- tryCatch(read_html(html), error = function(e) NULL)
  if (is.null(doc)) return(list(layout = "unreadable", rows = NULL))
  tb <- xml_find_first(doc, "//table[@id='rb' or contains(concat(' ',normalize-space(@class),' '),' rb ')]"); lay <- "rb"
  if (inherits(tb, "xml_missing")) { tb <- xml_find_first(doc, "//table[contains(concat(' ',normalize-space(@class),' '),' list_tbl ')]"); lay <- "list_tbl" }
  if (inherits(tb, "xml_missing")) return(list(layout = "no table", rows = NULL))
  ty <- radio_type(doc)
  if (identical(ty, "cross")) return(list(layout = lay, rows = NULL))
  r <- read_table(tb, doc)
  if (is.null(r) || !nrow(r)) return(list(layout = lay, rows = NULL))
  r[, rate_type := if (!is.na(row$url_type)) row$url_type else ty][, kind := row$kind]
  list(layout = lay, rows = r)
}

if (Sys.getenv("RATES_TEST") != "1") {
# ---------- 1. which copies exist ----------
LANGS <- c("am", "en", "ru", "hy")
EXACT <- c("rate.am", paste0("rate.am/", LANGS, "/"), paste0("rate.am/", LANGS))
PREFIX <- c(paste0("rate.am/", LANGS, "/armenian-dram-exchange-rates/banks"),
            paste0("rate.am/", LANGS, "/armenian-dram-exchange-rates/exchange-points"))

CDX_FAILED <- character()   # lists of copies the Archive did not give in this run
# a long list (prefix) is asked in one go; when the Archive times out, it is asked again one year at a time
cdx <- function(u, match, from = NULL, to = NULL) {
  q <- list(url = u, matchType = match, output = "json", fl = "timestamp,original,digest",
            filter = c("statuscode:200", "mimetype:text/html"), collapse = "digest")
  if (!is.null(from)) q <- c(q, list(from = from, to = to))
  t0 <- Sys.time()
  r <- get("https://web.archive.org/cdx/search/cdx", q, tries = 4)
  message(u, " ", from %||% "", ": ", if (is.null(r)) "no answer" else resp_status(r), ", ", round(as.numeric(difftime(Sys.time(), t0, units = "secs"))), " s")
  if (is.null(r) || resp_status(r) != 200) { message("CDX failed: ", u, " ", from %||% ""); CDX_FAILED <<- c(CDX_FAILED, trimws(paste(u, from %||% ""))); return(NULL) }
  j <- tryCatch(fromJSON(resp_body_string(r)), error = function(e) NULL)
  if (is.null(j) || !is.matrix(j) || nrow(j) < 2) return(NULL)
  data.table(ts = j[-1, 1], url = j[-1, 2], digest = j[-1, 3])
}
message("Asking the Archive which copies exist...")
YEARS <- 2009:as.integer(format(Sys.Date(), "%Y"))
by_prefix <- function(p) {
  r <- cdx(p, "prefix")
  if (is.null(r)) { CDX_FAILED <<- setdiff(CDX_FAILED, p); r <- rbindlist(lapply(YEARS, function(y) cdx(p, "prefix", y, y))) }   # only the years that fail as well count
  r
}
cands <- rbindlist(c(lapply(EXACT, cdx, match = "exact"), lapply(PREFIX, by_prefix)))
if (!nrow(cands)) stop("The Archive gave no list of copies (CDX). Nothing changed.")
cands <- unique(cands, by = c("ts", "url"))
path <- sub("^https?://(www\\.)?rate\\.am(:80)?", "", cands$url)
path <- sub("[?#].*$", "", path)
cands[, path := path]
cands <- cands[!grepl("\\.(png|gif|jpe?g|css|js|ico|ashx|axd)$|/images/|/cross|%0[AD]|/branches|/info|/map", path, ignore.case = TRUE)]
cands[, kind := fifelse(grepl("exchange-points", path), "exchange point", "bank")]
cands[, url_type := fcase(grepl("/non-cash", path), "non-cash", grepl("/card-transaction", path), "card",
                          grepl("/cash", path), "cash", default = NA_character_)]
m <- regmatches(cands$path, regexec("/(20[0-9]{2})/([0-9]{2})/([0-9]{2})/([0-9]{2})-([0-9]{2})", cands$path))
cands[, url_date := as.Date(vapply(m, function(x) if (length(x)) paste(x[2], x[3], x[4], sep = "-") else NA_character_, ""))]
cands[, snap_day := as.Date(format(yerevan(ts), tz = "Asia/Yerevan"))]
cands[, day := fifelse(is.na(url_date), snap_day, url_date)]
cands <- cands[day >= FROM]
if (!nrow(cands)) stop("The Archive gave no copies since ", FROM, ". Nothing changed.")
# One copy per day and page type (card pages are not used), or with RATES_SAMPLE=week one per week for banks and one for
# exchange points. Preferred copy in a week: a normal page (not rate.am's own view of a past date), then the cash page,
# then the home page, then non-cash, then card; then the latest one. Every rate keeps its own date and type.
cands[, hist := !is.na(url_date)]
cands[, pref := fifelse(hist, 10L, 0L) + fcase(url_type == "cash", 1L, is.na(url_type), 2L, url_type == "non-cash", 3L, default = 4L)]
if (SAMPLE == "day") {
  cands <- cands[is.na(url_type) | url_type != "card"]
  setorder(cands, day, kind, url_type, -ts)
  pick <- cands[, .SD[1], by = .(day, kind, url_type, hist)]
} else {
  cands[, week := format(day, "%G-%V")]
  setorder(cands, week, kind, pref, -ts)
  pick <- cands[, .SD[1], by = .(week, kind)]
}
message(nrow(cands), " copies found, ", nrow(pick), " kept (", SAMPLE, " sample), ",
        uniqueN(pick$day), " days from ", min(pick$day), " to ", max(pick$day))

SNAP <- file.path(OUT, "snapshots.csv")
if (Sys.getenv("RATES_LIST") == "1") {   # only says how many days have a copy, and stops
  print(dcast(pick[, .(days = uniqueN(day)), by = .(year = format(day, "%Y"), page = paste(kind, fifelse(is.na(url_type), "", url_type)))], year ~ page, value.var = "days"))
  print(pick[, .(any = uniqueN(day), both = length(intersect(day[kind == "bank"], day[kind == "exchange point"]))), by = .(year = format(day, "%Y"))])
  quit(status = 0)
}
done <- if (file.exists(SNAP)) fread(SNAP, colClasses = list(character = "ts")) else
  data.table(ts = character(), url = character(), status = character(), layout = character(), rows = integer(), read_at = character())
todo <- pick[!done[status %in% c("ok", "empty")], on = .(ts, url)]
todo[, first := is.na(url_type) | url_type != "cash"]; setorder(todo, first, ts)   # cash pages first: a run stopped by the clock then loses the least
if (LIMIT > 0 && nrow(todo) > LIMIT) todo <- todo[unique(round(seq(1, nrow(todo), length.out = LIMIT)))]
message(nrow(todo), " copies to read in this run")

# ---------- 4. save (also every 100 copies, so a stopped run loses little) ----------
COLS <- c("rate_day", "snap_day", "snap_ts", "kind", "org", "org_code", "rate_type", "currency", "unit", "buy", "sell", "updated", "layout", "url")
save_all <- function(new_rows, log) {
  if (length(new_rows)) {
    nr <- rbindlist(new_rows, fill = TRUE)[, ..COLS]
    for (y in sort(unique(format(nr$rate_day, "%Y")))) {
      f <- file.path(OUT, "rows", paste0(y, ".csv"))
      old <- if (file.exists(f)) fread(f, colClasses = list(character = c("snap_ts", "org_code", "updated")), encoding = "UTF-8") else NULL
      if (!is.null(old)) old[, c("rate_day", "snap_day") := list(as.Date(rate_day), as.Date(snap_day))]
      all <- unique(rbind(old, nr[format(rate_day, "%Y") == y], fill = TRUE), by = c("snap_ts", "url", "org", "rate_type", "currency"))
      setorder(all, rate_day, kind, rate_type, org, currency)
      fwrite(all, f)
    }
  }
  if (length(log)) {
    done <<- rbind(done[!rbindlist(log), on = .(ts, url)], rbindlist(log), fill = TRUE)
    setorder(done, ts); fwrite(done, SNAP)
  }
}

# ---------- 3. read the new copies ----------
new_rows <- list(); log <- list()
for (i in seq_len(nrow(todo))) {
  if (as.numeric(difftime(Sys.time(), T0, units = "mins")) > MAX_MIN) { message("Time limit reached, the rest next run"); break }
  row <- todo[i]
  r <- get(sprintf("https://web.archive.org/web/%sid_/%s", row$ts, row$url))
  st <- "error"; lay <- NA_character_; n <- 0L
  if (!is.null(r) && resp_status(r) == 200) {
    res <- tryCatch(read_copy(resp_body_raw(r), row), error = function(e) { message("  read error ", row$ts, ": ", conditionMessage(e)); NULL })
    if (!is.null(res)) {
      lay <- res$layout
      if (!is.null(res$rows) && nrow(res$rows)) {
        snap <- yerevan(row$ts)
        x <- res$rows
        x[, c("snap_ts", "url", "layout", "snap_day", "rate_day") := list(row$ts, row$url, lay, row$snap_day, if (!is.na(row$url_date)) row$url_date else
                   if (lay == "next") as.Date(substr(updated, 1, 10)) else upd_date(updated, as.Date(format(snap, tz = "Asia/Yerevan"))))]
        x[is.na(rate_day), rate_day := snap_day]
        new_rows[[length(new_rows) + 1]] <- x; st <- "ok"; n <- nrow(x)
      } else st <- if (lay %in% c("no table", "unreadable")) lay else "empty"
    }
  }
  log[[length(log) + 1]] <- data.table(ts = row$ts, url = row$url, status = st, layout = lay, rows = n, read_at = format(Sys.time(), "%Y-%m-%d %H:%M"))
  if (i %% 25 == 0) message(i, "/", nrow(todo), "  ", row$ts, "  ", st, " ", lay, " ", n, " rows")
  if (i %% 100 == 0) { save_all(new_rows, log); new_rows <- list(); log <- list() }
  Sys.sleep(PAUSE)
}

save_all(new_rows, log)

# coverage: days with rates, by month and page type
fs <- list.files(file.path(OUT, "rows"), "\\.csv$", full.names = TRUE)
if (length(fs)) {
  a <- rbindlist(lapply(fs, fread, select = c("rate_day", "kind", "rate_type", "org", "currency"), encoding = "UTF-8"))
  a[, month := substr(rate_day, 1, 7)]
  cov <- a[, .(days = uniqueN(rate_day), organisations = uniqueN(org), currencies = uniqueN(currency), rates = .N), by = .(month, kind, rate_type)]
  setorder(cov, month, kind, rate_type); fwrite(cov, file.path(OUT, "coverage.csv"))
  st <- done[, .N, by = .(status, layout)]
  writeLines(c("# rate.am rates from the Internet Archive", "",
    sprintf("Copies found since %s: %d. Kept (one per %s and page type): %d. Read so far, all years: %d (ok %d, empty %d, error %d).",
            format(FROM), nrow(cands), SAMPLE, nrow(pick), nrow(done), sum(done$status == "ok"), sum(done$status == "empty"), sum(done$status == "error")),
    sprintf("Days with rates: %d, from %s to %s. Months with at least one day: %d.", uniqueN(a$rate_day), min(a$rate_day), max(a$rate_day), uniqueN(a$month)),
    "", "Copies read, by result and page design:", paste0("- ", st$status, ", ", st$layout, ": ", st$N)),
    file.path(OUT, "report.md"))
}
# What the owner should know (the workflow opens a GitHub issue when this file is not empty): lists of copies that failed,
# and banks or exchange points without a new day for more than 45 days.
warn <- if (length(CDX_FAILED)) sprintf("The Internet Archive did not give the list of copies for: %s.", paste(unique(CDX_FAILED), collapse = ", ")) else character()
if (length(fs)) {
  ends <- a[, .(last = max(as.Date(rate_day))), by = kind][as.numeric(Sys.Date() - last) > 45]
  if (nrow(ends)) warn <- c(warn, sprintf("No new %s rates since %s.", ends$kind, format(ends$last)))
}
writeLines(warn, file.path(OUT, "warnings.txt"))
if (length(warn)) message(paste(c("WARNINGS", warn), collapse = "\n"))
message("Done in ", round(as.numeric(difftime(Sys.time(), T0, units = "mins")), 1), " minutes")
}
