# <YYYY-MM>.json (schedule draft)

```json
{
  "month": "2027-01",
  "holidays": ["2027-01-01", "2027-01-07"],
  "agents": [
    { "name": "Anna K.", "note": "off 5,6; mornings",
      "wish_off": [5, 6],
      "days": { "1": "X", "2": "D8", "3": "D8", "5": "X", "6": "X", "10": "VAC" } }
  ]
}
```

- `days` keys are day numbers as strings; a missing day = free.
- `wish_off` — days the person asked to be free (the validator checks they got them).
- `vac` days use an off code from rules.json (`VAC`); a working day inside a vacation is just a shift code with `"vac_work": [day,…]` listed on the agent.

Extra fields shown on the rendered page (all optional):

```json
{
  "subtitle": "Draft from the wishes form of 20.12 · nothing was written to the CRM",
  "open_questions": ["Jan 7: one C16 slot empty — Anna and Ben on vacation, Cleo rests before a night", "…"],
  "how_built": ["Copied weekday/weekend structure from Nov–Dec", "Nights only for Ben, Dan, Eve (did them before)", "…"]
}
```

Per agent: `note` (short text under the name, e.g. "off 5,6 · mornings"), `wish_off` (days asked off), `vac_work` (working days inside a vacation).
