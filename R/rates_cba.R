# Official dram rates of the Central Bank of Armenia (CBA) for every day that has bank or exchange point rates
# in data/rates/archive/rows/ and data/rates/live/, so the rates page can show the official rate next to the market rates.
# Saved in data/rates/cba.csv (asked_day, rate_day, currency, amount, rate). Only days not saved before are asked.
# The CBA service helpers are in R/cba_fx.R. A day without a CBA rate (weekend, holiday)
# takes the rate of the closest earlier day, and rate_day says which day that was.
#
# Settings (environment): RATES_CBA_MAX_MINUTES (default 60); RATES_CBA_PAUSE (default 0.5) seconds between calls.
invisible(Sys.setlocale("LC_ALL", "C.UTF-8"))
suppressPackageStartupMessages(library(data.table))
source(file.path("R", "cba_fx.R"))

KEEP <- c("USD", "EUR", "RUB", "GEL", "GBP")
OUT <- file.path("data", "rates", "cba.csv")
MAX_MIN <- as.numeric(Sys.getenv("RATES_CBA_MAX_MINUTES", "60"))
PAUSE <- as.numeric(Sys.getenv("RATES_CBA_PAUSE", "0.5"))
T0 <- Sys.time()

fs <- list.files(file.path("data", "rates", c("archive/rows", "live")), pattern = "\\.csv$", full.names = TRUE)
if (!length(fs)) { message("No rate.am rows yet: nothing to ask the CBA."); quit(status = 0) }
days <- sort(unique(as.IDate(unlist(lapply(fs, function(f) fread(f, select = "rate_day", encoding = "UTF-8")$rate_day)))))

old <- if (file.exists(OUT)) fread(OUT, colClasses = list(character = c("asked_day", "rate_day", "currency"))) else
  data.table(asked_day = character(), rate_day = character(), currency = character(), amount = numeric(), rate = numeric())
todo <- setdiff(format(days), old$asked_day)
message(length(days), " days with market rates; ", length(todo), " not yet asked from the CBA.")

new <- list(); failed <- 0L
for (d in todo) {
  if (as.numeric(difftime(Sys.time(), T0, units = "mins")) > MAX_MIN) { message("Time limit reached; the next run continues."); break }
  r <- NULL
  for (k in 0:7) {   # the closest earlier day with rates
    r <- tryCatch(cba_rates(format(as.IDate(d) - k)), error = function(e) NULL)
    if (!is.null(r) && nrow(r[iso == "USD"])) break
    r <- NULL
  }
  if (is.null(r)) { failed <- failed + 1L; next }
  r <- r[iso %in% KEEP]
  new[[length(new) + 1]] <- data.table(asked_day = d, rate_day = r$date, currency = r$iso, amount = r$amount, rate = r$rate)
  Sys.sleep(PAUSE)
}
all <- unique(rbind(old, rbindlist(new)), by = c("asked_day", "currency"))
setorder(all, asked_day, currency)
dir.create(dirname(OUT), recursive = TRUE, showWarnings = FALSE)
fwrite(all, OUT)
message("CBA rates saved for ", uniqueN(all$asked_day), " days (", length(new), " new; ", failed, " days without an answer).")
