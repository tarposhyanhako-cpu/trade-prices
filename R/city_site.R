# City prices: put the page and the last checked data into site/city/,
# so it is published together with the trade prices page.
# Nothing is published before the first month passes the checks.
pub <- file.path("data", "city", "published")
if (!file.exists(file.path(pub, "meta.json"))) { message("City prices: nothing published yet."); quit(status = 0) }
out <- file.path("site", "city")
unlink(out, recursive = TRUE); dir.create(out, recursive = TRUE)
file.copy(file.path("city", "index.html"), file.path(out, "index.html"))
file.copy(pub, out, recursive = TRUE)
file.rename(file.path(out, "published"), file.path(out, "data"))
message("City prices page added to site/city/")
