# Quality checks before the page goes live.
#
# Runs after R/build.R. Compares the new build with the last build that was
# published (data/qc/last_good.json). If a "fail" check is found, the script
# stops with an error: the workflow then does not publish, keeps the live page
# as it is, and opens a GitHub issue with the report. "warn" checks are only
# reported. On the first run there is no last good build, so only the checks
# that need no history are made.
#
# Writes:
#   data/qc/new_summary.json   summary of this build (becomes last_good.json when published)
#   data/qc/report.md          the report, also shown in the GitHub run summary
#   data/qc/last_run.json      date and result of every run
#   site/data/qc.json          date and result, shown in the page footer

invisible(Sys.setlocale("LC_ALL", "C.UTF-8"))
suppressPackageStartupMessages({
  library(data.table)
  library(jsonlite)
})

RAW <- file.path("data", "raw")
OUT <- file.path("site", "data")
QC <- file.path("data", "qc")
dir.create(QC, showWarnings = FALSE, recursive = TRUE)

checks <- list()
add <- function(id, level, text) checks[[length(checks) + 1]] <<- list(id = id, level = level, text = text)
pct <- function(x) sprintf("%+.1f%%", 100 * x)
month_seq <- function(from, to) {
  k <- (as.integer(substr(from, 1, 4)) * 12 + as.integer(substr(from, 5, 6)) - 1):(as.integer(substr(to, 1, 4)) * 12 + as.integer(substr(to, 5, 6)) - 1)
  sprintf("%d%02d", k %/% 12, k %% 12 + 1)
}

old <- if (file.exists(file.path(QC, "last_good.json"))) fromJSON(file.path(QC, "last_good.json"), simplifyVector = FALSE) else NULL

# ---------- 1. Files of the page ----------
pj <- tryCatch(fromJSON(file.path(OUT, "products.json"), simplifyVector = FALSE), error = function(e) NULL)
parts <- tryCatch(fromJSON(file.path(OUT, "partners.json")), error = function(e) NULL)
if (is.null(pj) || is.null(parts)) {
  add("files", "fail", "products.json or partners.json is missing or cannot be read.")
} else {
  hs <- vapply(pj$products, function(p) p[[1]], "")
  miss <- hs[!file.exists(file.path(OUT, "p", paste0(hs, ".json")))]
  need <- c("site/index.html", "site/vendor/d3.min.js", "site/vendor/topojson-client.min.js", "site/vendor/countries-50m.json",
            file.path(OUT, "armenia_trade_prices.xlsx"), file.path(OUT, "armenia_trade_prices.csv"))
  gone <- need[!file.exists(need)]
  if (length(miss) || length(gone)) add("files", "fail", sprintf("Missing files: %d product files, %s.", length(miss), if (length(gone)) paste(gone, collapse = ", ") else "no page files"))
  else add("files", "pass", sprintf("All page files are there (%d product files).", length(hs)))
  # spot check: product files can be read and have rows
  bad <- 0
  for (h in head(sample(hs), 50)) {
    r <- tryCatch(fromJSON(file.path(OUT, "p", paste0(h, ".json")), simplifyVector = FALSE), error = function(e) NULL)
    if (is.null(r) || !length(r$f) || !all(vapply(r$f, function(f) length(f$r) > 0, TRUE))) bad <- bad + 1
  }
  add("product_files", if (bad) "fail" else "pass", sprintf("%d of 50 random product files are empty or broken.", bad))
}

# ---------- 2. Raw data ----------
df <- rbindlist(lapply(sort(list.files(RAW, pattern = "\\.csv\\.gz$", full.names = TRUE)), fread,
                       colClasses = c(period = "character", cmdCode = "character"), encoding = "UTF-8"), fill = TRUE)
for (c in c("primaryValue", "netWgt")) set(df, j = c, value = fifelse(is.na(df[[c]]), 0, as.numeric(df[[c]])))
df <- df[partnerCode > 0 & flowCode %in% c("X", "M")]
dup <- df[, .N, by = .(period, flowCode, partnerCode, cmdCode)][N > 1, .N]
add("duplicates", if (dup) "fail" else "pass", sprintf("%d duplicated rows (same month, flow, partner and product).", dup))
neg <- df[primaryValue < 0 | netWgt < 0, .N]
add("negative", if (neg) "fail" else "pass", sprintf("%d rows with negative value or weight.", neg))

first <- min(df$period); latest <- max(df$period)
tot <- df[, .(v = sum(primaryValue), kgshare = sum(primaryValue[netWgt > 0]) / sum(primaryValue)), by = .(period, flowCode)]
gaps <- setdiff(month_seq(first, latest), unique(tot$period))
add("gaps", if (length(gaps)) "warn" else "pass",
    if (length(gaps)) sprintf("Months missing in the UN data: %s.", paste(gaps, collapse = ", ")) else "No missing months.")

# a new or revised month that looks incomplete: total far below the 12 months before it
recent <- tail(sort(unique(tot$period)), 6)
low <- c()
for (p in recent) for (fl in c("X", "M")) {
  cur <- tot[period == p & flowCode == fl, v]
  prev <- tot[period < p & flowCode == fl][order(-as.integer(period))][1:12, v]
  if (length(cur) && length(na.omit(prev)) >= 6 && cur < 0.4 * median(prev, na.rm = TRUE)) low <- c(low, paste(p, fl))
}
add("incomplete_month", if (length(low)) "warn" else "pass",
    if (length(low)) sprintf("Month total below 40%% of the usual level, may be incomplete: %s.", paste(low, collapse = ", ")) else "Recent month totals look normal.")
wk <- tot[period == latest]
add("weight", if (any(wk$kgshare < 0.5)) "warn" else "pass",
    sprintf("Share of value with a weight in %s: exports %.0f%%, imports %.0f%%.", latest, 100 * wk[flowCode == "X", kgshare], 100 * wk[flowCode == "M", kgshare]))

fs <- Sys.getenv("FETCH_STATUS")
if (fs != "") add("download", if (fs %in% c("success", "skipped")) "pass" else "warn",
                  if (fs == "success") "The download from UN Comtrade worked." else if (fs == "skipped") "No download in this run (code change only)." else
                    "The download from UN Comtrade did not work this time (daily limit, key or UN server). The page keeps the data it has.")
age <- (as.integer(format(Sys.Date(), "%Y")) * 12 + as.integer(format(Sys.Date(), "%m"))) - (as.integer(substr(latest, 1, 4)) * 12 + as.integer(substr(latest, 5, 6)))
add("fresh", if (age > 5) "warn" else "pass", sprintf("Latest month %s is %d months old (Armenia usually reports with a 2-4 month delay).", latest, age))

# ---------- 3. Armenian names ----------
if (!is.null(pj)) {
  share <- mean(vapply(pj$products, function(p) !is.null(p[[3]]), TRUE))
  add("names", if (share < 0.9) "fail" else if (share < 0.95) "warn" else "pass", sprintf("%.1f%% of products have an Armenian name.", 100 * share))
}

# ---------- 4. Comparison files ----------
n_cmp <- length(list.files(file.path(OUT, "c"), pattern = "\\.json$"))

# ---------- 5. Summary of this build ----------
last12 <- tail(sort(unique(df$period)), 12)
top <- df[period %in% last12, .(v = sum(primaryValue), kg = sum(netWgt)), by = .(cmdCode, flowCode)][kg > 0][order(-v)][, head(.SD, 30), by = flowCode]
top[, p := v / kg]
summ <- list(
  built = format(Sys.Date()), first = first, latest = latest,
  n_products = if (is.null(pj)) 0 else length(pj$products), n_compare = n_cmp,
  months = setNames(lapply(split(tot, by = "period"), function(d) setNames(as.list(round(d$v)), d$flowCode)), unique(tot$period)),
  top = setNames(lapply(seq_len(nrow(top)), function(i) list(v = round(top$v[i]), p = top$p[i])), paste0(top$cmdCode, top$flowCode)))

# The day the trade data last changed (month totals in whole dollars), shown on the page instead of the day of the build.
source(file.path("R", "data_date.R"))
month_lines <- tot[order(period, flowCode), sprintf("%s %s %.0f", period, flowCode, round(v))]
updated <- data_date(file.path(QC, "data_date.json"), month_lines, write = FALSE)
f <- file.path(OUT, "products.json")
if (file.exists(f)) writeLines(sub('"updated":"[^"]*"', sprintf('"updated":"%s"', updated), readLines(f, encoding = "UTF-8", warn = FALSE)), f, useBytes = TRUE)

# ---------- 6. Compared with the last published build ----------
if (is.null(old)) {
  add("history", "pass", "First run: no earlier build to compare with. This build becomes the reference.")
} else {
  add("n_products", if (summ$n_products < 0.9 * old$n_products) "fail" else "pass",
      sprintf("Products: %d now, %d before.", summ$n_products, old$n_products))
  add("latest", if (latest < old$latest || first != old$first) "fail" else "pass",
      sprintf("Data from %s to %s (before: %s to %s).", first, latest, old$first, old$latest))
  add("n_compare", if (n_cmp < 0.9 * old$n_compare) "fail" else "pass",
      sprintf("Comparison files: %d now, %d before.", n_cmp, old$n_compare))
  # months that were published before: revisions are normal, big jumps are not
  big <- c(); mid <- c(); lost <- c()
  for (p in names(old$months)) for (fl in names(old$months[[p]])) {
    o <- old$months[[p]][[fl]]; n <- summ$months[[p]][[fl]]
    if (is.null(n)) { lost <- c(lost, paste(p, fl)); next }
    ch <- n / o - 1
    if (abs(ch) > 0.5) big <- c(big, sprintf("%s %s %s", p, fl, pct(ch))) else if (abs(ch) > 0.1) mid <- c(mid, sprintf("%s %s %s", p, fl, pct(ch)))
  }
  add("lost_months", if (length(lost)) "fail" else "pass",
      if (length(lost)) sprintf("Months that were on the page are gone: %s.", paste(lost, collapse = ", ")) else "No published month is gone.")
  add("revisions", if (length(big)) "fail" else if (length(mid)) "warn" else "pass",
      if (length(big)) sprintf("Month totals changed by more than 50%%: %s.", paste(big, collapse = ", "))
      else if (length(mid)) sprintf("Month totals revised by 10-50%% (normal UN revisions): %s.", paste(mid, collapse = ", "))
      else "Published months changed by less than 10%.")
  # prices of the largest products (last 12 months)
  jumps <- c(); wild <- 0
  for (k in names(summ$top)) {
    o <- old$top[[k]]; if (is.null(o)) next
    r <- summ$top[[k]]$p / o$p
    if (r > 2 || r < 0.5) jumps <- c(jumps, sprintf("%s %.2f → %.2f $/kg", k, o$p, summ$top[[k]]$p))
    if (r > 3 || r < 1 / 3) wild <- wild + 1
  }
  add("top_prices", if (wild > 5) "fail" else if (length(jumps)) "warn" else "pass",
      if (length(jumps)) sprintf("Price of a large product changed more than ×2: %s.", paste(jumps, collapse = "; "))
      else "Prices of the 60 largest products moved less than ×2.")
}

# ---------- 7. Report ----------
lv <- vapply(checks, function(x) x$level, "")
ok <- !any(lv == "fail")
icon <- c(pass = "✅", warn = "⚠️", fail = "❌")
md <- c(sprintf("## Quality check %s: %s", format(Sys.time(), "%Y-%m-%d %H:%M UTC", tz = "UTC"),
                if (ok) "passed, the page is published" else "FAILED, the page was not changed"),
        "", sprintf("%d passed, %d warnings, %d failed.", sum(lv == "pass"), sum(lv == "warn"), sum(lv == "fail")), "",
        "| | Check | Result |", "|---|---|---|",
        vapply(checks, function(x) sprintf("| %s | %s | %s |", icon[[x$level]], x$id, gsub("\\|", "/", x$text)), ""))
writeLines(md, file.path(QC, "report.md"))
if (nzchar(Sys.getenv("GITHUB_STEP_SUMMARY"))) cat(md, sep = "\n", file = Sys.getenv("GITHUB_STEP_SUMMARY"), append = TRUE)
cat(md, sep = "\n")

write_json(summ, file.path(QC, "new_summary.json"), auto_unbox = TRUE, digits = NA)
write_json(list(date = format(Sys.time(), "%Y-%m-%d %H:%M UTC", tz = "UTC"), passed = ok,
                n_pass = sum(lv == "pass"), n_warn = sum(lv == "warn"), n_fail = sum(lv == "fail")),
           file.path(QC, "last_run.json"), auto_unbox = TRUE, pretty = TRUE)
write_json(list(checked = format(Sys.Date()), passed = ok, n_checks = length(checks), n_warn = sum(lv == "warn"), latest = latest),
           file.path(OUT, "qc.json"), auto_unbox = TRUE)
if (!ok) quit(status = 1)
invisible(data_date(file.path(QC, "data_date.json"), month_lines))   # kept only when the checks pass
