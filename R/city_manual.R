# City prices, hand-entry route: read the table the assistant filled in from the Numbeo pages
# (data/city/manual/<YYYY-MM>.xlsx, made from template.xlsx) and save it in the same form as
# R/city_fetch.R, so R/city_build.R can check it and publish it.
#
# Writes data/city/cities.csv, data/city/raw/<YYYY-MM>.csv.gz (euros), data/city/fx/<YYYY-MM>.csv (CBA rates).
# Stops with a clear message, and changes nothing, if the table has a cell that is not a number.

invisible(Sys.setlocale("LC_ALL", "C.UTF-8"))
suppressPackageStartupMessages({
  library(openxlsx)
  library(jsonlite)
  library(data.table)
})
DIR <- file.path("data", "city"); MAN <- file.path(DIR, "manual")
files <- list.files(MAN, pattern = "\\.xlsx$", ignore.case = TRUE, full.names = TRUE)
files <- files[!grepl("^template\\.xlsx$", basename(files), ignore.case = TRUE) & !startsWith(basename(files), "~$")]
if (!length(files)) { message("No filled city price table yet."); quit(status = 0) }
bad <- files[!grepl("\\d{4}-\\d{2}", basename(files))]
if (length(bad)) stop("The file name must have the month, like 2026-12.xlsx: ", paste(basename(bad), collapse = ", "))
mon <- sub("^.*?(\\d{4}-\\d{2}).*$", "\\1", basename(files))
month <- max(mon); f <- files[mon == month]
if (length(f) > 1) stop("Two files for ", month, ": ", paste(basename(f), collapse = ", "), ". Keep only one.")

cfg <- fromJSON(file.path(DIR, "config.json"), simplifyDataFrame = TRUE)
cities <- as.data.table(fromJSON(file.path(MAN, "cities.json"), simplifyDataFrame = TRUE))
x <- read.xlsx(f, sheet = "Prices", colNames = FALSE, skipEmptyRows = FALSE, skipEmptyCols = FALSE)
x <- as.data.table(lapply(x, as.character))
head <- unlist(x[1]); ids <- x[[1]][-(1:2)]
keep <- !is.na(ids) & ids != ""
ids <- ids[keep]; labels <- x[[3]][-(1:2)][keep]
unknown <- setdiff(ids, cfg$items$id)
if (length(unknown)) stop("Rows not known in the config: ", paste(unknown, collapse = ", "), ". Use a fresh copy of template.xlsx.")

num <- function(v) {
  v <- gsub("&#\\d+;|&[a-z]+;|EUR|[\\s\u00a0\u20ac']", "", v, perl = TRUE, ignore.case = TRUE)
  v[v == ""] <- NA
  both <- grepl(",", v) & grepl("\\.", v)
  v[both] <- ifelse(regexpr(",", v[both]) < regexpr("\\.", v[both]), gsub(",", "", v[both]), gsub(",", ".", gsub("\\.", "", v[both])))
  only <- !both & grepl(",", v)
  v[only] <- ifelse(grepl(",\\d{3}$", v[only]) & !grepl(",\\d{1,2}$", v[only]), gsub(",", "", v[only]), sub(",", ".", v[only]))
  suppressWarnings(as.numeric(v))
}
rows <- list(); errs <- character()
for (j in seq_along(head)[-(1:3)]) {
  cn <- head[j]; if (is.na(cn) || cn == "") next
  cid <- cities[city == cn, id]
  if (!length(cid)) { errs <- c(errs, sprintf("Column %s: city not in the list", cn)); next }
  raw <- x[[j]][-(1:2)][keep]; v <- num(raw)
  wrong <- which(!is.na(raw) & trimws(raw) != "" & (is.na(v) | v <= 0))
  if (length(wrong)) errs <- c(errs, sprintf("%s, %s: '%s' is not a price", cn, labels[wrong], raw[wrong]))
  ok <- !is.na(v) & v > 0
  if (any(ok)) rows[[cn]] <- data.table(city_id = cid, currency = "EUR", item_id = ids[ok], item_name = labels[ok],
                                        price = round(v[ok], 2), points = NA_integer_, source = "manual")
}
if (length(errs)) stop("Please fix the table ", basename(f), ":\n", paste(errs, collapse = "\n"))
d <- rbindlist(rows)
if (!nrow(d)) stop("The table ", basename(f), " has no prices.")

dir.create(file.path(DIR, "raw"), showWarnings = FALSE); dir.create(file.path(DIR, "fx"), showWarnings = FALSE)
fwrite(cities[, .(city_id = id, city, country, lat, lon)], file.path(DIR, "cities.csv"))
fwrite(d, file.path(DIR, "raw", paste0(month, ".csv.gz")))
message(sprintf("Read %s: %d prices for %d cities", basename(f), nrow(d), uniqueN(d$city_id)))

# Euro rate of the Central Bank of Armenia on the 28th of that month (or today, if earlier). Kept once saved.
fxf <- file.path(DIR, "fx", paste0(month, ".csv"))
if (!file.exists(fxf)) {
  source(file.path("R", "city_fx.R"))
  day <- min(Sys.Date(), as.Date(paste0(month, "-28")))
  fx <- if (nzchar(Sys.getenv("CITY_FX_TEST"))) data.table(iso = "EUR", amount = 1, rate = as.numeric(Sys.getenv("CITY_FX_TEST")), date = format(day), source = "test") else cba_fx(day)
  if (is.null(fx) || !nrow(fx[iso == "EUR"])) stop("No euro rate from the Central Bank of Armenia")
  fwrite(fx, fxf)
}
fx <- fread(fxf); message(sprintf("CBA rate: 1 EUR = %.2f AMD (%s)", fx[iso == "EUR", rate / amount], fx$date[1]))
