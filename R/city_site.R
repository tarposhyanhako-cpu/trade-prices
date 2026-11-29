# City prices: put the page and the last checked data into site/city/,
# so it is published together with the trade prices page.
# Only real, checked data is ever published. Nothing is published before the first real month passes the checks.
pub <- file.path("data", "city", "published")
if (!file.exists(file.path(pub, "meta.json"))) { message("City prices: no checked real data yet, page not published."); quit(status = 0) }
out <- file.path("site", "city")
unlink(out, recursive = TRUE); dir.create(out, recursive = TRUE)
file.copy(file.path("city", "index.html"), file.path(out, "index.html"))
file.copy(pub, out, recursive = TRUE)
file.rename(file.path(out, "published"), file.path(out, "data"))
message("City prices page added to site/city/")
