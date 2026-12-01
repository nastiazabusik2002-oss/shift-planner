#!/usr/bin/env python3
"""Готова сторінка графіка (HTML) + CSV для імпорту з rules.json і чернетки місяця.

Використання:
  python3 render.py rules.json 2027-01.json [--lang uk|ru|en] [--out DIR]
Створює DIR/2027-01.html і DIR/2027-01.csv (DIR за замовчуванням — поруч із чернеткою).
Додаткові поля чернетки, які показуються на сторінці:
  "open_questions": ["…"], "how_built": ["…"], "subtitle": "…"
"""
from __future__ import annotations

import calendar
import csv
import html
import json
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from validate import check  # noqa: E402

T = {
    "en": dict(title="Schedule", people="people", weekday="per weekday", weekend="per weekend day",
               spw="shifts per person", gaps="unfilled slots", total="Shifts", split="day / eve / night",
               wish="Wishes", perday="On shift", oq="Open questions", hb="How it was built",
               none="Nothing open.", foot="Draft for manual review. Nothing was written to {system}.",
               sub="Draft from wishes and previous months · nothing was written to {system}",
               dows="Mo Tu We Th Fr Sa Su", missing="missing", vacwork="works during vacation",
               errs="Rule check", ok="all rules met", months=list(calendar.month_name)),
    "uk": dict(title="Графік", people="людей", weekday="у будній день", weekend="у вихідний",
               spw="змін на людину", gaps="незакритих слотів", total="Змін", split="день / веч / ніч",
               wish="Побажання", perday="На зміні", oq="Що лишилось вирішити", hb="Як будувався",
               none="Нічого не лишилось.", foot="Чернетка для ручної перевірки. У {system} нічого не записано.",
               sub="Чернетка за побажаннями й минулими місяцями · у {system} нічого не записано",
               dows="Пн Вт Ср Чт Пт Сб Нд", missing="бракує", vacwork="працює у відпустці",
               errs="Перевірка правил", ok="усі правила дотримано",
               months=["", "Січень", "Лютий", "Березень", "Квітень", "Травень", "Червень", "Липень",
                       "Серпень", "Вересень", "Жовтень", "Листопад", "Грудень"]),
    "ru": dict(title="График", people="человек", weekday="в будний день", weekend="в выходной",
               spw="смен на человека", gaps="незакрытых слотов", total="Смен", split="день / веч / ночь",
               wish="Пожелания", perday="На смене", oq="Что осталось решить", hb="Как строился",
               none="Ничего не осталось.", foot="Черновик для ручной проверки. В {system} ничего не записано.",
               sub="Черновик по пожеланиям и прошлым месяцам · в {system} ничего не записано",
               dows="Пн Вт Ср Чт Пт Сб Вс", missing="не хватает", vacwork="работает в отпуске",
               errs="Проверка правил", ok="все правила соблюдены",
               months=["", "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь", "Июль",
                       "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"]),
}

# Кольори за типом зміни: (світла тема фон, текст), (темна тема фон, текст)
KIND_COLORS = {
    "day":     [("#dbe8ff", "#1d3f8a"), ("#c9dcff", "#1d3f8a"), ("#b6cffc", "#173375")],
    "evening": [("#ffe7c7", "#7a4300"), ("#ffd9a8", "#6b3a00"), ("#ffcb8a", "#5e3300")],
    "night":   [("#e6dcff", "#45238f"), ("#d6c7ff", "#3b1d7d")],
    "other":   [("#d9f2e4", "#1d5c3a"), ("#c5ead5", "#174d30")],
}


def esc(s) -> str:
    return html.escape(str(s if s is not None else ""))


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = {a.split("=")[0]: (a.split("=", 1)[1] if "=" in a else True) for a in sys.argv[1:] if a.startswith("--")}
    # підтримка і «--lang uk», і «--lang=uk»
    argv = sys.argv[1:]
    for k in ("--lang", "--out"):
        if k in argv and argv.index(k) + 1 < len(argv):
            opts[k] = argv[argv.index(k) + 1]
            if opts[k] in args:
                args.remove(opts[k])
    if len(args) != 2:
        print(__doc__)
        return 2
    rules = json.load(open(args[0], encoding="utf-8"))
    sched = json.load(open(args[1], encoding="utf-8"))
    t = T.get(str(opts.get("--lang", "en")), T["en"])
    out_dir = str(opts.get("--out") or os.path.dirname(os.path.abspath(args[1])))
    res = check(rules, sched)

    shifts = rules.get("shifts") or {}
    off_codes = rules.get("off_codes") or {}
    system = rules.get("system") or "CRM"
    y, m = map(int, sched["month"].split("-"))
    nd = calendar.monthrange(y, m)[1]
    dows = t["dows"].split()
    dtypes = res["day_types"]

    # Кольори кодів: у межах типу — по черзі відтінки
    colors, used = {}, {}
    for code, s in shifts.items():
        k = s.get("kind", "other") if s.get("kind") in KIND_COLORS else "other"
        pal = KIND_COLORS[k]
        colors[code] = pal[used.get(k, 0) % len(pal)]
        used[k] = used.get(k, 0) + 1

    warn_people = {i["who"] for i in res["issues"] if "day off" in i["msg"] or "asked" in i["msg"]}
    err_by_cell = {}
    for i in res["issues"]:
        if i["who"] != "—" and i["day"]:
            err_by_cell.setdefault((i["who"], i["day"]), []).append(i["msg"])

    # Підсумки по днях і потреба
    cov = rules.get("coverage") or {}
    def need(d):
        dt = dtypes[d]
        return cov.get(dt) or cov.get("weekend" if dt == "holiday" else "weekday") or {}

    # --- таблиця
    head = "".join(
        f'<th class="d {"we" if dtypes[d] != "weekday" else ""}"><span>{d}</span><small>{dows[date(y, m, d).weekday()]}</small></th>'
        for d in range(1, nd + 1))
    rows = []
    by_name = {p["name"]: p for p in res["people"]}
    for a in sched.get("agents") or []:
        days = {int(k): v for k, v in (a.get("days") or {}).items()}
        vw = set(a.get("vac_work") or [])
        cells = []
        for d in range(1, nd + 1):
            c = days.get(d, "")
            cls = ["c", "we" if dtypes[d] != "weekday" else ""]
            tip = shifts.get(c, {}).get("label") or off_codes.get(c, "") or ""
            style = ""
            if c in shifts:
                bg, fg = colors[c]
                style = f' style="--bg:{bg};--fg:{fg}"'
                cls.append("sh")
                if d in vw:
                    cls.append("vw"); tip += f" · {t['vacwork']}"
            elif c:
                cls.append("off-" + ("vac" if "vac" in (off_codes.get(c, "") + c).lower() or "відп" in off_codes.get(c, "").lower() or "отп" in off_codes.get(c, "").lower() else "x"))
            errs = err_by_cell.get((a["name"], d))
            if errs:
                cls.append("err"); tip += " ⚠ " + "; ".join(errs)
            cells.append(f'<td class="{" ".join(x for x in cls if x)}"{style} title="{esc(tip)}">{esc(c)}</td>')
        p = by_name.get(a["name"], {"shifts": 0, "by_kind": {}})
        bk = p["by_kind"]
        split = f'{bk.get("day", 0)} / {bk.get("evening", 0)} / {bk.get("night", 0)}'
        mark = '<span class="bad">⚠</span>' if a["name"] in warn_people else '<span class="good">✓</span>'
        note = f'<small>{esc(a["note"])}</small>' if a.get("note") else ""
        rows.append(f'<tr><th class="nm"><b>{esc(a["name"])}</b>{note}</th>'
                    f'{"".join(cells)}<td class="sum">{p["shifts"]}</td><td class="sum s2">{split}</td><td class="sum">{mark}</td></tr>')

    foot = []
    for d in range(1, nd + 1):
        have = res["per_day"][d]
        req = need(d)
        miss = [f"{code} {have.get(code, 0)}/{n}" for code, n in req.items() if have.get(code, 0) < n]
        tip = ", ".join(f"{c}: {n}" for c, n in sorted(have.items())) + (f" · {t['missing']}: {', '.join(miss)}" if miss else "")
        foot.append(f'<td class="tot{" gap" if miss else ""}" title="{esc(tip)}">{sum(have.values())}</td>')

    # --- KPI
    wd = [sum(res["per_day"][d].values()) for d in range(1, nd + 1) if dtypes[d] == "weekday"]
    we = [sum(res["per_day"][d].values()) for d in range(1, nd + 1) if dtypes[d] != "weekday"]
    rng = lambda xs: (f"{min(xs)}–{max(xs)}" if xs and min(xs) != max(xs) else (str(xs[0]) if xs else "—"))
    spp = [p["shifts"] for p in res["people"]]
    kpis = [(len(sched.get("agents") or []), t["people"]), (rng(wd), t["weekday"]),
            (rng(we), t["weekend"]), (rng(spp), t["spw"]), (res["unfilled_slots"], t["gaps"])]

    legend = "".join(f'<span class="lg"><i style="--bg:{colors[c][0]};--fg:{colors[c][1]}">{esc(c)}</i>{esc(s.get("label") or (s.get("start","") + "–" + s.get("end","")))}</span>'
                     for c, s in shifts.items())
    legend += "".join(f'<span class="lg"><i class="off-{"vac" if "vac" in (c + v).lower() or "відп" in v.lower() or "отп" in v.lower() else "x"}">{esc(c) or "·"}</i>{esc(v)}</span>'
                      for c, v in off_codes.items() if c)
    legend += f'<span class="lg"><i class="vwk">✱</i>{esc(t["vacwork"])}</span>'

    rule_issues = [i for i in res["issues"] if not i["msg"].endswith("(over)")]
    oq = list(sched.get("open_questions") or [])
    issues_html = "".join(f'<li><b>{"⛔" if i["level"] == "ERROR" else "⚠"}</b> {esc(str(i["day"]) + ". " if i["day"] else "")}{esc("" if i["who"] == "—" else i["who"] + ": ")}{esc(i["msg"])}</li>' for i in rule_issues[:60])
    more = f"<li>… +{len(rule_issues) - 60}</li>" if len(rule_issues) > 60 else ""

    month_name = t["months"][m]
    page = f"""<!doctype html><html lang="{esc(opts.get('--lang', 'en'))}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(t['title'])} — {esc(month_name)} {y}</title>
<style>
:root{{--bg0:#f6f7f9;--card:#fff;--ink:#1b1f24;--muted:#5f6b7a;--line:#e3e7ec;--we:#f0f2f5;--gap:#fde2e1;--gapfg:#9b1c1c;--good:#1f7a4a;--bad:#b45309;--vac:#e3f4ea;--vacfg:#1d5c3a;--x:#eceff3;--xfg:#5f6b7a}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg0:#121418;--card:#1b1e24;--ink:#e8ebef;--muted:#9aa5b1;--line:#2c313a;--we:#20242b;--gap:#4a1f1f;--gapfg:#ffb4b4;--good:#6fd19c;--bad:#f5b35c;--vac:#1e3a2b;--vacfg:#a6e3c0;--x:#2a2f37;--xfg:#9aa5b1}}}}
:root[data-theme="dark"]{{--bg0:#121418;--card:#1b1e24;--ink:#e8ebef;--muted:#9aa5b1;--line:#2c313a;--we:#20242b;--gap:#4a1f1f;--gapfg:#ffb4b4;--good:#6fd19c;--bad:#f5b35c;--vac:#1e3a2b;--vacfg:#a6e3c0;--x:#2a2f37;--xfg:#9aa5b1}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg0);color:var(--ink);font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}}
.wrap{{max-width:1500px;margin:0 auto;padding:24px 16px 40px}}
h1{{margin:0;font-size:26px}}.sub{{color:var(--muted);margin:4px 0 18px}}
.kpis{{display:flex;flex-wrap:wrap;gap:10px;margin-bottom:14px}}.kpi{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:10px 14px;min-width:120px}}
.kpi b{{display:block;font-size:22px}}.kpi span{{color:var(--muted);font-size:12px}}.kpi.alert b{{color:var(--gapfg)}}
.legend{{display:flex;flex-wrap:wrap;gap:8px 14px;margin:6px 0 14px;font-size:12px;color:var(--muted)}}
.lg{{display:inline-flex;align-items:center;gap:6px}}.lg i{{font-style:normal;font-weight:600;font-size:11px;min-width:30px;text-align:center;padding:2px 6px;border-radius:6px;background:var(--bg);color:var(--fg)}}
.scroll{{overflow-x:auto;background:var(--card);border:1px solid var(--line);border-radius:12px}}
table{{border-collapse:separate;border-spacing:0;width:max-content;min-width:100%}}
th,td{{border-bottom:1px solid var(--line);padding:0;text-align:center}}
thead th{{position:sticky;top:0;background:var(--card);font-weight:600;font-size:12px;padding:6px 2px}}
th.d span{{display:block}}th.d small{{display:block;color:var(--muted);font-weight:400;font-size:10px}}
.we{{background:var(--we)}}thead th.we{{background:var(--we)}}
.nm{{position:sticky;left:0;z-index:1;background:var(--card);text-align:left;padding:6px 12px;min-width:170px;border-right:1px solid var(--line)}}
.nm b{{display:block;font-weight:600}}.nm small{{display:block;color:var(--muted);font-weight:400;font-size:11px;max-width:220px}}
thead .nm{{z-index:2}}
td.c{{width:38px;min-width:38px;height:34px;font-size:11px;font-weight:600}}
td.sh{{background:var(--bg);color:var(--fg);border:2px solid var(--card)}}
td.off-vac{{background:var(--vac);color:var(--vacfg);border:2px solid var(--card)}}
td.off-x{{background:var(--x);color:var(--xfg);border:2px solid var(--card)}}
td.vw{{box-shadow:inset 0 0 0 2px var(--vacfg)}}.lg i.vwk{{background:var(--card);color:var(--vacfg);box-shadow:inset 0 0 0 2px var(--vacfg)}}
.lg i.off-vac{{background:var(--vac);color:var(--vacfg)}}.lg i.off-x{{background:var(--x);color:var(--xfg)}}
td.err{{outline:2px solid var(--gapfg);outline-offset:-3px}}
td.sum{{padding:0 10px;font-weight:600;white-space:nowrap}}td.s2{{color:var(--muted);font-weight:400;font-size:12px}}
.good{{color:var(--good)}}.bad{{color:var(--bad)}}
tfoot td,tfoot th{{border-bottom:0;font-weight:600;font-size:12px;height:32px}}tfoot .gap{{background:var(--gap);color:var(--gapfg)}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:14px;margin-top:16px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 18px}}.card h2{{font-size:16px;margin:0 0 8px}}
.card ul{{margin:0;padding-left:18px}}.card li{{margin:3px 0}}.card h3{{font-size:13px;color:var(--muted);margin:12px 0 4px}}
details{{margin-top:10px}}summary{{cursor:pointer;color:var(--muted);font-size:13px}}
footer{{color:var(--muted);font-size:12px;margin-top:18px}}
</style></head><body><div class="wrap">
<h1>{esc(t['title'])} — {esc(month_name)} {y}</h1>
<p class="sub">{esc(sched.get('subtitle') or t['sub'].format(system=system))}{(' · ' + esc(rules.get('team'))) if rules.get('team') else ''}</p>
<div class="kpis">{''.join(f'<div class="kpi{" alert" if (lbl == t["gaps"] and str(v) != "0") else ""}"><b>{esc(v)}</b><span>{esc(lbl)}</span></div>' for v, lbl in kpis)}</div>
<div class="legend">{legend}</div>
<div class="scroll"><table>
<thead><tr><th class="nm"></th>{head}<th>{esc(t['total'])}</th><th>{esc(t['split'])}</th><th>{esc(t['wish'])}</th></tr></thead>
<tbody>{''.join(rows)}</tbody>
<tfoot><tr><th class="nm">{esc(t['perday'])}</th>{''.join(foot)}<td></td><td></td><td></td></tr></tfoot>
</table></div>
<div class="cards">
<div class="card"><h2>{esc(t['oq'])}</h2>{('<ul>' + ''.join(f'<li>{esc(q)}</li>' for q in oq) + '</ul>') if oq else ('' if rule_issues else '<p>' + esc(t['none']) + '</p>')}
{('<details><summary>' + esc(t['errs']) + f' · {len(rule_issues)}</summary><ul>' + issues_html + more + '</ul></details>') if rule_issues else '<p class="good">✓ ' + esc(t['errs']) + ': ' + esc(t['ok']) + '</p>'}</div>
<div class="card"><h2>{esc(t['hb'])}</h2><ul>{''.join(f'<li>{esc(h)}</li>' for h in sched.get('how_built') or [])}</ul></div>
</div>
<footer>{esc(t['foot'].format(system=system))}</footer>
</div></body></html>"""

    os.makedirs(out_dir, exist_ok=True)
    base = os.path.join(out_dir, sched["month"])
    open(base + ".html", "w", encoding="utf-8").write(page)
    # CSV: рядок на людину, стовпець на день — для імпорту/копіювання в CRM або Excel
    with open(base + ".csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["name"] + [date(y, m, d).isoformat() for d in range(1, nd + 1)] + ["shifts"])
        for a in sched.get("agents") or []:
            days = {int(k): v for k, v in (a.get("days") or {}).items()}
            w.writerow([a["name"]] + [days.get(d, "") for d in range(1, nd + 1)]
                       + [by_name.get(a["name"], {}).get("shifts", 0)])
    print(f"{base}.html\n{base}.csv\n{res['errors']} errors, {res['warnings']} warnings, {res['unfilled_slots']} unfilled slots")
    return 0


if __name__ == "__main__":
    sys.exit(main())
