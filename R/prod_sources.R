# Productivity dataset: keep, for the 27 countries, the parts of the official source files that the build uses.
# Run once after downloading new source files into a folder (argument 1). Writes data/productivity/sources/.
#   pwt110.xlsx, pwt110_capital_detail.xlsx  Penn World Table 11.0, dataverse.nl doi:10.34894/FABVLR (CC BY 4.0)
#   mpd2023_web.xlsx                         Maddison Project Database 2023, doi:10.34894/INZBF2 (CC BY 4.0)
#   wdi.json                                 World Bank WDI API v2 (CC BY 4.0)
#   wdi_NY.GDP.PCAP.CD.csv                   World Bank WDI bulk CSV of GDP per person in current US$ (last updated 11 Nov 2026)
#   ilo_<id>.csv                             ILOSTAT rplumber API, ILO modelled estimates Nov 2025 (CC BY 4.0)
invisible(Sys.setlocale("LC_ALL", "C.UTF-8"))
suppressPackageStartupMessages({ library(data.table); library(openxlsx); library(jsonlite) })
IN <- commandArgs(TRUE)[1]; OUT <- file.path("data", "productivity", "sources")
iso <- fread(file.path("data", "productivity", "countries.csv"))$iso3
dir.create(OUT, recursive = TRUE, showWarnings = FALSE)
p <- as.data.table(read.xlsx(file.path(IN, "pwt110.xlsx"), sheet = "Data"))[countrycode %in% iso]
fwrite(p[, .(iso3 = countrycode, year, rgdpo, rgdpna, pop, emp, avh, hc, cn, rnna, ctfp, rtfpna, labsh, delta)], file.path(OUT, "pwt110.csv"))
cd <- as.data.table(read.xlsx(file.path(IN, "pwt110_capital_detail.xlsx"), sheet = "Data"))[countrycode %in% iso]
fwrite(cd[, .(iso3 = countrycode, year, Ic_Struc, Ic_Mach, Ic_TraEq, Ic_Other)], file.path(OUT, "pwt110_capital_detail.csv"))
m <- as.data.table(read.xlsx(file.path(IN, "mpd2023_web.xlsx"), sheet = "Full data"))[countrycode %in% c(iso, "SUN")]
fwrite(m[, .(iso3 = countrycode, year, gdppc, pop)], file.path(OUT, "mpd2023.csv"))
j <- fromJSON(file.path(IN, "wdi.json"), simplifyVector = TRUE)
w <- rbindlist(lapply(names(j$data), function(i) { r <- j$data[[i]]$rows; if (!length(r)) NULL else data.table(ind = i, iso3 = r[, 1], year = as.integer(r[, 2]), value = as.numeric(r[, 3])) }))
pc <- file.path(IN, "wdi_NY.GDP.PCAP.CD.csv")
if (file.exists(pc)) {
  d <- fread(pc, skip = 4, header = TRUE)
  d <- melt(d[`Country Code` %in% iso], id.vars = c("Country Name", "Country Code", "Indicator Name", "Indicator Code"), variable.name = "year", variable.factor = FALSE)
  d <- d[grepl("^[0-9]{4}$", year) & !is.na(value), .(ind = "NY.GDP.PCAP.CD", iso3 = `Country Code`, year = as.integer(year), value = as.numeric(value))]
  w <- rbind(w[ind != "NY.GDP.PCAP.CD"], d)
}
fwrite(w[iso3 %in% iso], file.path(OUT, "wdi.csv"))
for (id in c("GDP_2HRW_NOC_NB_A", "EMP_2EMP_SEX_AGE_NB_A", "HOW_2EMP_SEX_NB_A", "LAP_2GDP_NOC_RT_A")) {
  d <- fread(file.path(IN, paste0("ilo_", id, ".csv")))
  if ("sex" %in% names(d)) d <- d[sex == "SEX_T"]
  if ("classif1" %in% names(d)) d <- d[classif1 == "AGE_YTHADULT_YGE15"]
  fwrite(d[ref_area %in% iso, .(iso3 = ref_area, year = time, value = obs_value)], file.path(OUT, paste0("ilo_", id, ".csv")))
}
message("Sources saved in ", OUT)
