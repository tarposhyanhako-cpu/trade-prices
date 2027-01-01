# The day a dataset last changed, kept in the repository next to the data: {"updated": "2026-12-28", "md5": "..."}.
# The pages are rebuilt on every code change, so the day of the build says nothing about the data.
# data_date(file, text, write): text = the data as lines of text. Same text as last time: the old day. Other text: today.
data_date <- function(file, text, write = TRUE) {
  f <- tempfile(); con <- file(f, "wb"); writeLines(enc2utf8(text), con, sep = "\n", useBytes = TRUE); close(con)
  md5 <- unname(tools::md5sum(f)); unlink(f)
  old <- if (file.exists(file)) jsonlite::fromJSON(file) else NULL
  if (!is.null(old) && identical(old$md5, md5)) return(old$updated)
  new <- list(updated = format(Sys.Date()), md5 = md5)
  if (write) jsonlite::write_json(new, file, auto_unbox = TRUE)
  new$updated
}
