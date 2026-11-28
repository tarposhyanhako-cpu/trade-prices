# City prices: put the page and the last checked data into site/city/,
# so it is published together with the trade prices page.
# Nothing is published before the first month passes the checks.
pub <- file.path("data", "city", "published.json")
if (!file.exists(pub)) { message("City prices: nothing published yet."); quit(status = 0) }
dir.create(file.path("site", "city"), recursive = TRUE, showWarnings = FALSE)
file.copy(file.path("city", "index.html"), file.path("site", "city", "index.html"), overwrite = TRUE)
file.copy(pub, file.path("site", "city", "data.json"), overwrite = TRUE)
message("City prices page added to site/city/")
