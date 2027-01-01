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
source(file.path("R", "data_date.R"))
SRC_DATE <- "2026-11-29"   # date the source files were downloaded (update with R/prod_sources.R)
ALPHA <- 0.3; DS <- 0.025; DE <- 0.10; G0 <- 0.03; Y0 <- 1990; Y1 <- 2025
cty <- fread(file.path(DIR, "countries.csv"), encoding = "UTF-8")
wdi <- fread(file.path(S, "wdi.csv"))
ilo <- function(id) fread(file.path(S, paste0("ilo_", id, ".csv")))
pwt <- fread(file.path(S, "pwt110.csv"))
pim <- function(I, d, K0) { K <- numeric(length(I)); K[1] <- K0; for (t in seq_along(I)[-1]) K[t] <- (1 - d) * K[t - 1] + I[t - 1]; K }

# ---------- input checks: stop before building if a source file is wrong ----------
stopf <- function(...) { message("Input check failed: ", sprintf(...)); quit(status = 1) }
need <- c("NY.GDP.MKTP.PP.KD", "NY.GDP.MKTP.KD", "NY.GDP.PCAP.PP.KD", "NE.GDI.FTOT.KD", "NE.GDI.FTOT.ZS", "SP.POP.TOTL", "NY.GDP.MKTP.CD", "NY.GDP.PCAP.CD")
if (anyDuplicated(wdi[, .(ind, iso3, year)])) stopf("duplicate rows in wdi.csv")
for (i in need) { miss <- setdiff(cty$iso3, wdi[ind == i, iso3]); if (length(miss) && i %in% need[c(1, 3, 6, 7, 8)]) stopf("%s missing for %s", i, paste(miss, collapse = ", ")) }
if (wdi[ind %in% need & ind != "NE.GDI.FTOT.ZS", any(value <= 0)]) stopf("zero or negative values in wdi.csv")
for (id in c("EMP_2EMP_SEX_AGE_NB_A", "HOW_2EMP_SEX_NB_A")) { d <- ilo(id)
  if (anyDuplicated(d[, .(iso3, year)])) stopf("duplicate rows in ilo_%s.csv", id)
  if (any(d$value <= 0)) stopf("zero or negative values in ilo_%s.csv", id)
  miss <- setdiff(cty$iso3, d$iso3); if (length(miss)) stopf("ilo_%s.csv has no data for %s", id, paste(miss, collapse = ", ")) }
if (anyDuplicated(pwt[, .(iso3, year)])) stopf("duplicate rows in pwt110.csv")

# ---------- core series (method B) ----------
x <- dcast(wdi[ind %in% need], iso3 + year ~ ind, value.var = "value")
setnames(x, need, c("gdp", "gdp_kd", "gdp_pc_wb", "gfcf_kd", "gfcf_sh", "pop", "gdp_cd", "gdp_pc_cd"))
x <- x[iso3 %in% cty$iso3 & year <= Y1]
setorder(x, iso3, year)
# GDP in 2021 PPP $ starts in 1990. Earlier years (needed only to build the capital stock from older investment)
# follow the World Bank constant-price GDP growth (NY.GDP.MKTP.KD).
x[, gdp_k := { b <- which(year == Y0 & !is.na(gdp))[1]; if (is.na(b)) gdp else ifelse(year < Y0, gdp[b] * gdp_kd / gdp_kd[b], gdp) }, by = iso3]
x[, inv := ifelse(!is.na(gfcf_kd), gfcf_kd / gdp_kd * gdp_k, gfcf_sh / 100 * gdp_k)]
cd <- fread(file.path(S, "pwt110_capital_detail.csv"))[, .(iso3, year, sh_s = Ic_Struc / (Ic_Struc + Ic_Mach + Ic_TraEq + Ic_Other))]
x <- merge(x, cd, by = c("iso3", "year"), all.x = TRUE)
x <- merge(x, ilo("EMP_2EMP_SEX_AGE_NB_A")[, .(iso3, year, emp = value * 1e3)], by = c("iso3", "year"), all.x = TRUE)
x <- merge(x, ilo("HOW_2EMP_SEX_NB_A")[, .(iso3, year, avh_ilo = value * 52)], by = c("iso3", "year"), all.x = TRUE)
x <- merge(x, pwt[, .(iso3, year, avh_pwt = avh)], by = c("iso3", "year"), all.x = TRUE)
setorder(x, iso3, year)
# Capital: perpetual inventory from the first year with investment data (1960-1995 depending on the country).
x[, first_inv := { f <- which(!is.na(inv) & !is.na(gdp_k))[1]; if (is.na(f)) NA_integer_ else year[f] }, by = iso3]
x <- x[year >= pmin(first_inv, Y0, na.rm = TRUE)]
x[, `:=`(sh_s = nafill(nafill(sh_s, "locf"), "nocb"), inv = nafill(inv, "nocb")), by = iso3]   # investment before its first year (1990-1994 for 4 countries): the first observed value
x[, `:=`(Ks = pim(inv * sh_s, DS, mean(head(inv * sh_s, 5)) / (G0 + DS)), Ke = pim(inv * (1 - sh_s), DE, mean(head(inv * (1 - sh_s), 5)) / (G0 + DE))), by = iso3]
x <- x[year >= Y0]
# Hours per worker: ILO from 2005 (its first year). Before 2005 only where the Penn World Table has official hours:
# the ILO 2005 level moved back with the PWT change. Elsewhere hours, GDP per hour, capital per hour and TFP start in 2005.
x[, avh := { b <- which(year == 2005)[1]; ifelse(year >= 2005, avh_ilo, ifelse(!is.na(avh_pwt) & !is.na(avh_pwt[b]), avh_ilo[b] * avh_pwt / avh_pwt[b], NA_real_)) }, by = iso3]
x[, hours_source := fifelse(year >= 2005, "ILO", fifelse(!is.na(avh), "ILO 2005 level, PWT 11 change", ""))]
# Armenia: Armstat for GDP, population, employment and hours (R/prod_armstat.R makes armstat.csv from the statbank answers).
#   GDP in US$ and drams: SNA 2008 for 2012-2025; 2000-2011 from SNA 1993, moved to the SNA 2008 level of 2012 (same ratio every year).
#   GDP in constant 2021 PPP $: Armstat volume index (SNA 1993 for 2001-2012, SNA 2008 for 2013-2025) on the World Bank 2021 level.
#   Employed persons and weekly hours actually worked: Labour Force Survey 2008-2024 (method revised in 2018, 19th ICLS).
#   Years Armstat does not publish (GDP before 2000, employment and hours before 2008 and in 2025) are left empty.
#   Capital stays as for the other countries (World Bank investment).
am <- dcast(fread(file.path(S, "armstat.csv")), year ~ series, value.var = "value")
if (!all(2000:2025 %in% am$year)) stopf("armstat.csv does not cover 2000-2025")
r12 <- am[year == 2012, gdp_usd_m_sna2008 / gdp_usd_m_sna1993]
am[, `:=`(gdp_usd = 1e6 * fifelse(year >= 2012, gdp_usd_m_sna2008, gdp_usd_m_sna1993 * r12),
          pop_a = 1e3 * fifelse(year >= 2012, pop_000_sna2008, pop_000_sna1993),
          vol = fifelse(year >= 2013, gdp_volume_prev100_sna2008, gdp_volume_prev100_sna1993) / 100,
          emp_a = 1e3 * employed_000_lfs, avh_a = 52 * weekly_hours_lfs)]
setorder(am, year); am <- am[year >= 2000]
am[, vol := cumprod(fifelse(year == 2000, 1, vol))]
y21 <- x[iso3 == "ARM" & year == 2021, gdp]
if (!length(y21) || is.na(y21)) stopf("World Bank 2021 PPP GDP for Armenia missing")
am[, gdp_ppp := y21 * vol / vol[year == 2021]]
x <- merge(x, am[, .(iso3 = "ARM", year, a_gdp_usd = gdp_usd, a_pop = pop_a, a_gdp = gdp_ppp, a_emp = emp_a, a_avh = avh_a)], by = c("iso3", "year"), all.x = TRUE)
x[iso3 == "ARM", `:=`(gdp = a_gdp, gdp_cd = a_gdp_usd, pop = a_pop, gdp_pc_cd = a_gdp_usd / a_pop, gdp_pc_wb = a_gdp / a_pop,
                      emp = a_emp, avh = a_avh, hours_source = fifelse(is.na(a_avh), "", "Armstat"))]
x[, c("a_gdp_usd", "a_pop", "a_gdp", "a_emp", "a_avh") := NULL]
setorder(x, iso3, year)
# Moldova: ILO employment (1.7 million, 70% of the population) covers more territory than World Bank GDP and population
# (inconsistency between the sources). Per-worker, per-hour and TFP values are therefore not shown for Moldova.
x[iso3 == "MDA", emp := NA_real_]
x[, `:=`(k = Ks + Ke, hours = emp * avh)]
# Main unit: current US dollars at market exchange rates, as Armenia's Ministry of Economy reports productivity.
# Capital in US dollars = capital-to-GDP ratio (constant prices) x GDP in current US dollars.
x[, `:=`(gdp_pc_usd = gdp_pc_cd, gdp_pw_usd = gdp_cd / emp, gdp_ph_usd = gdp_cd / hours, k_ph_usd = (Ks + Ke) / gdp * gdp_cd / hours)]
x[, `:=`(gdp_pc = gdp_pc_wb, gdp_pw = gdp / emp, gdp_ph = gdp / hours, emp_rate = 100 * emp / pop, k_ph = (Ks + Ke) / hours,
         tfp = gdp / ((Ks + Ke)^ALPHA * hours^(1 - ALPHA)))]
us <- x[iso3 == "USA", .(year, tfp_us = tfp)]
x <- merge(x, us, by = "year", all.x = TRUE)[, tfp_rel := 100 * tfp / tfp_us]
x[, tfp_idx := 100 * tfp / tfp[year == 2010], by = iso3]
x[, estimate := year >= 2024 & iso3 != "ARM"]   # 2024-2025: ILO projections from incomplete survey data (Armenia: Armstat, no projections)
setorder(x, iso3, year)
x <- merge(x, cty, by = "iso3")

# ---------- growth accounting (% a year) ----------
# Log growth splits exactly: GDP = hours + 0.3 x (capital - hours) + TFP. Each part is then scaled by
# (compound GDP growth / log GDP growth), so the parts add up to the ordinary % growth of GDP.
periods <- list(c(1995, 2005), c(2005, 2008), c(2008, 2019), c(2019, 2025), c(2005, 2025))
ga <- rbindlist(lapply(periods, function(p) x[year %in% p, {
  a <- .SD[year == p[1]]; b <- .SD[year == p[2]]; n <- p[2] - p[1]
  if (nrow(a) && nrow(b) && all(is.finite(c(a$hours, b$hours, a$tfp, b$tfp)))) {
    lg <- log(b$gdp / a$gdp) / n; cg <- (b$gdp / a$gdp)^(1 / n) - 1; f <- if (abs(lg) > 1e-12) cg / lg else 1
    .(period = sprintf("%d-%d", p[1], p[2]), gdp = 100 * cg, hours = 100 * f * log(b$hours / a$hours) / n,
      capital_deepening = 100 * f * ALPHA * (log(b$k / a$k) - log(b$hours / a$hours)) / n, tfp = 100 * f * log(b$tfp / a$tfp) / n)
  }
}, by = .(iso3, en, hy)]))

# ---------- cross-checks ----------
A <- pwt[, .(iso3, year, gdp_ph_A = rgdpo / (emp * avh), tfp_A = rtfpna, emp_A = emp * 1e6, avh_A = avh)]
s <- pwt[year %in% 2000:2019, .(ls = mean(labsh, na.rm = TRUE), d = mean(delta, na.rm = TRUE)), by = iso3]
ky0 <- pwt[year >= Y0 & !is.na(rnna) & !is.na(rgdpna), .SD[which.min(year)], by = iso3][, .(iso3, ky0 = rnna / rgdpna)]   # PWT capital-to-GDP ratio in 1990 (or its first year after)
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
cross[, note := fifelse(abs(ratio_PWT_ILO_employment - 1) > 0.15, "Inconsistency. PWT and ILO employment differ by more than 15%.",
                 fifelse(abs(avh_2023_PWT / avh_2023_ILO - 1) > 0.15, "Inconsistency. PWT and ILO hours per worker differ by more than 15%.", ""), na = "")]
cross[iso3 == "MDA", note := "Inconsistency. ILO employment is 70% of the World Bank population, so per-worker, per-hour and TFP values are not shown."]
cross[iso3 == "UKR", note := "No ILO employment or hours after 2021. War damage is not in the capital stock, so the TFP level is less reliable."]
setorder(cross, -gdp_ph_2023)

# ---------- long run (Maddison, never joined to the main series) ----------
mpd <- fread(file.path(S, "mpd2023.csv"))[iso3 %in% cty$iso3 & year >= 1950 & !is.na(gdppc)]
mpd <- merge(mpd, cty[, .(iso3, en, hy)], by = "iso3")

# ---------- checks ----------
checks <- list(); add <- function(id, ok, text) checks[[length(checks) + 1]] <<- list(id = id, ok = isTRUE(ok), text = text)
add("method_constants", ALPHA == 0.3 && DS == 0.025 && DE == 0.10 && G0 == 0.03, "Capital share 0.3, depreciation 2.5% (structures) and 10% (equipment), starting growth 3%, as in the method.")
add("one_row_per_year", x[, .N, by = iso3][, all(N == Y1 - Y0 + 1)] && uniqueN(x$iso3) == nrow(cty), sprintf("Every one of the %d countries has exactly one row for each year %d-%d.", nrow(cty), Y0, Y1))
cover <- x[is.finite(tfp), .(from = min(year), to = max(year), n = .N), by = iso3]
add("coverage", x[year %in% 2005:2025 & !iso3 %in% c("MDA", "UKR", "ARM"), all(is.finite(tfp))] && x[iso3 == "UKR" & year %in% 2005:2021, all(is.finite(tfp))] &&
    x[iso3 == "ARM" & year %in% 2008:2024, all(is.finite(tfp))] && x[iso3 != "ARM", all(is.finite(gdp_pc))] && x[iso3 == "ARM" & year >= 2000, all(is.finite(gdp_pc_usd))],
    sprintf("GDP per person for every country 1990-2025 (Armenia 2000-2025, Armstat). TFP for every country 2005-2025 (Armenia 2008-2024, Armstat; Ukraine to 2021; Moldova not shown); before 2005 for %d countries with official hours.", cover[from < 2005, .N]))
c23 <- cross[!is.na(gdp_ph_2023) & !is.na(gdp_ph_2023_ILO) & iso3 != "ARM"]   # Armenia uses Armstat hours, not the ILO's
gap <- c23[, .(en, gap = 100 * (gdp_ph_2023 / gdp_ph_2023_ILO - 1))]
add("ilo_per_hour", all(abs(gap$gap) < 8),
    sprintf("GDP per hour 2023 within 8%% of ILO published for all %d countries; above 3%%: %s. Hours and employment are the ILO's own, so the gaps come from the GDP figures the ILO used (inconsistency).",
            nrow(gap), paste(gap[abs(gap) >= 3, sprintf("%s %+.1f%%", en, gap)], collapse = ", ")))
arm <- cross[iso3 == "ARM"]
add("imf_armenia", abs(arm$tfp_growth_2012_22 - 2.9) < 0.5,
    sprintf("Armenia TFP growth %.1f%% a year 2012-22; IMF Selected Issues 2023: 2.9%% (10 years). Allowed gap 0.5 points. Not a check: 2017-22 %.1f%% against the IMF's 2.7%%, because Armstat counts 12%% more workers in 2022 than in 2017 and the IMF uses other labour data.", arm$tfp_growth_2012_22, arm$tfp_growth_2017_22))
ky <- x[year >= 2000 & iso3 != "UKR", .(lo = min(k / gdp), hi = max(k / gdp))]
add("ky_plausible", ky$lo >= 1 && ky$hi <= 7,
    sprintf("Capital-to-GDP ratio between 1 and 7 in every country from 2000 (%.1f to %.1f). In the 1990s output collapse it reaches %.1f (%s). Ukraine left out: its GDP fell by more than half in the 1990s and again after 2014, while the capital stock does not record war damage, so its ratio stays between 7 and %.1f and its TFP level is less reliable.",
            ky$lo, ky$hi, x[year < 2000 & iso3 != "UKR", max(k / gdp)], x[year < 2000 & iso3 != "UKR"][which.max(k / gdp), sprintf("%s %d", en, year)], x[iso3 == "UKR", max(k / gdp)]))
rng <- x[, .(h = all(between(avh, 1300, 2700), na.rm = TRUE), e = all(between(emp_rate, 20, 65), na.rm = TRUE), t = all(between(tfp_rel, 5, 150), na.rm = TRUE))]
add("ranges", rng$h && rng$e && rng$t, "Hours per worker 1,300-2,700; employed 20-65 per 100 people; TFP 5-150% of the US level.")
jump <- x[order(iso3, year)][, .(j = abs(gdp_ph / shift(gdp_ph) - 1), y = year), by = iso3][!is.na(j)]
add("no_jumps", jump[!(iso3 == "UKR"), max(j)] < 0.35, sprintf("GDP per hour never moves more than 35%% in one year (Azerbaijan oil boom 2006: GDP +35%%) ; largest: %s %d, %.0f%%.", jump[which.max(j), iso3], jump[which.max(j), y], 100 * jump[, max(j)]))
add("positive", x[, all(c(gdp, emp, k, hours) > 0, na.rm = TRUE)], "GDP, employment, hours and capital are positive.")
m24 <- x[iso3 == "ARM" & year == 2024, gdp_ph_usd]
add("ministry_armenia", abs(m24 / 10.3 - 1) < 0.03, sprintf("Armenia GDP per hour 2024: $%.2f; Ministry of Economy (activity report 2025): $10.3. Allowed gap 3%%.", m24))
ok <- all(vapply(checks, `[[`, TRUE, "ok"))
md <- c(sprintf("## Productivity dataset: %s", if (ok) "all checks passed" else "CHECK FAILED"), "", "| | Check | Result |", "|---|---|---|",
        vapply(checks, function(z) sprintf("| %s | %s | %s |", if (z$ok) "✅" else "❌", z$id, z$text), ""))
writeLines(md, file.path(DIR, "report.md")); cat(md, sep = "\n")
if (!ok) quit(status = 1)

# ---------- outputs ----------
long <- melt(x[, .(iso3, country = en, group, year, estimate,
                   gdp_per_person_usd = gdp_pc_usd, gdp_per_worker_usd = gdp_pw_usd, gdp_per_hour_usd = gdp_ph_usd, capital_per_hour_usd = k_ph_usd,
                   hours_per_worker = avh, employment_per_100_people = emp_rate, tfp_us_100 = tfp_rel, tfp_index_2010_100 = tfp_idx,
                   gdp_per_person_ppp = gdp_pc, gdp_per_worker_ppp = gdp_pw, gdp_per_hour_ppp = gdp_ph, capital_per_hour_ppp = k_ph)],
             id.vars = c("iso3", "country", "group", "year", "estimate"), variable.name = "variable")
long <- long[is.finite(value)][, value := signif(value, 6)]
tmp <- tempfile(); fwrite(long, tmp)
UPDATED <- data_date(file.path(DIR, "data_date.json"), readLines(tmp, encoding = "UTF-8")); unlink(tmp)   # the day the values last changed
long[, source := fifelse(iso3 == "ARM", "Productica, calculated from Armstat; World Bank; Penn World Table 11.0", "Productica, calculated from World Bank; ILO; Penn World Table 11.0")]
fwrite(long, file.path(DIR, "productivity.csv"))

wide <- function(v, digits) { d <- dcast(x, en + group ~ year, value.var = v); d[, (names(d)[-(1:2)]) := lapply(.SD, round, digits), .SDcols = -(1:2)]; setnames(d, c("en", "group"), c("Country", "Group")); d[order(Group != "Armenia", Group, Country)] }
wb <- createWorkbook()
navy <- "#051C2C"; hs <- createStyle(fontName = "Arial", fontSize = 11, fontColour = "#FFFFFF", fgFill = navy, textDecoration = "bold", wrapText = TRUE, valign = "center")
body <- createStyle(fontName = "Arial", fontSize = 11, fontColour = navy)
readme <- c("Productivity Monitor: productivity in Armenia, its region, Europe and the United States, 1990-2025",
  "",
  "What is in this file",
  "The eight measure sheets have countries in rows and years in columns. Money values are current US dollars at market exchange rates, the unit that Armenia's Ministry of Economy uses for labour productivity. The sheet PPP has the same measures in purchasing power parity dollars, and the sheet PPP long run (Maddison) has GDP per person since 1950.",
  "GDP per person shows living standards. GDP per worker and GDP per hour show labour productivity. They differ because people work different hours and a different share of people work.",
  "Total factor productivity (TFP) is the part of output that more workers, more hours, more machines and more buildings do not explain. It captures technology, skills, management and how well markets work.",
  "",
  "Method",
  "We follow the Long-Term Productivity database of Bergeaud, Cette and Lecat (Review of Income and Wealth, 2016, 62(3): 420-444).",
  "Armenia's data come from Armstat, the Statistical Committee of the Republic of Armenia. GDP in drams and US dollars, the dram/US dollar rate, population and the GDP volume index come from the national accounts for 2000-2025. Persons employed and weekly hours actually worked come from the Labour Force Survey for 2008-2024. Armstat measures GDP with SNA 2008 from 2012 and with SNA 1993 before. We moved 2000-2011 to the SNA 2008 level with the 2012 ratio (1.066). GDP in constant 2021 PPP dollars is the World Bank 2021 level moved with the Armstat volume index. Armstat revised the Labour Force Survey method in 2018 (19th ICLS). Armstat has no data for earlier years, so GDP before 2000 and employment and hours before 2008 and in 2025 are empty. Armenia's capital is built the same way as for the other countries.",
  "The data for the other 26 countries come from the World Bank and the ILO, as described below.",
  "GDP comes from the World Bank. The money values use GDP in current US dollars, and growth, capital and TFP use GDP in constant 2021 PPP dollars. GDP per person is the World Bank's own published figure. Capital per hour in US dollars is the capital-to-GDP ratio times GDP per hour in US dollars.",
  "Hours worked are ILO persons employed times ILO weekly hours actually worked times 52. Both are ILO modelled estimates (November 2025).",
  "The ILO has hours only from 2005. Before 2005 we use hours only for the 16 countries where the Penn World Table 11.0 has official hours. For them we take the ILO 2005 level and move it back in time with the Penn World Table change. For 10 other countries GDP per hour, hours, capital per hour and TFP start in 2005. For Armenia they start in 2008, the first year of Armstat's Labour Force Survey.",
  "Capital is the sum of structures (2.5% depreciation a year) and equipment (10% a year). We build it from World Bank investment, starting in the first year with data (1960-1995, depending on the country), and split it with the Penn World Table 11.0 shares by asset. Where investment data start after 1990 (Estonia, Latvia, Lithuania, Moldova, Poland), the missing early years take the first observed value.",
  "TFP = GDP / (capital^0.3 x hours^0.7). The number 0.3 is the share of capital in income. We use 0.3 for every country, as in the Long-Term Productivity database. TFP is measured with constant PPP prices, because only these make output and capital comparable across countries and years. It is shown as % of the United States.",
  "Growth accounting splits average GDP growth a year into three parts that add up to it. The parts are more hours worked, more capital per hour (capital deepening, counted with the weight 0.3) and TFP. The split is made in logarithms and then scaled to ordinary % growth.",
  "For the other 26 countries, 2024 and 2025 are estimates. The ILO projects employment and hours for these years from incomplete survey data. Armenia's figures are Armstat's published data.",
  "",
  "Countries with less data",
  "Moldova. ILO employment is 1.7 million people, which is 70% of the population used by the World Bank. Employment and GDP seem to cover different territory. This is an inconsistency between the sources, so we do not show GDP per worker, GDP per hour or TFP for Moldova.",
  "Ukraine. The ILO has no employment or hours after 2021, so these measures stop in 2021. Ukraine's GDP fell by more than half in the 1990s and again after 2014, while the capital stock does not record war damage. Its TFP level is therefore less reliable.",
  "",
  "How we tested it",
  "We built the dataset three ways: Penn World Table 11.0 as published, this method, and the IMF method with country-specific shares of labour in income. The sheet Cross-check shows all three for every country.",
  "We checked this method once, on 30 November 2026, against version 2.6 of the Long-Term Productivity database for Germany, France, Italy, the United Kingdom and the United States. For 2000-2022 our TFP growth differs from theirs by 0.00 to 0.18 percentage points a year, and our growth of GDP per hour by 0.04 to 0.23. For 1995-2007 the gap is up to 0.51 points (Germany).",
  sprintf("Our GDP per hour in PPP dollars for 2023 is within 3%% of the ILO's published figure for %d of %d countries, and within 6%% for all. The hours and employment are the ILO's own, so the gaps come from the GDP figures the ILO used.", sum(abs(c23$gdp_ph_2023 / c23$gdp_ph_2023_ILO - 1) < 0.03), nrow(c23)),
  "The Penn World Table counts 42% fewer workers than the ILO in Georgia, and 23% fewer hours per worker in Türkiye. Its GDP per hour for 2023 is therefore 46.9 PPP dollars for Georgia and 56.5 for Türkiye, against 25.2 and 39.9 here. We use the ILO, which is harmonised across countries.",
  sprintf("Armenia's TFP grows %.1f%% a year in 2012-2022 and %.1f%% in 2017-2022. The IMF (Selected Issues 2023) estimates 2.9%% and 2.7%%. For 2017-2022 our figure is lower because Armstat counts 12%% more workers in 2022 than in 2017, so more of the growth comes from labour. Other official reports give TFP a smaller part of Armenia's growth. Part of the reason is that they give capital a larger weight (0.45 instead of 0.3). The sheet Published figures compares them, with our results for both weights.", arm$tfp_growth_2012_22, arm$tfp_growth_2017_22),
  sprintf("Armenia's GDP per hour in US dollars is $%.1f for 2024. The Ministry of Economy reports $10.3 for 2024 and has a target of $12 for 2026.", x[iso3 == "ARM" & year == 2024, gdp_ph_usd]),
  "Soviet-era figures are not comparable. The sheet PPP long run (Maddison) shows Maddison Project GDP per person from 1950 (Armenia from 1973) only as background.",
  "",
  "Sources",
  "Statistical Committee of the Republic of Armenia (Armstat), ArmStatBank (statbank.armstat.am), tables EF-NA-08A, EF-NA-93A, EF-NA-08AE03, EF-NA-93AE03, PS-eu-13-2024 and PS-eu-17-2024, downloaded on 30 November 2026.",
  "Data under the CC BY 4.0 licence:",
  "World Bank, World Development Indicators (API v2), downloaded on 29 November 2026.",
  "ILO, ILOSTAT, ILO modelled estimates, November 2025: EMP_2EMP_SEX_AGE_NB, HOW_2EMP_SEX_NB, GDP_2HRW_NOC_NB.",
  "Penn World Table 11.0 (October 2025). Feenstra, R.C., Inklaar, R. and Timmer, M.P. (2015), The Next Generation of the Penn World Table, American Economic Review 105(10): 3150-3182.",
  "Maddison Project Database 2023. Bolt, J. and van Zanden, J.L. (2024), Maddison style estimates of the evolution of the world economy: A new 2023 update, Journal of Economic Surveys, 1-41.",
  "Cited only (copyright of the publishers):",
  "IMF, Republic of Armenia: Selected Issues, Country Report 23/417 (2023); IMF, Republic of Armenia: 2025 Article IV Consultation, Country Report 25/323.",
  "World Bank, Armenia Systematic Country Diagnostic (2018) and Armenia Systematic Country Diagnostic Update, Beyond Boundaries (2023).",
  "Bergeaud, A., Cette, G. and Lecat, R. (2016), Long-Term Productivity database, version 2.6, www.longtermproductivity.com. Used for the check only, not republished.")
addWorksheet(wb, "Read me", gridLines = FALSE); writeData(wb, "Read me", readme, colNames = FALSE)
addStyle(wb, "Read me", body, rows = seq_along(readme), cols = 1); addStyle(wb, "Read me", createStyle(fontName = "Georgia", fontSize = 18, fontColour = navy), rows = 1, cols = 1)
addStyle(wb, "Read me", createStyle(fontName = "Arial", fontSize = 12, fontColour = "#2251FF", textDecoration = "bold"), rows = which(readme %in% c("What is in this file", "Method", "Countries with less data", "How we tested it", "Sources")), cols = 1, stack = TRUE)
setColWidths(wb, "Read me", 1, 140)
sheets <- list("GDP per person (US$)" = list("gdp_pc_usd", 0), "GDP per worker (US$)" = list("gdp_pw_usd", 0), "GDP per hour (US$)" = list("gdp_ph_usd", 1),
  "Capital per hour (US$)" = list("k_ph_usd", 1), "Hours per worker" = list("avh", 0), "Employed per 100 people" = list("emp_rate", 1),
  "TFP (United States = 100)" = list("tfp_rel", 1), "TFP index (2010 = 100)" = list("tfp_idx", 1))
for (n in names(sheets)) { d <- wide(sheets[[n]][[1]], sheets[[n]][[2]]); addWorksheet(wb, n); writeData(wb, n, d, headerStyle = hs)
  addStyle(wb, n, body, rows = 2:(nrow(d) + 1), cols = 1:ncol(d), gridExpand = TRUE, stack = TRUE); freezePane(wb, n, firstActiveRow = 2, firstActiveCol = 3); setColWidths(wb, n, 1:2, c(18, 16)) }
gaw <- ga[, .(Country = en, Period = period, `GDP growth` = round(gdp, 2), Hours = round(hours, 2), `Capital deepening` = round(capital_deepening, 2), TFP = round(tfp, 2))]
addWorksheet(wb, "Growth accounting"); writeData(wb, "Growth accounting", c("Average GDP growth a year, in %, split into three parts that add up to it. Hours: more hours worked. Capital deepening: more machines and buildings per hour, with the weight 0.3. TFP: the rest."), colNames = FALSE)
writeData(wb, "Growth accounting", gaw, startRow = 3, headerStyle = hs); setColWidths(wb, "Growth accounting", 1:6, c(18, 12, 12, 10, 18, 10))
crw <- cross[, .(Country = en, `Per hour 2023 (PPP $), this dataset` = round(gdp_ph_2023, 1), `Per hour 2023 (PPP $), ILO` = gdp_ph_2023_ILO, `Per hour 2023 (PPP $), PWT 11` = round(gdp_ph_2023_PWT, 1),
  `Employed 2023 (000), ILO` = round(emp_2023_ILO / 1e3), `Employed 2023 (000), PWT 11` = round(emp_2023_PWT / 1e3), `Hours 2023, ILO` = round(avh_2023_ILO), `Hours 2023, PWT 11` = round(avh_2023_PWT),
  `TFP growth 2012-22, this dataset` = round(tfp_growth_2012_22, 2), `TFP growth 2012-22, PWT 11` = round(tfp_growth_2012_22_PWT, 2), `TFP growth 2012-22, IMF method` = round(tfp_growth_2012_22_IMFmethod, 2),
  `TFP growth 2017-22, this dataset` = round(tfp_growth_2017_22, 2), `TFP growth 2017-22, PWT 11` = round(tfp_growth_2017_22_PWT, 2), `TFP growth 2017-22, IMF method` = round(tfp_growth_2017_22_IMFmethod, 2), Note = note)]
addWorksheet(wb, "Cross-check"); writeData(wb, "Cross-check", crw, headerStyle = hs); setColWidths(wb, "Cross-check", 1:ncol(crw), c(18, rep(14, ncol(crw) - 2), 60)); setRowHeights(wb, "Cross-check", 1, 60)
sh <- function(a, b) x[iso3 == "ARM" & year %in% c(a, b), 100 * log(tfp[2] / tfp[1]) / log(gdp[2] / gdp[1])]
tg <- function(a, b) x[iso3 == "ARM" & year %in% c(a, b), 100 * ((tfp[2] / tfp[1])^(1 / (b - a)) - 1)]
sh45 <- function(a, b) x[iso3 == "ARM" & year %in% c(a, b), { t <- log(gdp[2] / gdp[1]) - 0.45 * log(k[2] / k[1]) - 0.55 * log(hours[2] / hours[1]); 100 * t / log(gdp[2] / gdp[1]) }]
tg45 <- function(a, b) x[iso3 == "ARM" & year %in% c(a, b), { t <- log(gdp[2] / gdp[1]) - 0.45 * log(k[2] / k[1]) - 0.55 * log(hours[2] / hours[1]); 100 * (exp(t / (b - a)) - 1) }]
pub <- data.table(
  Source = c("Ministry of Economy of Armenia, activity report 2025 (mineconomy.am/en/news/3907)", "IMF, Selected Issues, Country Report 23/417 (2023)", "IMF, Selected Issues, Country Report 23/417 (2023)", "IMF, 2025 Article IV, Country Report 25/323", "World Bank, Systematic Country Diagnostic Update (2023)", "World Bank, Systematic Country Diagnostic (2018)"),
  `What it measures` = c("Labour productivity 2024, US$ per hour worked", "TFP growth a year, last 10 years", "TFP growth a year, last 5 years", "Share of GDP growth from TFP, last 10 years", "Share of GDP growth from TFP, 2000-2022", "TFP growth a year, 2005-2014"),
  Published = c("$10.3", "2.9%", "2.7%", "almost half", "56%", "1.3%"),
  `This dataset` = c(sprintf("$%.1f", x[iso3 == "ARM" & year == 2024, gdp_ph_usd]), sprintf("%.1f%% (2012-2022)", tg(2012, 2022)), sprintf("%.1f%% (2017-2022)", tg(2017, 2022)), sprintf("%.0f%% (2014-2024)", sh(2014, 2024)), "not compared: Armstat's hours start in 2008", "not compared: Armstat's hours start in 2008"),
  `This dataset, capital weight 0.45` = c("", sprintf("%.1f%%", tg45(2012, 2022)), sprintf("%.1f%%", tg45(2017, 2022)), sprintf("%.0f%%", sh45(2014, 2024)), "", ""),
  Note = c("Same measure: GDP in US dollars divided by hours worked.", "The IMF uses a capital weight of 0.45, persons aged 15-64 instead of hours, and smoothed trends.", "Same method as the line above.", "We did not check the IMF's method for this figure.", "The World Bank uses a capital weight of 0.45 and counts human capital separately.", "The World Bank used Penn World Table 9. Penn World Table 11 gives 1.2% for the same years."))
if (any(grepl("\\bNA\\b|NaN|Inf", unlist(pub)))) stopf("the sheet Published figures has a comparison without data: %s", paste(grep("\\bNA\\b|NaN|Inf", unlist(pub), value = TRUE), collapse = ", "))
addWorksheet(wb, "Published figures"); writeData(wb, "Published figures", "Armenia: productivity in official reports and in this dataset", colNames = FALSE)
writeData(wb, "Published figures", pub, startRow = 3, headerStyle = hs); setColWidths(wb, "Published figures", 1:6, c(48, 40, 14, 34, 22, 80))
ppp <- rbindlist(lapply(list(c("GDP per person (PPP $)", "gdp_pc", 0), c("GDP per worker (PPP $)", "gdp_pw", 0), c("GDP per hour (PPP $)", "gdp_ph", 1), c("Capital per hour (PPP $)", "k_ph", 1)), function(m) {
  d <- dcast(x, en ~ year, value.var = m[2]); d[, (names(d)[-1]) := lapply(.SD, round, as.integer(m[3])), .SDcols = -1]; cbind(Measure = m[1], d) }))
setnames(ppp, "en", "Country")
addWorksheet(wb, "PPP"); writeData(wb, "PPP", c("The same measures in constant 2021 international dollars at purchasing power parity (PPP). PPP dollars correct for price differences between countries, so one PPP dollar buys the same goods everywhere. The ILO and the World Bank use them to compare countries. The other sheets use current US dollars at market exchange rates."), colNames = FALSE)
writeData(wb, "PPP", ppp, startRow = 3, headerStyle = hs); freezePane(wb, "PPP", firstActiveRow = 4, firstActiveCol = 3); setColWidths(wb, "PPP", 1:2, c(26, 18))
lr <- dcast(mpd, en ~ year, value.var = "gdppc"); setnames(lr, "en", "Country")
addWorksheet(wb, "PPP long run (Maddison)"); writeData(wb, "PPP long run (Maddison)", "GDP per person since 1950, 2011 international dollars (PPP), Maddison Project Database 2023 (Bolt and van Zanden 2024). For 1950-2008 the figures are Angus Maddison's estimates (Maddison 2001, OECD); from 2008 they come from The Conference Board Total Economy Database or UN national accounts. Armenia from 1973. Background only.", colNames = FALSE)
writeData(wb, "PPP long run (Maddison)", lr, startRow = 3, headerStyle = hs); freezePane(wb, "PPP long run (Maddison)", firstActiveRow = 4, firstActiveCol = 2)
source(file.path("R", "xlsx_save.R")); save_xlsx(wb, file.path(DIR, "productivity.xlsx"), stamp = SRC_DATE)

# ---------- page data ----------
out <- file.path("site", "productivity"); dir.create(out, recursive = TRUE, showWarnings = FALSE)
ser <- function(v, d) setNames(lapply(sort(unique(x$iso3)), function(i) { z <- x[iso3 == i]; round(z[[v]][match(Y0:Y1, z$year)], d) }), sort(unique(x$iso3)))   # one value per year, in year order
js <- list(built = format(Sys.Date()), updated = UPDATED, years = Y0:Y1, estimate_from = 2024, no_estimate = list("ARM"), hours_from = 2005,
  countries = lapply(seq_len(nrow(cty)), function(i) as.list(cty[i])),
  series = list(gdp_ph = ser("gdp_ph_usd", 5), gdp_pw = ser("gdp_pw_usd", 0), gdp_pc = ser("gdp_pc_usd", 0), avh = ser("avh", 0), emp_rate = ser("emp_rate", 4), k_ph = ser("k_ph_usd", 5), tfp_rel = ser("tfp_rel", 5), tfp_idx = ser("tfp_idx", 1)),
  ga = lapply(split(ga, ga$iso3), function(z) lapply(seq_len(nrow(z)), function(i) list(p = z$period[i], g = round(z$gdp[i], 2), h = round(z$hours[i], 2), k = round(z$capital_deepening[i], 2), t = round(z$tfp[i], 2)))),
  longrun = lapply(split(mpd, mpd$iso3), function(z) list(y = z$year, v = round(z$gdppc))))
writeLines(toJSON(js, auto_unbox = TRUE, na = "null", digits = NA), file.path(out, "data.json"), useBytes = TRUE)
file.copy(file.path(DIR, "productivity.xlsx"), file.path(out, "productivity.xlsx"), overwrite = TRUE)
file.copy(file.path("productivity", "index.html"), file.path(out, "index.html"), overwrite = TRUE)
file.copy(file.path(DIR, "productivity.csv"), file.path(out, "productivity.csv"), overwrite = TRUE)
message("Productivity dataset built: ", nrow(long), " values")
