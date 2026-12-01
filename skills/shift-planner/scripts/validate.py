#!/usr/bin/env python3
"""Перевірка чернетки графіка за правилами команди (лише стандартна бібліотека).

Використання: python3 validate.py rules.json schedule.json [--json]
Друкує ERROR / WARN по кожному порушенню і підсумок. Код виходу 1, якщо є ERROR.
"""
from __future__ import annotations

import calendar
import json
import sys
from datetime import date, datetime, timedelta

DEFAULT_LIMITS = {"max_shifts_per_month": 21, "max_consecutive_days": 5,
                  "max_consecutive_nights": 2, "min_rest_hours": 11,
                  "no_shift_day_before_night": False}


def hm(s: str) -> tuple[int, int]:
    h, m = s.split(":")
    return int(h), int(m)


def check(rules: dict, sched: dict) -> dict:

    shifts = rules.get("shifts") or {}
    off_codes = set((rules.get("off_codes") or {}).keys()) | {"", None}
    limits = {**DEFAULT_LIMITS, **(rules.get("limits") or {})}
    people_rules = rules.get("people") or {}
    cov = rules.get("coverage") or {}
    y, m = map(int, sched["month"].split("-"))
    ndays = calendar.monthrange(y, m)[1]
    holidays = {date.fromisoformat(h).day for h in sched.get("holidays") or []
                if date.fromisoformat(h).month == m}

    issues: list[dict] = []

    def add(level, who, day, msg):
        issues.append({"level": level, "who": who, "day": day, "msg": msg})

    def day_type(d: int) -> str:
        if d in holidays:
            if cov.get("holiday"):
                return "holiday"
            return "weekend" if rules.get("holidays_like_weekend", True) else "weekday"
        return "weekend" if date(y, m, d).weekday() >= 5 else "weekday"

    def span(d: int, code: str):
        """Початок і кінець зміни як datetime (кінець ≤ початку → наступного дня)."""
        s = shifts[code]
        sh, sm = hm(s["start"]); eh, em = hm(s["end"])
        start = datetime(y, m, d, sh, sm)
        end = datetime(y, m, d, eh, em)
        if end <= start:
            end += timedelta(days=1)
        return start, end

    per_day: dict[int, dict[str, int]] = {d: {} for d in range(1, ndays + 1)}
    summary = []

    for a in sched.get("agents") or []:
        name = a["name"]
        pr = {**limits, **(people_rules.get(name) or {})}
        days = {int(k): v for k, v in (a.get("days") or {}).items()}
        work = {}
        for d in range(1, ndays + 1):
            code = days.get(d, "")
            if code in off_codes:
                continue
            if code not in shifts:
                add("ERROR", name, d, f"unknown code «{code}» (not in shifts or off_codes)")
                continue
            work[d] = code
            per_day[d][code] = per_day[d].get(code, 0) + 1

        # Кількість змін
        n = len(work)
        if n > pr["max_shifts_per_month"]:
            add("WARN", name, None, f"{n} shifts > limit {pr['max_shifts_per_month']}")

        # Поспіль робочі дні / ночі
        run = nights = 0
        for d in range(1, ndays + 1):
            if d in work:
                run += 1
                nights = nights + 1 if shifts[work[d]].get("kind") == "night" else 0
                if run == pr["max_consecutive_days"] + 1:
                    add("ERROR", name, d, f"more than {pr['max_consecutive_days']} working days in a row")
                if nights == pr["max_consecutive_nights"] + 1:
                    add("ERROR", name, d, f"more than {pr['max_consecutive_nights']} nights in a row")
            else:
                run = nights = 0

        # Відпочинок між змінами і «перед нічною вільний день»
        ordered = sorted(work)
        for d1, d2 in zip(ordered, ordered[1:]):
            _, e1 = span(d1, work[d1]); s2, _ = span(d2, work[d2])
            rest = (s2 - e1).total_seconds() / 3600
            if rest < 0:
                add("ERROR", name, d2, f"shift overlaps the previous one ({work[d1]} on {d1})")
            elif rest < pr["min_rest_hours"]:
                add("ERROR", name, d2, f"only {rest:g} h rest after {work[d1]} on {d1} (min {pr['min_rest_hours']})")
        if pr.get("no_shift_day_before_night"):
            for d, code in work.items():
                if shifts[code].get("kind") == "night" and (d - 1) in work \
                        and shifts[work[d - 1]].get("kind") != "night":
                    add("ERROR", name, d, f"works {work[d - 1]} the day before a night shift")

        # Особисті правила
        if pr.get("never_nights"):
            for d, code in work.items():
                if shifts[code].get("kind") == "night":
                    add("ERROR", name, d, "night shift for a person who never does nights")
        if pr.get("only_weekdays"):
            for d in work:
                if day_type(d) != "weekday":
                    add("ERROR", name, d, "works on a weekend/holiday but is weekdays-only")

        # Побажання вихідних
        for d in a.get("wish_off") or []:
            if d in work:
                add("WARN", name, d, f"asked for a day off but has {work[d]}")

        kinds = {}
        for code in work.values():
            k = shifts[code].get("kind", "other")
            kinds[k] = kinds.get(k, 0) + 1
        summary.append({"name": name, "shifts": n, "by_kind": kinds})

    # Покриття по днях
    gaps = 0
    for d in range(1, ndays + 1):
        need = cov.get(day_type(d)) or cov.get("weekend" if day_type(d) == "holiday" else "weekday") or {}
        for code, req in need.items():
            have = per_day[d].get(code, 0)
            if have < req:
                gaps += req - have
                add("ERROR", "—", d, f"{code}: {have}/{req} people")
            elif have > req:
                add("WARN", "—", d, f"{code}: {have}/{req} people (over)")

    errors = sum(i["level"] == "ERROR" for i in issues)
    return {"errors": errors, "warnings": len(issues) - errors, "unfilled_slots": gaps,
            "issues": issues, "people": summary, "per_day": per_day,
            "day_types": {d: day_type(d) for d in range(1, ndays + 1)}}


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    as_json = "--json" in sys.argv
    if len(args) != 2:
        print(__doc__)
        return 2
    r = check(json.load(open(args[0], encoding="utf-8")), json.load(open(args[1], encoding="utf-8")))
    issues, summary, gaps, errors, warns = r["issues"], r["people"], r["unfilled_slots"], r["errors"], r["warnings"]
    if as_json:
        print(json.dumps({k: r[k] for k in ("errors", "warnings", "unfilled_slots", "issues", "people")},
                         ensure_ascii=False, indent=1))
    else:
        for i in sorted(issues, key=lambda i: (i["level"] != "ERROR", i["day"] or 0, i["who"])):
            day = f"day {i['day']:>2}" if i["day"] else "month "
            print(f"{i['level']:5} {day}  {i['who']}: {i['msg']}")
        print(f"\n{errors} errors, {warns} warnings, {gaps} unfilled slots")
        for p in summary:
            print(f"  {p['name']}: {p['shifts']} shifts {p['by_kind']}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
