# City prices: put the page and the last checked data into site/city/,
# so it is published together with the trade prices page.
# Until the first real month passes the checks, the page shows invented sample numbers with a clear banner.
pub <- file.path("data", "city", "published")
if (!file.exists(file.path(pub, "meta.json"))) {
  pub <- file.path("data", "city", "sample")
  message("City prices: no checked Numbeo data yet, publishing the page with sample numbers (banner shown).")
}
out <- file.path("site", "city")
unlink(out, recursive = TRUE); dir.create(out, recursive = TRUE)
file.copy(file.path("city", "index.html"), file.path(out, "index.html"))
file.copy(pub, out, recursive = TRUE)
file.rename(file.path(out, basename(pub)), file.path(out, "data"))
message("City prices page added to site/city/")
