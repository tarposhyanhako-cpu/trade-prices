# Productivity dataset: Armenia's series from Armstat (Statistical Committee of the Republic of Armenia).
# Reads  data/productivity/sources/armstat_statbank.json   (answers of the Armstat statbank API, statbank.armstat.am/api/v1/en/ArmStatBank/,
#                                                            saved with the tables, queries and download time)
# Writes data/productivity/sources/armstat.csv              one row per year and series, as published
#
# Tables used:
#   EF-NA-08A.px    GDP and GDP per capita, SNA 2008, 2012-2025: GDP in million drams and million US$, dram/US$ rate, population (thousands)
#   EF-NA-93A.px    the same, SNA 1993, 2000-2014
#   EF-NA-08AE03.px GDP volume index, previous year = 100, SNA 2008, 2013-2025
#   EF-NA-93AE03.px GDP volume index, previous year = 100, SNA 1993, 2001-2013
#   PS-eu-13-2024.px Employed persons, total, thousands, Labour Force Survey, 2008-2024
#   PS-eu-17-2024.px Average weekly hours actually worked, total, Labour Force Survey, 2008-2024
invisible(Sys.setlocale("LC_ALL", "C.UTF-8"))
suppressPackageStartupMessages({ library(data.table); library(jsonlite) })
S <- file.path("data", "productivity", "sources")
j <- fromJSON(file.path(S, "armstat_statbank.json"), simplifyVector = FALSE)
pick <- function(tab, label_regex) {
  t <- Filter(function(z) grepl(paste0("/", tab, "$"), z$table), j$tables)
  if (length(t) != 1) stop("Armstat table missing: ", tab)
  t <- t[[1]]; v <- t$metadata$variables; codes <- vapply(v, `[[`, "", "code")
  yi <- grep("year", codes, ignore.case = TRUE); oi <- setdiff(seq_along(codes), yi)
  txt <- function(i, code) unlist(v[[i]]$valueTexts)[match(code, unlist(v[[i]]$values))]
  d <- rbindlist(lapply(t$response$data, function(r) data.table(
    year = as.integer(sub("\\*", "", txt(yi, r$key[[yi]]))), item = txt(oi, r$key[[oi]]), value = as.numeric(r$values[[1]]))))
  d <- d[grepl(label_regex, item)]
  if (!nrow(d) || anyDuplicated(d$year)) stop("Armstat table ", tab, ": no single row matching ", label_regex)
  d[, .(year, value)]
}
out <- rbindlist(list(
  pick("EF-NA-08A.px", "^GDP, mil\\. drams")[, series := "gdp_amd_m_sna2008"],
  pick("EF-NA-08A.px", "^GDP, mil\\.USD")[, series := "gdp_usd_m_sna2008"],
  pick("EF-NA-08A.px", "dram/USD")[, series := "amd_per_usd"],
  pick("EF-NA-08A.px", "population")[, series := "pop_000_sna2008"],
  pick("EF-NA-93A.px", "^GDP, mln\\. drams")[, series := "gdp_amd_m_sna1993"],
  pick("EF-NA-93A.px", "^GDP, mil\\.USD")[, series := "gdp_usd_m_sna1993"],
  pick("EF-NA-93A.px", "dram/USD")[year < 2012][, series := "amd_per_usd"],
  pick("EF-NA-93A.px", "population")[, series := "pop_000_sna1993"],
  pick("EF-NA-08AE03.px", "^B\\.1\\*g")[, series := "gdp_volume_prev100_sna2008"],
  pick("EF-NA-93AE03.px", "^B\\.1\\*g")[, series := "gdp_volume_prev100_sna1993"],
  pick("PS-eu-13-2024.px", "^Employed Persons-Total$")[, series := "employed_000_lfs"],
  pick("PS-eu-17-2024.px", "^Average weekly hours actually worked - Total$")[, series := "weekly_hours_lfs"]))
setcolorder(out, c("series", "year", "value")); setorder(out, series, year)
fwrite(out, file.path(S, "armstat.csv"))
message(sprintf("Armstat: %d values saved (downloaded %s)", nrow(out), j$downloaded_utc))
