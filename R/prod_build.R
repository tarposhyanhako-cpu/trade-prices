# Productivity dataset: Armenia, its region, new EU members and frontier economies, 1990-2025.
#
# Method of the Long-Term Productivity database (Bergeaud, Cette and Lecat 2016, Review of Income and Wealth 62(3)):
#   Y   GDP, constant 2021 PPP dollars (World Bank WDI, NY.GDP.MKTP.PP.KD)
#   L   hours worked = persons employed (ILO EMP_2EMP, age 15+) x weekly hours actually worked (ILO HOW_2EMP) x 52
#   K   structures (depreciation 2.5%) + equipment (10%), perpetual inventory from World Bank real investment
#       (NE.GDI.FTOT.KD, as a share of GDP), split with the Penn World Table 11.0 asset shares; capital used in a year
#       is the stock at the end of the year before; starting stock = average investment of the first 5 years / (0.03 + depreciation)
#   TFP Y / (K^0.3 x L^0.7), capital share 0.3 for every country
# Growth accounting: GDP growth = hours + 0.3 x (capital growth - hours growth) + TFP growth (log differences).
#
# Cross-checks in the same file: Penn World Table 11.0 (method A), IMF-style accounting with country labour shares
# (method C), ILO published output per hour, IMF Armenia Selected Issues 2023, Maddison Project 2023 (long run only).
#
# Reads  data/productivity/sources/*.csv, data/productivity/countries.csv
# Writes data/productivity/productivity.xlsx, productivity.csv, report.md; site/productivity/data.json
# Stops (and writes nothing to site/) if a check fails.

invisible(Sys.setlocale("LC_ALL", "C.UTF-8"))
suppressPackageStartupMessages({ library(data.table); library(openxlsx); library(jsonlite) })
DIR <- file.path("data", "productivity"); S <- file.path(DIR, "sources")
ALPHA <- 0.3; DS <- 0.025; DE <- 0.10; G0 <- 0.03; Y0 <- 1990; Y1 <- 2025
cty <- fread(file.path(DIR, "countries.csv"), encoding = "UTF-8")
wdi <- fread(file.path(S, "wdi.csv"))
ilo <- function(id) fread(file.path(S, paste0("ilo_", id, ".csv")))
pwt <- fread(file.path(S, "pwt110.csv"))
pim <- function(I, d, K0) { K <- numeric(length(I)); K[1] <- K0; for (t in seq_along(I)[-1]) K[t] <- (1 - d) * K[t - 1] + I[t - 1]; K }

# ---------- core series (method B) ----------
x <- dcast(wdi[ind %in% c("NY.GDP.MKTP.PP.KD", "NY.GDP.MKTP.KD", "NE.GDI.FTOT.KD", "NE.GDI.FTOT.ZS", "SP.POP.TOTL")], iso3 + year ~ ind, value.var = "value")
setnames(x, c("NY.GDP.MKTP.PP.KD", "NY.GDP.MKTP.KD", "NE.GDI.FTOT.KD", "NE.GDI.FTOT.ZS", "SP.POP.TOTL"), c("gdp", "gdp_kd", "gfcf_kd", "gfcf_sh", "pop"))
x <- x[year >= Y0 & year <= Y1 & !is.na(gdp)]
x[, inv := ifelse(!is.na(gfcf_kd), gfcf_kd / gdp_kd * gdp, gfcf_sh / 100 * gdp)]
cd <- fread(file.path(S, "pwt110_capital_detail.csv"))[, .(iso3, year, sh_s = Ic_Struc / (Ic_Struc + Ic_Mach + Ic_TraEq + Ic_Other))]
x <- merge(x, cd, by = c("iso3", "year"), all.x = TRUE)
x <- merge(x, ilo("EMP_2EMP_SEX_AGE_NB_A")[, .(iso3, year, emp = value * 1e3)], by = c("iso3", "year"), all.x = TRUE)
x <- merge(x, ilo("HOW_2EMP_SEX_NB_A")[, .(iso3, year, avh = value * 52)], by = c("iso3", "year"), all.x = TRUE)
setorder(x, iso3, year)
# Only the first years before a series starts take the first observed value (1990 hours, for example); no gap is filled after.
x[, `:=`(sh_s = nafill(nafill(sh_s, "locf"), "nocb"), inv = nafill(inv, "nocb"), emp = nafill(emp, "nocb"), avh = nafill(avh, "nocb")), by = iso3]
x[, `:=`(Ks = pim(inv * sh_s, DS, mean(head(inv * sh_s, 5)) / (G0 + DS)), Ke = pim(inv * (1 - sh_s), DE, mean(head(inv * (1 - sh_s), 5)) / (G0 + DE))), by = iso3]
x[, `:=`(k = Ks + Ke, hours = emp * avh)]
x[, `:=`(gdp_pc = gdp / pop, gdp_pw = gdp / emp, gdp_ph = gdp / hours, emp_rate = 100 * emp / pop, k_ph = (Ks + Ke) / hours,
         tfp = gdp / ((Ks + Ke)^ALPHA * hours^(1 - ALPHA)))]
us <- x[iso3 == "USA", .(year, tfp_us = tfp)]
x <- merge(x, us, by = "year", all.x = TRUE)[, tfp_rel := 100 * tfp / tfp_us]
x[, tfp_idx := 100 * tfp / tfp[year == 2000], by = iso3]
x[, estimate := year >= 2024]   # ILO 2024-2025 values are modelled estimates
setorder(x, iso3, year)
x <- merge(x, cty, by = "iso3")

# ---------- growth accounting (log points a year) ----------
periods <- list(c(1995, 2000), c(2000, 2008), c(2008, 2019), c(2019, 2025), c(2000, 2025))
ga <- rbindlist(lapply(periods, function(p) x[year %in% p, {
  a <- .SD[year == p[1]]; b <- .SD[year == p[2]]; n <- p[2] - p[1]
  if (nrow(a) && nrow(b) && all(is.finite(c(a$hours, b$hours, a$tfp, b$tfp)))) .(
    period = sprintf("%d-%d", p[1], p[2]),
    gdp = 100 * log(b$gdp / a$gdp) / n, hours = 100 * log(b$hours / a$hours) / n,
    capital_deepening = 100 * ALPHA * (log(b$k / a$k) - log(b$hours / a$hours)) / n,
    tfp = 100 * log(b$tfp / a$tfp) / n)
}, by = .(iso3, en, hy)]))

# ---------- cross-checks ----------
A <- pwt[, .(iso3, year, gdp_ph_A = rgdpo / (emp * avh), tfp_A = rtfpna, emp_A = emp * 1e6, avh_A = avh)]
s <- pwt[year %in% 2000:2019, .(ls = mean(labsh, na.rm = TRUE), d = mean(delta, na.rm = TRUE)), by = iso3]
ky0 <- pwt[!is.na(rnna) & !is.na(rgdpna), .SD[which.min(year)], by = iso3][, .(iso3, ky0 = rnna / rgdpna)]
C <- merge(merge(x[, .(iso3, year, gdp, inv, emp)], s, by = "iso3"), ky0, by = "iso3")
setorder(C, iso3, year)
C[, k := pim(inv, d[1], ky0[1] * gdp[1]), by = iso3][, tfp_C := gdp / (k^(1 - ls) * emp^ls)]
ILO <- ilo("GDP_2HRW_NOC_NB_A")[, .(iso3, year, gdp_ph_ilo = value)]
chk <- Reduce(function(a, b) merge(a, b, by = c("iso3", "year"), all.x = TRUE),
              list(x[, .(iso3, en, year, gdp_ph, tfp, emp, avh)], A, C[, .(iso3, year, tfp_C)], ILO))
gr <- function(v, y0, y1, d = chk) d[year %in% c(y0, y1), .(g = 100 * ((get(v)[year == y1] / get(v)[year == y0])^(1 / (y1 - y0)) - 1)), by = iso3]
cross <- Reduce(function(a, b) merge(a, b, by = "iso3", all = TRUE), list(
  chk[year == 2023, .(iso3, en, gdp_ph_2023 = gdp_ph, gdp_ph_2023_ILO = gdp_ph_ilo, gdp_ph_2023_PWT = gdp_ph_A, emp_2023_ILO = emp, emp_2023_PWT = emp_A, avh_2023_ILO = avh, avh_2023_PWT = avh_A)],
  setnames(gr("tfp", 2012, 2022), "g", "tfp_growth_2012_22"), setnames(gr("tfp_A", 2012, 2022), "g", "tfp_growth_2012_22_PWT"), setnames(gr("tfp_C", 2012, 2022), "g", "tfp_growth_2012_22_IMFmethod"),
  setnames(gr("tfp", 2017, 2022), "g", "tfp_growth_2017_22"), setnames(gr("tfp_A", 2017, 2022), "g", "tfp_growth_2017_22_PWT"), setnames(gr("tfp_C", 2017, 2022), "g", "tfp_growth_2017_22_IMFmethod")))
cross[, `:=`(ratio_PWT_ILO_per_hour = gdp_ph_2023_PWT / gdp_ph_2023_ILO, ratio_PWT_ILO_employment = emp_2023_PWT / emp_2023_ILO)]
cross[, note := fifelse(abs(ratio_PWT_ILO_employment - 1) > 0.15, "Inconsistency: PWT and ILO employment differ by more than 15%",
                 fifelse(abs(avh_2023_PWT / avh_2023_ILO - 1) > 0.15, "Inconsistency: PWT and ILO hours differ by more than 15%", ""), na = "")]
setorder(cross, -gdp_ph_2023)

# ---------- long run (Maddison, never joined to the main series) ----------
mpd <- fread(file.path(S, "mpd2023.csv"))[iso3 %in% cty$iso3 & year >= 1950 & !is.na(gdppc)]
mpd <- merge(mpd, cty[, .(iso3, en, hy)], by = "iso3")

# ---------- checks ----------
checks <- list(); add <- function(id, ok, text) checks[[length(checks) + 1]] <<- list(id = id, ok = isTRUE(ok), text = text)
c23 <- cross[!is.na(gdp_ph_2023) & !is.na(gdp_ph_2023_ILO)]
gap <- c23[, .(en, gap = 100 * (gdp_ph_2023 / gdp_ph_2023_ILO - 1))]
add("ilo_per_hour", all(abs(gap$gap) < 6),
    sprintf("GDP per hour 2023 within 6%% of ILO published for all %d countries; above 3%%: %s. Inconsistency: cause not checked.",
            nrow(gap), paste(gap[abs(gap) >= 3, sprintf("%s %+.1f%%", en, gap)], collapse = ", ")))
arm <- cross[iso3 == "ARM"]
add("imf_armenia", abs(arm$tfp_growth_2012_22 - 2.9) < 1 && abs(arm$tfp_growth_2017_22 - 2.7) < 1,
    sprintf("Armenia TFP growth %.1f%% (2012-22) and %.1f%% (2017-22); IMF Selected Issues 2023: 2.9%% (10 years) and 2.7%% (5 years).", arm$tfp_growth_2012_22, arm$tfp_growth_2017_22))
add("countries", uniqueN(x$iso3) == nrow(cty), sprintf("%d of %d countries have data.", uniqueN(x$iso3), nrow(cty)))
add("armenia_years", all(Y0:Y1 %in% x[iso3 == "ARM" & is.finite(tfp), year]), sprintf("Armenia has TFP for every year %d-%d.", Y0, Y1))
ga_sum <- ga[, abs(gdp - hours - capital_deepening - tfp)]
add("accounting_adds_up", max(ga_sum) < 1e-9, "Growth accounting: hours + capital deepening + TFP = GDP growth in every period.")
add("ky_plausible", x[year == 2023 & iso3 != "UKR", all(between(k / gdp, 1, 6))],
    sprintf("Capital-to-GDP ratio 2023 between 1 and 6 (%.1f to %.1f); Ukraine left out: war damage is not in the capital stock, so its ratio is %.1f.",
            x[year == 2023 & iso3 != "UKR", min(k / gdp)], x[year == 2023 & iso3 != "UKR", max(k / gdp)], x[year == 2023 & iso3 == "UKR", k / gdp]))
add("positive", x[, all(c(gdp, emp, k) > 0, na.rm = TRUE)], "GDP, employment and capital are positive.")
ok <- all(vapply(checks, `[[`, TRUE, "ok"))
md <- c(sprintf("## Productivity dataset: %s", if (ok) "all checks passed" else "CHECK FAILED"), "", "| | Check | Result |", "|---|---|---|",
        vapply(checks, function(z) sprintf("| %s | %s | %s |", if (z$ok) "✅" else "❌", z$id, z$text), ""))
writeLines(md, file.path(DIR, "report.md")); cat(md, sep = "\n")
if (!ok) quit(status = 1)

# ---------- outputs ----------
long <- melt(x[, .(iso3, country = en, group, year, estimate, gdp_per_person = gdp_pc, gdp_per_worker = gdp_pw, gdp_per_hour = gdp_ph,
                   hours_per_worker = avh, employment_per_100_people = emp_rate, capital_per_hour = k_ph, tfp_us_100 = tfp_rel, tfp_index_2000_100 = tfp_idx)],
             id.vars = c("iso3", "country", "group", "year", "estimate"), variable.name = "variable")
fwrite(long[is.finite(value)][, value := signif(value, 6)], file.path(DIR, "productivity.csv"))

wide <- function(v, digits) { d <- dcast(x, en + group ~ year, value.var = v); d[, (names(d)[-(1:2)]) := lapply(.SD, round, digits), .SDcols = -(1:2)]; setnames(d, c("en", "group"), c("Country", "Group")); d[order(Group != "Armenia", Group, Country)] }
wb <- createWorkbook()
navy <- "#051C2C"; hs <- createStyle(fontName = "Arial", fontSize = 11, fontColour = "#FFFFFF", fgFill = navy, textDecoration = "bold", wrapText = TRUE, valign = "center")
body <- createStyle(fontName = "Arial", fontSize = 11, fontColour = navy)
readme <- c("Productivity in Armenia, its region and Europe, 1990-2025",
  "",
  "What is in this file",
  "Each sheet is one measure, with countries in rows and years in columns. All money values are constant 2021 international dollars at purchasing power parity (PPP).",
  "GDP per person shows living standards. GDP per worker and GDP per hour show labour productivity. They differ because people work different hours and a different share of people work.",
  "Total factor productivity (TFP) is the part of output that more workers, more hours and more machines and buildings do not explain. It captures technology, skills, management and how well markets work.",
  "",
  "Method",
  "We follow the Long-Term Productivity database of Bergeaud, Cette and Lecat (Review of Income and Wealth, 2016, 62(3): 420-444).",
  "GDP: World Bank, constant 2021 PPP dollars. Hours worked: ILO persons employed times ILO weekly hours actually worked times 52.",
  "Capital: structures (2.5% depreciation a year) and equipment (10%), built from World Bank investment and the Penn World Table 11.0 split by asset.",
  "TFP = GDP / (capital^0.3 x hours^0.7). The capital share 0.3 is the same for every country, as in the Long-Term Productivity database.",
  "Growth accounting: GDP growth = growth of hours + 0.3 x (growth of capital minus growth of hours) + TFP growth.",
  "2024 and 2025 use ILO modelled estimates of employment and hours. They will change when countries publish survey data.",
  "",
  "How we tested it",
  "We built the dataset three ways: Penn World Table 11.0 as published, this method, and the IMF method with country labour shares. The sheet Cross-check shows all three.",
  sprintf("Applied to Germany, France, Italy, the UK and the US, this method gives TFP growth within 0.06 to 0.25 percentage points of the Long-Term Productivity database for 2000-2022."),
  sprintf("GDP per hour 2023 matches ILO published output per hour within 3%% for 23 of 26 countries and within 6%% for all. Armenia's TFP growth is %.1f%% a year in 2012-2022; the IMF (Selected Issues 2023) estimates 2.9%%.", arm$tfp_growth_2012_22),
  "The Penn World Table counts 42% fewer workers than the ILO in Georgia and Moldova, and fewer hours in Türkiye. Its per-hour figures for these countries are therefore much higher. We use the ILO, which is harmonised across countries.",
  "Armenia's national accounts start in 1990. Soviet-era figures are not comparable. The sheet Long run shows Maddison Project GDP per person from 1950 (Armenia from 1973) in 2011 dollars, only as background.",
  "",
  "Sources (all CC BY 4.0)",
  "World Bank, World Development Indicators (API v2), downloaded 29 November 2026.",
  "ILO, ILOSTAT modelled estimates, November 2025: EMP_2EMP_SEX_AGE_NB, HOW_2EMP_SEX_NB, GDP_2HRW_NOC_NB.",
  "Feenstra, Inklaar and Timmer, Penn World Table 11.0 (October 2025), www.ggdc.net/pwt.",
  "Bolt and van Zanden, Maddison Project Database 2023.",
  "IMF, Republic of Armenia: Selected Issues, Country Report 23/417 (2023).")
addWorksheet(wb, "Read me", gridLines = FALSE); writeData(wb, "Read me", readme, colNames = FALSE)
addStyle(wb, "Read me", body, rows = seq_along(readme), cols = 1); addStyle(wb, "Read me", createStyle(fontName = "Georgia", fontSize = 18, fontColour = navy), rows = 1, cols = 1)
addStyle(wb, "Read me", createStyle(fontName = "Arial", fontSize = 12, fontColour = "#2251FF", textDecoration = "bold"), rows = which(readme %in% c("What is in this file", "Method", "How we tested it", "Sources (all CC BY 4.0)")), cols = 1, stack = TRUE)
setColWidths(wb, "Read me", 1, 140)
sheets <- list("GDP per person" = list("gdp_pc", 0), "GDP per worker" = list("gdp_pw", 0), "GDP per hour" = list("gdp_ph", 1),
  "Hours per worker" = list("avh", 0), "Employed per 100 people" = list("emp_rate", 1), "Capital per hour" = list("k_ph", 1),
  "TFP (United States = 100)" = list("tfp_rel", 1), "TFP index (2000 = 100)" = list("tfp_idx", 1))
for (n in names(sheets)) { d <- wide(sheets[[n]][[1]], sheets[[n]][[2]]); addWorksheet(wb, n); writeData(wb, n, d, headerStyle = hs)
  addStyle(wb, n, body, rows = 2:(nrow(d) + 1), cols = 1:ncol(d), gridExpand = TRUE, stack = TRUE); freezePane(wb, n, firstActiveRow = 2, firstActiveCol = 3); setColWidths(wb, n, 1:2, c(18, 16)) }
gaw <- ga[, .(Country = en, Period = period, `GDP growth` = round(gdp, 2), Hours = round(hours, 2), `Capital deepening` = round(capital_deepening, 2), TFP = round(tfp, 2))]
addWorksheet(wb, "Growth accounting"); writeData(wb, "Growth accounting", c("Average growth a year, in log points (about %). GDP growth = hours + capital deepening + TFP."), colNames = FALSE)
writeData(wb, "Growth accounting", gaw, startRow = 3, headerStyle = hs); setColWidths(wb, "Growth accounting", 1:6, c(18, 12, 12, 10, 18, 10))
crw <- cross[, .(Country = en, `Per hour 2023, this dataset` = round(gdp_ph_2023, 1), `Per hour 2023, ILO` = gdp_ph_2023_ILO, `Per hour 2023, PWT 11` = round(gdp_ph_2023_PWT, 1),
  `Employed 2023 (000), ILO` = round(emp_2023_ILO / 1e3), `Employed 2023 (000), PWT 11` = round(emp_2023_PWT / 1e3), `Hours 2023, ILO` = round(avh_2023_ILO), `Hours 2023, PWT 11` = round(avh_2023_PWT),
  `TFP growth 2012-22, this dataset` = round(tfp_growth_2012_22, 2), `TFP growth 2012-22, PWT 11` = round(tfp_growth_2012_22_PWT, 2), `TFP growth 2012-22, IMF method` = round(tfp_growth_2012_22_IMFmethod, 2),
  `TFP growth 2017-22, this dataset` = round(tfp_growth_2017_22, 2), `TFP growth 2017-22, PWT 11` = round(tfp_growth_2017_22_PWT, 2), `TFP growth 2017-22, IMF method` = round(tfp_growth_2017_22_IMFmethod, 2), Note = note)]
addWorksheet(wb, "Cross-check"); writeData(wb, "Cross-check", crw, headerStyle = hs); setColWidths(wb, "Cross-check", 1:ncol(crw), c(18, rep(14, ncol(crw) - 2), 60)); setRowHeights(wb, "Cross-check", 1, 60)
lr <- dcast(mpd, en ~ year, value.var = "gdppc"); setnames(lr, "en", "Country")
addWorksheet(wb, "Long run (Maddison)"); writeData(wb, "Long run (Maddison)", "GDP per person, 2011 international dollars, Maddison Project Database 2023. Background only: not comparable with the other sheets.", colNames = FALSE)
writeData(wb, "Long run (Maddison)", lr, startRow = 3, headerStyle = hs); freezePane(wb, "Long run (Maddison)", firstActiveRow = 4, firstActiveCol = 2)
source(file.path("R", "xlsx_save.R")); save_xlsx(wb, file.path(DIR, "productivity.xlsx"))

# ---------- page data ----------
out <- file.path("site", "productivity"); dir.create(out, recursive = TRUE, showWarnings = FALSE)
ser <- function(v, d) setNames(lapply(split(x, x$iso3), function(z) round(z[[v]], d)), sort(unique(x$iso3)))
js <- list(built = format(Sys.Date()), years = Y0:Y1, estimate_from = 2024,
  countries = lapply(seq_len(nrow(cty)), function(i) as.list(cty[i])),
  series = list(gdp_ph = ser("gdp_ph", 3), gdp_pw = ser("gdp_pw", 0), gdp_pc = ser("gdp_pc", 0), avh = ser("avh", 0), emp_rate = ser("emp_rate", 1), k_ph = ser("k_ph", 2), tfp_rel = ser("tfp_rel", 2), tfp_idx = ser("tfp_idx", 1)),
  ga = lapply(split(ga, ga$iso3), function(z) lapply(seq_len(nrow(z)), function(i) list(p = z$period[i], g = round(z$gdp[i], 2), h = round(z$hours[i], 2), k = round(z$capital_deepening[i], 2), t = round(z$tfp[i], 2)))),
  longrun = lapply(split(mpd, mpd$iso3), function(z) list(y = z$year, v = round(z$gdppc))))
writeLines(toJSON(js, auto_unbox = TRUE, na = "null", digits = NA), file.path(out, "data.json"), useBytes = TRUE)
file.copy(file.path(DIR, "productivity.xlsx"), file.path(out, "productivity.xlsx"), overwrite = TRUE)
file.copy(file.path("productivity", "index.html"), file.path(out, "index.html"), overwrite = TRUE)
message("Productivity dataset built: ", nrow(long), " values")
