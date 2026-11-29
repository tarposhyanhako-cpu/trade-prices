# Latin city names to Armenian letters (Eastern Armenian), for cities without an official Armenian name in config
translit_hy <- function(x) {
  Sys.setlocale("LC_CTYPE", "C.UTF-8")
  one <- function(s) {
    s <- enc2utf8(s)
    s <- chartr("áàâäãåāăąçćčďđéèêëēėęěğíìîïīıłńňñóòôöõøōőřśšşșťțúùûüūůűýÿžźż",
                "aaaaaaaaacccddeeeeeeeegiiiiiilnnnoooooooorssssttuuuuuuuyyzzz", tolower(s))
    s <- gsub("ß", "ss", s)
    s <- gsub("[^A-Za-z '-]", "", s)
    words <- strsplit(s, "(?<=[ -])", perl = TRUE)[[1]]
    paste(vapply(words, function(w) {
      sep <- if (grepl("[ -]$", w)) substring(w, nchar(w)) else ""
      w <- tolower(sub("[ -]$", "", w))
      if (w == "") return(sep)
      out <- character(0); i <- 1; n <- nchar(w)
      ch <- function(k) substr(w, k, k)
      vow <- function(k) k <= n && ch(k) %in% c("a","e","i","o","u","y")
      while (i <= n) {
        two <- substr(w, i, i + 1); three <- substr(w, i, i + 2)
        if (three %in% c("sch")) { out <- c(out, "շ"); i <- i + 3; next }
        if (three == "tch") { out <- c(out, "չ"); i <- i + 3; next }
        m2 <- c(sh="շ", ch="չ", zh="ժ", kh="խ", gh="ղ", th="թ", ph="ֆ", ts="ց", tz="ց", dj="ջ", dz="ձ", ou="ու", oo="ու", ee="ի", ck="կ", qu="կվ", ll="լ", ss="ս", tt="տ", nn="նն", mm="մ", pp="պ", rr="ռ")
        if (two %in% names(m2)) { out <- c(out, m2[[two]]); i <- i + 2; next }
        c1 <- ch(i)
        r <- switch(c1,
          a = "ա", b = "բ", d = "դ", f = "ֆ", g = if (i < n && ch(i + 1) %in% c("e","i")) "ջ" else "գ", h = "հ",
          c = if (i < n && ch(i + 1) %in% c("e","i","y")) "ս" else "կ",
          e = if (i == 1) "է" else "ե", i = "ի", j = "ջ", k = "կ", l = "լ", m = "մ", n = "ն",
          o = if (i == 1) "օ" else "ո", p = "պ", q = "ք", r = "ր", s = "ս", t = "տ", u = "ու", v = "վ", w = "վ",
          x = "քս", y = if (vow(i + 1)) "յ" else "ի", z = "զ", "'" = "", "")
        out <- c(out, r); i <- i + 1
      }
      res <- paste(out, collapse = "")
      cp <- utf8ToInt(res)
      if (length(cp) && cp[1] >= 0x561 && cp[1] <= 0x586) cp[1] <- cp[1] - 48L
      paste0(intToUtf8(cp), sep)
    }, ""), collapse = "")
  }
  vapply(x, one, "", USE.NAMES = FALSE)
}
