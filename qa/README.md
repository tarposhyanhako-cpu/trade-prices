# Quality checks (QA agents)

Productica checks its work the way serious institutes and statistical offices do: the person (or Claude session)
who makes a change never signs it off. Six QA agents each check one area against written checklists, and
Jigyar approves. Background and sources: the proposal "Quality-checking agents for Productica" (19 Dec 2026).

| Agent | File | Checks | Runs |
|---|---|---|---|
| 1. Data Steward | `.claude/agents/qa-data-steward.md` | Data at Eurostat validation levels 0-5, site numbers match the data, dates, sources, licences | Automatically in every data update (`R/check.R`, `tests/productivity/recompute.py`, rates checks); full agent review monthly |
| 2. Research Reviewer | `.claude/agents/qa-research-reviewer.md` | Peer review and fact-check: every claim traced to a source, method, logic, citations | Before every publication, method note or new claim |
| 3. Editor and Brand Guard | `.claude/agents/qa-editor-brand.md` | Tone, "Companies", product names, the 20 banned AI-design signs, pictures, Armenian | Every pull request (automatic part: `qa/checks/house_rules.py`); agent review on text or design changes |
| 4. Site Tester | `.claude/agents/qa-site-tester.md` | Pages, links, tools, screens, browsers, WCAG 2.2 AA, Core Web Vitals | After every publish and every Tuesday (automatic part: `qa.yml` live sweep); agent review before merging site changes |
| 5. Security and Privacy Officer | `.claude/agents/qa-security-privacy.md` | Outside requests, secrets, escaping, headers, personal data, imprint, licences, GitHub settings | Monthly, and before any form, login, payment, analytics or AI feature |
| 6. AI Tool Evaluator | `.claude/agents/qa-ai-evaluator.md` | Golden test set (`qa/golden/navigator.json`), answers match data, edge cases, OWASP LLM Top 10 if a model is added | Before the Go-to-Market Navigator goes live, and after every change to it |

All agents read **`qa/house-rules.md`**, the one place where Jigyar's rules are written down.

## Severity
- **Blocker**: stops the release.
- **Major**: fixed within a week.
- **Minor**: batched with the next change.

## How a change goes through
1. Data changed: the Data Steward's automatic checks run in `update.yml`; if they fail, the new data is not published.
2. Pull request: `qa.yml` runs the house-rules check. A new Blocker fails the check (the owner can still merge).
   For text or design changes, ask Claude to run the `qa-editor-brand` and `qa-site-tester` agents on the branch.
3. Publication: run `qa-research-reviewer` on the draft.
4. Jigyar approves and merges.
5. After the publish: `qa.yml` sweeps the live site and keeps one GitHub issue labelled `qa-site` up to date.

## Running the checks yourself
```bash
python3 qa/checks/house_rules.py                      # all findings in the source
python3 qa/checks/house_rules.py --base origin/main   # marks what this branch adds
python3 qa/checks/site_check.py https://productica.org
python3 qa/checks/search_check.py https://productica.org   # sitemap, AI summary, language labels, dataset record: what needs an update (every two weeks)
npx -y pa11y-ci@5 --config qa/pa11y.json
npx -y @lhci/cli@0.15 autorun --config=qa/lighthouserc.json
```
To run an agent in Claude Code: "Use the qa-data-steward agent to check this week's data update" (or any of the six names).
