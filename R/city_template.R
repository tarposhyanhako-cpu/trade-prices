# City prices, hand-entry route: make the empty table the assistant fills in each month.
# Writes data/city/manual/template.xlsx: every item of data/city/config.json, the cities of data/city/manual/cities.json.
# Run again after a change to the items or cities in the config.
#
# Sheet "Prices": one column per city, one row per item, in the order of the Numbeo page.
# Column A (hidden) holds the item id that R/city_manual.R reads. Only the price cells can be edited.

invisible(Sys.setlocale("LC_ALL", "C.UTF-8"))
suppressPackageStartupMessages({
  library(openxlsx)
  library(jsonlite)
})
cfg <- fromJSON(file.path("data", "city", "config.json"), simplifyDataFrame = TRUE)
rows <- data.table::fread(text = "id|section|label
meal|Restaurants|Meal, Inexpensive Restaurant
meal2|Restaurants|Meal for 2 People, Mid-range Restaurant
beer_r|Restaurants|Domestic Beer (0.5 liter draught)
impbeer_r|Restaurants|Imported Beer (0.33 liter bottle)
cappuccino|Restaurants|Cappuccino (regular)
coke|Restaurants|Coke/Pepsi (0.33 liter bottle)
water_r|Restaurants|Water (0.33 liter bottle)
milk|Markets|Milk (regular), (1 liter)
bread|Markets|Loaf of Fresh White Bread (500g)
rice|Markets|Rice (white), (1kg)
eggs|Markets|Eggs (regular) (12)
cheese|Markets|Local Cheese (1kg)
chicken|Markets|Chicken Fillets (1kg)
beef|Markets|Beef Round (1kg)
apples|Markets|Apples (1kg)
banana|Markets|Banana (1kg)
oranges|Markets|Oranges (1kg)
tomato|Markets|Tomato (1kg)
potato|Markets|Potato (1kg)
onion|Markets|Onion (1kg)
lettuce|Markets|Lettuce (1 head)
water_m|Markets|Water (1.5 liter bottle)
wine|Markets|Bottle of Wine (Mid-Range)
beer_m|Markets|Domestic Beer (0.5 liter bottle)
impbeer_m|Markets|Imported Beer (0.33 liter bottle)
cigarettes|Markets|Cigarettes 20 Pack (Marlboro)
ticket|Transportation|One-way Ticket (Local Transport)
pass|Transportation|Monthly Pass (Regular Price)
taxi_start|Transportation|Taxi Start (Normal Tariff)
taxi_km|Transportation|Taxi 1km (Normal Tariff)
taxi_wait|Transportation|Taxi 1hour Waiting (Normal Tariff)
gasoline|Transportation|Gasoline (1 liter)
golf|Transportation|Volkswagen Golf
corolla|Transportation|Toyota Corolla
utilities|Utilities (Monthly)|Basic (Electricity, Heating, Cooling, Water, Garbage)
mobile|Utilities (Monthly)|Mobile Phone Monthly Plan
internet|Utilities (Monthly)|Internet (60 Mbps or More
gym|Sports And Leisure|Fitness Club, Monthly Fee for 1 Adult
tennis|Sports And Leisure|Tennis Court Rent (1 Hour on Weekend)
cinema|Sports And Leisure|Cinema, International Release, 1 Seat
preschool|Childcare|Preschool (or Kindergarten), Full Day, Private
school|Childcare|International Primary School, Yearly for 1 Child
jeans|Clothing And Shoes|1 Pair of Jeans (Levis 501 Or Similar)
dress|Clothing And Shoes|1 Summer Dress in a Chain Store
nike|Clothing And Shoes|1 Pair of Nike Running Shoes
shoes|Clothing And Shoes|1 Pair of Men Leather Business Shoes
rent1c|Rent Per Month|Apartment (1 bedroom) in City Centre
rent1o|Rent Per Month|Apartment (1 bedroom) Outside of Centre
rent3c|Rent Per Month|Apartment (3 bedrooms) in City Centre
rent3o|Rent Per Month|Apartment (3 bedrooms) Outside of Centre
buyc|Buy Apartment Price|Price per Square Meter to Buy Apartment in City Centre
buyo|Buy Apartment Price|Price per Square Meter to Buy Apartment Outside of Centre
salary|Salaries And Financing|Average Monthly Net Salary (After Tax)", sep = "|", header = TRUE)
stopifnot(setequal(rows$id, cfg$items$id))
items <- rows
cities <- fromJSON(file.path("data", "city", "manual", "cities.json"), simplifyDataFrame = TRUE)
url <- sprintf("https://www.numbeo.com/cost-of-living/in/%s?displayCurrency=EUR", cities$numbeo)
navy <- "#051C2C"; blue <- "#2251FF"
n <- nrow(items); k <- nrow(cities); first <- 4; last <- first + k - 1

wb <- createWorkbook()
addWorksheet(wb, "How to")
addWorksheet(wb, "Prices", gridLines = TRUE)
writeData(wb, "Prices", t(c("id", "Numbeo section", "Numbeo row (starts with)", cities$city)), startRow = 1, colNames = FALSE)
writeData(wb, "Prices", t(c("", "", "Open the city page, prices in euros", rep("", k))), startRow = 2, colNames = FALSE)
for (j in seq_len(k)) writeFormula(wb, "Prices", sprintf('HYPERLINK("%s","Open %s")', url[j], cities$city[j]), startCol = first + j - 1, startRow = 2)
writeData(wb, "Prices", data.frame(items$id, items$section, items$label), startRow = 3, colNames = FALSE)

head_st <- createStyle(fontName = "Arial", fontSize = 12, fontColour = "#FFFFFF", fgFill = navy, textDecoration = "bold",
                       halign = "center", valign = "center", wrapText = TRUE, locked = TRUE)
link_st <- createStyle(fontName = "Arial", fontSize = 11, fontColour = blue, textDecoration = "underline", halign = "center", locked = TRUE)
label_st <- createStyle(fontName = "Arial", fontSize = 11, fontColour = navy, wrapText = TRUE, valign = "center", locked = TRUE)
sec_st <- createStyle(fontName = "Arial", fontSize = 11, fontColour = navy, textDecoration = "bold", valign = "center", locked = TRUE)
price_st <- createStyle(fontName = "Arial", fontSize = 12, fontColour = navy, fgFill = "#FFF8D6", numFmt = "0.00",
                        halign = "right", border = "TopBottomLeftRight", borderColour = "#C9D3E0", locked = FALSE)
addStyle(wb, "Prices", head_st, rows = 1, cols = 1:last, gridExpand = TRUE)
addStyle(wb, "Prices", link_st, rows = 2, cols = first:last, gridExpand = TRUE)
addStyle(wb, "Prices", sec_st, rows = 2:(n + 2), cols = 2, gridExpand = TRUE)
addStyle(wb, "Prices", label_st, rows = 2:(n + 2), cols = 3, gridExpand = TRUE)
addStyle(wb, "Prices", price_st, rows = 3:(n + 2), cols = first:last, gridExpand = TRUE)
dataValidation(wb, "Prices", cols = first:last, rows = 3:(n + 2), type = "decimal", operator = "greaterThan", value = 0,
               allowBlank = TRUE, showErrorMsg = TRUE)
setColWidths(wb, "Prices", cols = 1, widths = 8, hidden = TRUE)
setColWidths(wb, "Prices", cols = 2:3, widths = c(22, 46))
setColWidths(wb, "Prices", cols = first:last, widths = 14)
setRowHeights(wb, "Prices", rows = 1, heights = 36)
freezePane(wb, "Prices", firstActiveRow = 3, firstActiveCol = first)
protectWorksheet(wb, "Prices", protect = TRUE, lockFormattingCells = TRUE, lockFormattingColumns = FALSE, lockSelectingUnlockedCells = FALSE)

steps <- c(
  "What to do on the 28th of each month",
  "",
  "1. Make a copy of this file. Name the copy with the year and the month, for example 2026-12.xlsx.",
  "2. Go to the sheet Prices. In row 2, click Open for the first city. The Numbeo page opens with prices in euros (€).",
  "3. Check that the page shows prices in €. If not, choose EUR in the currency box at the top of the page.",
  "4. For each row in column C, find the row on the Numbeo page that starts with the same words.",
  "5. Type the first number of that row (the average price) in the yellow cell. Type the number only, for example 2.50. Do not type the range.",
  "6. If the Numbeo page shows ? or no price for a row, leave the yellow cell empty.",
  "7. Do the same for every city, column by column. Do not add, move or delete rows or columns.",
  "8. Save the file and upload it to GitHub: github.com/tarposhyanhako-cpu/trade-prices, folder data/city/manual, then Add file, Upload files, Commit changes.",
  "9. The web page updates itself in about 10 minutes. If a number looks like a typing mistake, nothing is published and Hakob gets an email from GitHub with the city and the row to fix.",
  "10. To fix a mistake, correct the cell and upload the file again with the same name.",
  "",
  "Source rule: the prices come from Numbeo (numbeo.com). The web page always shows the link Source: Numbeo.")
writeData(wb, "How to", steps, colNames = FALSE)
addStyle(wb, "How to", createStyle(fontName = "Arial", fontSize = 12, fontColour = navy, wrapText = TRUE), rows = seq_along(steps), cols = 1)
addStyle(wb, "How to", createStyle(fontName = "Georgia", fontSize = 16, fontColour = navy), rows = 1, cols = 1)
setColWidths(wb, "How to", cols = 1, widths = 110)
dir.create(file.path("data", "city", "manual"), recursive = TRUE, showWarnings = FALSE)
out <- file.path("data", "city", "manual", "template.xlsx")
saveWorkbook(wb, out, overwrite = TRUE)
# openxlsx lists drawing parts it does not write. Remove those links so Excel opens the file without a repair message.
tmp <- tempfile(); dir.create(tmp); unzip(out, exdir = tmp)
for (f in c(list.files(file.path(tmp, "xl", "worksheets", "_rels"), full.names = TRUE), file.path(tmp, "[Content_Types].xml"))) {
  x <- paste(readLines(f, warn = FALSE, encoding = "UTF-8"), collapse = "\n")
  x <- gsub('<Relationship [^>]*(drawings/drawing|vmlDrawing)[^>]*/>', "", x)
  x <- gsub('<Override [^>]*/xl/drawings/[^>]*/>', "", x)
  writeLines(x, f, useBytes = TRUE)
}
unlink(out); old <- setwd(tmp); zip(file.path(old, out), list.files(".", recursive = TRUE, all.files = TRUE), flags = "-X -q"); setwd(old)
message(sprintf("Saved data/city/manual/template.xlsx: %d items x %d cities", n, k))
