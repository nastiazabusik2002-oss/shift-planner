# rules.json

```jsonc
{
  "team": "Support team",                 // display name
  "system": "our CRM",                    // where wishes come from (for the footer text)
  "shifts": {                             // code -> definition
    "D8":  { "start": "08:00", "end": "16:00", "kind": "day",     "label": "Day 8–16" },
    "E16": { "start": "16:00", "end": "00:00", "kind": "evening", "label": "Evening 16–24" },
    "N":   { "start": "00:00", "end": "08:00", "kind": "night",   "label": "Night 0–8" }
  },
  "off_codes": {                          // codes that are NOT shifts
    "X": "day off by request", "VAC": "vacation", "SICK": "sick leave", "": "free"
  },
  "coverage": {                           // required people per shift code
    "weekday": { "D8": 3, "E16": 2, "N": 1 },
    "weekend": { "D8": 2, "E16": 2, "N": 1 },
    "holiday": null                       // null = same as weekend
  },
  "limits": {
    "max_shifts_per_month": 21,
    "max_consecutive_days": 5,
    "max_consecutive_nights": 2,
    "min_rest_hours": 11,
    "no_shift_day_before_night": false    // true = the calendar day before a night shift must be free
  },
  "people": {                             // optional per-person rules
    "Anna K.": { "never_nights": true },
    "Lead Oleh": { "only_weekdays": true, "max_shifts_per_month": 22 }
  },
  "holidays_like_weekend": true
}
```

- A shift whose `end` is earlier than or equal to `start` ends the next day.
- A night shift starting at 00:00 belongs to the calendar day it starts on.
- Everything not covered by these fields goes to `notes.md` as plain text.
