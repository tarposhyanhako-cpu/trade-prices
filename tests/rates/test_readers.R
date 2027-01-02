# Tests of the three rate.am readers on small pages written by hand in the same form as the
# archived pages (structure only; the numbers are made up and never published).
Sys.setenv(RATES_TEST = "1"); source("R/rates_archive.R")
ok <- 0; bad <- 0
chk <- function(name, cond) { if (isTRUE(cond)) ok <<- ok + 1 else { bad <<- bad + 1; message("FAIL: ", name) } }
row <- data.table(kind = "bank", url_type = NA_character_)
# 2012-2024 design
rb <- '<html><body><input type="radio" id="ctl00_Content_RB_rbNonCash" checked="checked"><input type="radio" id="ctl00_Content_RB_rdH" checked="checked">
<table class="rb"><tr><td class="hd"></td><td class="hd">Բանկ</td><td class="hd">Մասնաճյուղեր</td><td class="hd">Ամսաթիվ</td>
<td class="hd" colspan="2"><select><option selected="selected" value="1 USD">1 USD</option><option>1 EUR</option></select></td>
<td class="hd" colspan="2"><select><option>1 USD</option><option selected="selected">1 EUR</option></select></td>
<td class="hd" colspan="2"><select><option selected="selected">1 RUR</option></select></td>
<td class="hd" colspan="2"><select><option selected="selected">10 JPY</option></select></td></tr>
<tr><td class="hd">Առք</td><td class="hd">Վաճ.</td></tr>
<tr><td>1.</td><td class="bank"><a href="/am/bank/acba">Բանկ Ա</a></td><td></td><td>55</td><td class="date">02 Հնս, 20:00</td><td>481.50</td><td>484</td><td>559.50</td><td>569.50</td><td>7.62</td><td>7.91</td><td></td><td></td></tr>
<tr><td>2.</td><td class="bank">Բանկ Բ</td><td></td><td>33</td><td class="date">31 Դկտ, 18:00</td><td>481</td><td>484</td><td>560</td><td>567</td><td>7.71</td><td>7.89</td><td>4.1</td><td>0</td></tr>
<tr><td>Միջինը</td><td>481</td><td>484</td><td>560</td><td>567</td><td>7</td><td>7</td><td>4</td><td>4</td></tr></table></body></html>'
x <- read_copy(charToRaw(rb), row)
chk("rb layout", x$layout == "rb")
chk("rb rows: 2 banks x 4 currencies", nrow(x$rows) == 8)
chk("rb currencies", identical(sort(unique(x$rows$currency)), c("EUR", "JPY", "RUB", "USD")))
chk("rb unit 10 JPY", x$rows[currency == "JPY", unique(unit)] == 10)
chk("rb USD bank A", x$rows[org == "Բանկ Ա" & currency == "USD", buy == 481.5 & sell == 484])
chk("rb empty cells are NA", x$rows[org == "Բանկ Ա" & currency == "JPY", is.na(buy)])
chk("rb zero is NA", x$rows[org == "Բանկ Բ" & currency == "JPY", buy == 4.1 & is.na(sell)])
chk("rb non-cash", all(x$rows$rate_type == "non-cash"))
chk("rb average row skipped", !any(grepl("Միջ", x$rows$org)))
chk("rb org code from link", x$rows[org == "Բանկ Ա", org_code[1]] == "acba")
d <- upd_date(c("02 Հնս, 20:00", "31 Դկտ, 18:00", "15 Mar, 10:00", "3 окт, 12:00"), as.Date("2018-06-03"))
chk("update dates", identical(d, as.Date(c("2018-06-02", "2017-12-31", "2018-03-15", "2017-10-03"))))
cr <- sub('id="ctl00_Content_RB_rdH" checked="checked"', 'id="ctl00_Content_RB_rdCr" checked="checked"', rb)
chk("cross rates skipped", is.null(read_copy(charToRaw(cr), row)$rows))
# 2009-2011 design
lt <- '<html><body><table class="list_tbl"><tr><td></td><td>Բանկ</td><td>1 USD</td><td>1 EUR</td><td>1 RUR</td></tr>
<tr><td>Առք</td><td>Վաճ.</td><td>Առք</td><td>Վաճ.</td><td>Առք</td><td>Վաճ.</td></tr>
<tr><td>1.</td><td class="banknamecol">ԲՏԱ Բանկ</td><td class="bd">374</td><td>377</td><td>458</td><td>467</td><td>11.95</td><td>12.50</td></tr>
<tr><td>2.</td><td class="banknamecol">Մելլաթ բանկ</td><td>374</td><td>377</td><td>456</td><td>467</td><td></td><td></td></tr></table></body></html>'
y <- read_copy(charToRaw(lt), data.table(kind = "bank", url_type = "cash"))
chk("list_tbl layout", y$layout == "list_tbl")
chk("list_tbl rows", nrow(y$rows) == 6 && y$rows[org == "ԲՏԱ Բանկ" & currency == "RUB", sell] == 12.5)
chk("list_tbl type from address", all(y$rows$rate_type == "cash"))
# 2024- design (Next.js data lines)
p <- paste0('1:HL["/a.css","style"]\n',
  '18:{"acba-bank":"$19","ameriabank":"$33"}\n',
  '19:{"lastUpdated":1791126911000,"rates":"$1a"}\n',
  '1a:{"USD":"$1b","EUR/USD":{"CASH":{"buy":"1.10","sell":""}}}\n',
  '1b:{"CASH":"$1c","CLEARING":"$1d"}\n1c:{"buy":"381.00","sell":"386.00"}\n1d:{"buy":"382.50","sell":"385"}\n',
  '33:{"lastUpdated":1791126900000,"rates":"$34"}\n34:{"RUR":"$35"}\n35:{"CARDTRANSACTION":"$36"}\n36:{"buy":"4.70","sell":"0"}\n',
  '1c0:{"name":"Acba bank","code":"acba-bank","organizationType":"BANK"}\n')
nx <- paste0('<html><script>self.__next_f.push([1,', toJSON(substr(p, 1, 120), auto_unbox = TRUE), '])</script><script>self.__next_f.push([1,',
             toJSON(substring(p, 121), auto_unbox = TRUE), '])</script></html>')
z <- read_copy(charToRaw(nx), row)
chk("next layout", z$layout == "next")
chk("next rows (cross pair skipped)", nrow(z$rows) == 3)
chk("next cash and non-cash", z$rows[org == "Acba bank" & rate_type == "cash", buy == 381 & sell == 386] && z$rows[rate_type == "non-cash", sell == 385])
chk("next RUR is RUB, empty sell is NA", z$rows[currency == "RUB", is.na(sell) & buy == 4.7 & rate_type == "card"])
chk("next name falls back to code", "ameriabank" %in% z$rows$org)
chk("next update time in Yerevan", substr(z$rows$updated[1], 1, 10) == format(as.POSIXct(1791126911, origin = "1970-01-01", tz = "Asia/Yerevan"), "%Y-%m-%d"))
# the daily reading: the day of the reading counts, old and card rates are left out
Sys.setenv(RATES_LIVE_TEST = "1"); source("R/rates_daily.R")
lv <- data.table(kind = "bank", org = c("A", "B", "C", "D"), org_code = c("a", "b", "c", "d"), rate_type = c("cash", "cash", "card", "cash"), currency = c("USD", "USD", "USD", "CHF"),
                 unit = 1, buy = 380, sell = 384, updated = c("2026-10-02 16:00", "2026-09-20 16:00", "2026-10-02 16:00", "2026-10-02 16:00"))
w <- live_rows(lv, "bank", as.POSIXct("2026-10-02 21:30:00", tz = "UTC"), "u")
chk("live: old, card and other currencies left out", identical(w$org, "A"))
chk("live: day of the reading in Yerevan", w$rate_day == as.Date("2026-10-03"))
cat(sprintf("%d of %d reader tests passed\n", ok, ok + bad)); if (bad) quit(status = 1)
