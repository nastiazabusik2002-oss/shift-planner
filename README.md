# shift-planner — Claude Code plugin

Builds a **monthly shift schedule** for a team from employee wishes, vacations and previous months' schedules.
Works with any CRM / HR system: give it an export (CSV/XLSX), a screenshot, pasted text, a page open in Chrome, or an API you already have access to.
You can simply give it a **link to your CRM** — with the [Claude in Chrome](https://claude.com/chrome) extension it opens the page, finds the wishes and the previous months itself.
The result is a draft table (artifact or local HTML) + CSV for review. When you approve the draft and say **"enter it into the CRM"**, it fills the shifts in for you (via import, API or the web page): first one test shift for you to check, then person by person, with a backup of what was there before. It never publishes/notifies employees on its own.

## Install

In Claude Code:

```
/plugin marketplace add <github-user>/shift-planner
/plugin install shift-planner@shift-planner
```

Private repo? Make sure `git` on your machine can clone it (e.g. `gh auth login`).
Update later: `/plugin marketplace update shift-planner`.

## Use

Say: **"make the schedule for January"** (or `/shift-planner`, or in any language — e.g. «зроби графік на січень»).

First run asks about your team's rules once (shift types and hours, people per shift on weekdays/weekends, limits, nights, holidays)
and saves them to `~/.claude/shift-planner/<team>/rules.json`. Edit that file any time.

Then give it the month's input:
- who is in the team,
- wishes / days off / preferred shifts,
- vacations and sick leave,
- 1–2 previous months' schedules (strongly recommended — it copies your real structure).

It builds the draft, checks it with `scripts/validate.py` (coverage, consecutive days, nights, rest hours, personal rules, wishes),
and shows open questions: unfilled slots and wishes it couldn't meet.

## Files

- `skills/shift-planner/SKILL.md` — the instructions Claude follows
- `skills/shift-planner/scripts/validate.py` — rule checker (Python 3, no dependencies):
  `python3 validate.py rules.json 2027-01.json`
- `skills/shift-planner/references/` — formats of `rules.json` and the schedule file, example rules
- `examples/2027-01.json` — tiny sample schedule (with deliberate violations) to try the validator

## Entering shifts into your CRM

- Needs the Claude in Chrome extension (or an import/API your system offers).
- Log in to the CRM yourself — the skill never types passwords.
- It asks for a clear "yes" before writing, saves a backup to `~/.claude/shift-planner/<team>/<month>-before.json`,
  and remembers how your CRM works in `crm.md`, so next month is faster.

## Privacy

Employee names and wishes are sent to Claude while building the schedule. Check that your company allows it.
Never paste passwords or API tokens into the chat — keep them in env vars / config files on your machine.
