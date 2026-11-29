# save_xlsx(wb, path): saveWorkbook from openxlsx, then remove the links to drawing parts that openxlsx lists
# but does not write, so Excel and other readers open the file without a repair message.
save_xlsx <- function(wb, path) {
  openxlsx::saveWorkbook(wb, path, overwrite = TRUE)
  tmp <- tempfile(); dir.create(tmp); utils::unzip(path, exdir = tmp)
  for (f in c(list.files(file.path(tmp, "xl", "worksheets", "_rels"), full.names = TRUE), file.path(tmp, "[Content_Types].xml"))) {
    x <- paste(readLines(f, warn = FALSE, encoding = "UTF-8"), collapse = "\n")
    x <- gsub("<Relationship [^>]*(drawings/drawing|vmlDrawing)[^>]*/>", "", x)
    x <- gsub("<Override [^>]*/xl/drawings/[^>]*/>", "", x)
    writeLines(x, f, useBytes = TRUE)
  }
  full <- normalizePath(path); unlink(full); old <- setwd(tmp); on.exit(setwd(old))
  utils::zip(full, list.files(".", recursive = TRUE, all.files = TRUE), flags = "-X -q")
  invisible(path)
}
