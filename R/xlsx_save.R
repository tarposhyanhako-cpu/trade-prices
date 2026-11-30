# save_xlsx(wb, path): saveWorkbook from openxlsx, then remove the links to drawing parts that openxlsx lists
# but does not write, so Excel and other readers open the file without a repair message.
save_xlsx <- function(wb, path, stamp = NULL) {   # stamp: fixed date ("2026-11-29") so that the same data give the same file
  openxlsx::saveWorkbook(wb, path, overwrite = TRUE)
  tmp <- tempfile(); dir.create(tmp); utils::unzip(path, exdir = tmp)
  for (f in c(list.files(file.path(tmp, "xl", "worksheets", "_rels"), full.names = TRUE), file.path(tmp, "[Content_Types].xml"))) {
    x <- paste(readLines(f, warn = FALSE, encoding = "UTF-8"), collapse = "\n")
    x <- gsub("<Relationship [^>]*(drawings/drawing|vmlDrawing)[^>]*/>", "", x)
    x <- gsub("<Override [^>]*/xl/drawings/[^>]*/>", "", x)
    writeLines(x, f, useBytes = TRUE)
  }
  if (!is.null(stamp)) {
    core <- file.path(tmp, "docProps", "core.xml")
    if (file.exists(core)) { x <- paste(readLines(core, warn = FALSE, encoding = "UTF-8"), collapse = "\n")
      x <- gsub("(<dcterms:(created|modified)[^>]*>)[^<]*(</dcterms:)", paste0("\\1", stamp, "T00:00:00Z\\3"), x); writeLines(x, core, useBytes = TRUE) }
    for (f in list.files(tmp, recursive = TRUE, full.names = TRUE, all.files = TRUE)) Sys.setFileTime(f, as.POSIXct(paste(stamp, "00:00:00"), tz = "UTC"))
  }
  full <- normalizePath(path); new <- tempfile(fileext = ".xlsx"); old <- setwd(tmp); on.exit(setwd(old))
  rc <- utils::zip(new, sort(list.files(".", recursive = TRUE, all.files = TRUE)), flags = "-X -q")
  setwd(old); on.exit()
  # only replace the saved file when the cleaned copy was written; otherwise keep the openxlsx file and say so
  if (rc != 0 || !file.exists(new) || file.size(new) == 0) { warning("xlsx_save: could not clean ", path, "; the file was kept as openxlsx wrote it"); return(invisible(path)) }
  file.copy(new, full, overwrite = TRUE)
  invisible(path)
}
