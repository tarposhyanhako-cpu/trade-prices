# Productica house rules (shared by every QA agent)

These are Jigyar's standing rules. Every QA agent checks against this file. Change a rule here, and only here.
The approver is Jigyar: agents report and suggest; they never publish, merge or rewrite text on their own.

## 1. Content
- **Never make up content.** Every number, claim, date, name, quote, bio, event, news item or forecast must come from checked data in this repository or from Jigyar's own words. If there is nothing real yet, cut the section or write a short "Coming soon".
- No placeholder emails, addresses, taglines, newsletters, people or contact links until they exist.
- Every dataset and download names its source (for example "Source: UN Comtrade"). Raw third-party data is not republished where the licence forbids it (UN Comtrade raw records, Long-Term Productivity database).
- Numbeo: its data may be shown in the Go-to-Market Navigator, with credit to Numbeo. The owner confirmed on 1 January 2027 that they hold Numbeo's permission and keep the document themselves. The checks have not seen it; they do not ask for it and do not report its absence.
- The Board is shown without faces or names for now.

## 2. Names and words
- Institute: "Productica" (short) and "Productica, Institute for Competitiveness and Productivity" (full). No letter abbreviation.
- Product names come from `web/config.json` (`tools`, `tools_soon`). A page that uses another name for a product is a finding.
- The audience is **"Companies"**, never "Exporters and business".
- No question headlines (Jigyar rejected them).

## 3. Tone
- Serious institute: lead with value and impact, not with describing data or activities.
- Not technical, but not childish or simplified either.
- Audience text is for C-level readers: no data specifics, the bold lead is one verb, the points do not overlap (MECE).
- The About page does not explain economic terms.
- Text changes are proposed to Jigyar first and changed only after approval.
- Use only the hyphen (-), never an en dash or em dash, also in number ranges such as 1996-2002 (Jigyar, 1 Jan 2027). Reports follow this; older pages still need it.

## 4. Banned design and copy signs (Jigyar's "20 signs of AI slop", 12 Dec 2026)
1. Arrows on every button
2. Dots between words (" · " separators)
3. Overused eyebrows (small uppercase labels above headings)
4. Cream backgrounds
5. One italic word in a headline
6. Sparkle icons
7. Everything in a card
8. The word "quiet"
9. Numbered sections
10. Pulsing green dots
11. Blurry glows behind the hero
12. Instrument Serif font
13. Coloured left borders
14. Three icon cards in a row
15. Pills above the headline
16. The word "real"
17. Made-up stats
18. Two-word sentences
19. Sections fading in on scroll
20. Dithering

## 5. Look and layout
- Looks like a serious institute's site (Bruegel, CEPR, ERIA), not a template. Before designing a part of the site, check how about 10 top think tanks do it.
- Pictures: abstract generated art (deep blue, faceted, data lines, origami), stored on the site (no hotlinks), credited where needed.
- The header sits on the hero picture with no colour band and stays fixed. The home hero's right side is an image.
- Menu: Tools, Data, Reports, Events, Podcasts, Blog, About (from `web/config.json` `nav`).

## 6. Privacy and security
- Pages make no requests to other sites (fonts, images, scripts all served from productica.org).
- No cookies, analytics, forms or logins without a privacy review first.
- Imprint and Privacy pages must stay true (operator, address, contact email).

## Severity used by every agent
- **Blocker**: stops the release (broken page or tool, wrong number, made-up content, privacy or security hole, licence breach, banned item in new work).
- **Major**: fix within a week.
- **Minor**: batch with the next change.
