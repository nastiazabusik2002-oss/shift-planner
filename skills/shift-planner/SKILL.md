---
name: shift-planner
description: Build a monthly shift schedule (roster) for a team from employee wishes/days-off requests, vacations and previous months' schedules, taken from ANY CRM/HR system (export file, screenshot, pasted text, a page open in the browser, or the system's API). Produces a draft table for review and, only after the user explicitly approves, can enter the shifts into their system itself (import, API or the web page via Claude in Chrome). Use when the user says /shift-planner, "make the schedule for <month>", "build the roster", "зроби графік на …", "составь график на …".
---

# Shift planner — monthly team schedule

Goal: a **draft** schedule (agents × days of the month) that a team lead checks, and then — only if they ask — entering it into their own system (step 6).
**Until step 6 everything is read-only.** Nothing is written into the CRM/HR system before the user has seen the final draft and said explicitly to enter it.

**Quick start:** if the user just gives a link to their CRM ("here is our CRM, make the schedule for January") — open it (step 1, option 3), find the wishes and the previous months there yourself, and only ask about what you could not find.

Always reply in the language the user writes in. Shift codes, names and labels stay exactly as the team uses them.

## 0. Team rules (once per team)

Rules live outside the plugin so updates don't erase them:
`~/.claude/shift-planner/<team-slug>/rules.json` (+ optional `notes.md` for free-text rules).

- If the folder has exactly one team — use it. Several — ask which team. None — run the **setup interview** below.
- Show the loaded rules in 2–3 lines at the start ("Using rules for *Support team*: 6 shift types, weekday 7 people / weekend 5, max 5 days in a row…") so the user can correct them.
- If during the work the user states a new permanent rule ("nights only for those who did them before"), offer to save it to `rules.json` / `notes.md`.

**Setup — make it as short as possible for the user:**
1. First ask for **1–2 previous months' schedules** (any format) and the **wishes for the new month** in one message. Say they can just drop files/screenshots/text.
2. **Infer the rules yourself** from the previous schedules: shift codes, how many people per code on weekdays / weekends, typical max consecutive days, who takes nights, people with fixed patterns, codes for day off / vacation. Ask for the hours of each shift code only if they are not obvious from the codes or data.
3. Show the inferred rules as a short list and ask **one** question: "Correct? Anything to add (limits, holidays, people who never do nights)?" Defaults for anything unknown: max 21 shifts/month, max 5 days in a row, max 2 nights in a row, 11 h rest, public holidays of the user's country treated as weekends.
4. Only if there are no previous schedules at all — ask the short version: shift codes with hours, people per shift on weekdays/weekends, any special rules. Everything else = defaults.

Write the result to `rules.json` following `references/rules-schema.md` (example: `references/rules-example.json`).

## 1. Collect the input for the month

Ask for (or take from context) — whatever source the user has; do not demand a specific format:
- **Team list** — who works now. If someone had no shifts last month and left no wishes, ask whether they still work; never silently include/exclude.
- **Wishes** — days off, preferred shifts ("mornings only", "more evenings"), swaps.
- **Vacations / sick leave** — often in a separate chat or document; they may contradict or refine the wishes (e.g. a day inside a vacation the person explicitly said they will work → it is a working day).
- **1–2 previous months' schedules** — to copy the real shift structure instead of inventing it, and to see who usually takes nights.

How to get the data out of their system, in order of preference:
1. **File export** (CSV / XLSX / JSON) — read it directly.
2. **Screenshot or pasted text** — read it; list anything unreadable instead of guessing.
3. **A link to their CRM / a page in the browser** — if Claude in Chrome tools are available, open the link in a new tab and look around yourself: find the schedule / roster section, the previous months, the wishes or requests section, vacations. Navigation clicks (menus, tabs, month switchers, filters) are fine; **no clicks on save / submit / approve / delete** at this stage. If the page asks to log in — ask the user to log in themselves in that tab; never type passwords. Note what you learned about where things are in `crm.md` (see step 6) so next month it is faster.
   If Claude in Chrome is not available — say once that with the Claude in Chrome extension the skill can read the CRM by itself, and continue with files/screenshots.
4. **API** — only if the user points to it and the credentials are already configured on their machine (env var / config file). Never ask the user to paste a password or token into the chat; if the API needs one, tell them where to put it themselves. GET requests only.

Normalize everything into one list: `name → {wishes, days_off, vacation ranges, preferred shifts, notes}` and show it back briefly ("Read 14 people, 9 with wishes, 3 vacations — check: …") before building.

## 2. Build the schedule

- Copy the **quantitative structure** of previous months (how many people per shift code on a weekday / weekend), then adapt to this month's wishes. If there are no previous months — use `coverage` from rules.json.
- Keep fixed patterns of special people.
- Respect every limit from rules.json. Default limits if the team gave none: max 21 shifts/month, max 5 consecutive working days, max 2 consecutive nights, min 11 h rest.
- Nights go preferably to people who took nights before; never give a night to someone who never does them without an explicit wish.
- Priority order: vacations & sick leave > explicit days off > hard limits > coverage > preferred shifts > even distribution of weekends and evenings.
- A person may exceed the monthly shift limit only if a slot would otherwise stay empty and nobody else is available — mention it.
- Public holidays are treated like weekend days unless the rules say otherwise.

In the draft, leave ordinary free days **empty** (omit the day) — use an off code only for days the person explicitly asked off, vacation or sick leave, so the table shows wishes at a glance.

Save the draft as JSON (format in `references/schedule-schema.md`) to
`~/.claude/shift-planner/<team-slug>/<YYYY-MM>.json`, then **check it**:

```bash
S="${CLAUDE_PLUGIN_ROOT}/skills/shift-planner/scripts"
python3 "$S/validate.py" ~/.claude/shift-planner/<team-slug>/rules.json ~/.claude/shift-planner/<team-slug>/<YYYY-MM>.json
```

(If `CLAUDE_PLUGIN_ROOT` is empty, the scripts are in `scripts/` next to this SKILL.md. If `python3` is missing — on Windows try `python` or `py`; if there is no Python at all, check the same rules yourself carefully and say that the automatic check was skipped.)
Fix every `ERROR` you can by reassigning shifts and re-run until only unavoidable ones remain. Remaining errors and all `WARN`s go to `open_questions` in the draft JSON, written in the user's language (the validator output is English and technical — rephrase it) — honestly: whose wish was not met and why, which slot stays empty and who was unavailable. Put 3–6 short lines about how you built it into `how_built`.

## 3. Conflicts

- Wish impossible (not enough people) → still place the best option and say whose wish wasn't met and why.
- Empty slot on a day → mark the day as a gap in the totals row and list it with the reason (who was on vacation / day off / resting before a night).
- Names that don't match between sources → make a reasonable assumption and state it in "How it was built".
- Never invent a schedule for a person you know nothing about — ask.

## 4. Output

Render the page and the CSV with the bundled template — do not hand-write the HTML, so it looks the same every month:

```bash
python3 "$S/render.py" ~/.claude/shift-planner/<team-slug>/rules.json ~/.claude/shift-planner/<team-slug>/<YYYY-MM>.json --lang <uk|ru|en>
```

`--lang` = the user's language (uk / ru / en; other languages → en). It writes `<YYYY-MM>.html` (table, KPIs, legend, totals with gaps, open questions, rule check, how it was built) and `<YYYY-MM>.csv` (person × date, for Excel or import into their system) next to the draft.

Where to show it:
- If the **Artifact** tool is available → publish the rendered HTML file as an artifact; for later months update the same artifact URL unless asked for a new one.
- Otherwise → open the HTML locally (`open` on macOS, `xdg-open` on Linux, `start` on Windows).

Finish with 3–5 lines in chat: where the draft and the CSV are, how many open questions, and the most important one.

## 5. Edits after the draft

The user will usually adjust: "swap Anna and Ben on the 5th", "Olga can't do nights this month", "give Max one more weekend off".
- Change the draft JSON, re-run `validate.py`, then `render.py`, and republish to the same place.
- Reply with what changed and any new rule problems in 1–3 lines — not the whole table.
- If the edit is a permanent rule (not just this month) — offer to save it to `rules.json`.

## 6. Entering the schedule into their system (only on explicit request)

Only when the user has seen the final draft and says to enter it ("внеси в CRM", "заповни графік", "put it in the system"). A general "make the schedule" is **not** that permission. If unsure — ask: "Enter this schedule into <system>, <month>, <N> people, <M> shifts?" and wait for a clear yes.

**Before writing**
- Choose the method, in this order: (a) the system's **import** (upload of a file it accepts — convert our CSV to its template); (b) its **API**, if the user has it configured locally (token in env/config, never pasted into chat); (c) the **web page** via Claude in Chrome — clicking cells / forms like a person would.
- **Backup:** read what is already in the system for that month and save it to `~/.claude/shift-planner/<team-slug>/<YYYY-MM>-before.json` (or a screenshot if it cannot be read as data). If the month already has shifts entered by people, show the difference and ask whether to overwrite, fill only empty days, or stop.
- Touch only the target month and the people in the draft. Never delete or change other months, other teams, wishes/requests, user accounts or settings.

**Writing**
1. Enter **one** shift for one person first, read it back from the page/API, show the user what it looks like and ask "Correct? Continue with the rest?".
2. Then go person by person. After each person read back their row and compare with the draft; on any mismatch, error message, captcha, unexpected dialog or a page that looks different — stop and tell the user what happened and what is already entered.
3. Do not press buttons that **publish / notify employees / approve / lock** the schedule unless the user asked for exactly that in a separate message — tell them where the button is instead.
4. Report progress briefly every few people ("5/14 entered").

**After**
- Read back the whole month and compare with the draft; list any differences.
- Save how entering works in this system to `~/.claude/shift-planner/<team-slug>/crm.md` (URL of the schedule page, how a cell is edited, the shift codes/names the system uses vs ours, import format or API endpoints, pitfalls) so next month it goes straight away.
- Finish with: what was entered, where, how many shifts, anything that failed, and where the backup is.

