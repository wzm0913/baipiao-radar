#!/usr/bin/env python3
"""baipiao-radar: track your free AI credits before they expire.

Zero-dependency, local-first. No accounts, no API keys, no scraping:
you record what you claimed, it tells you what to burn first.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import sys
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

__version__ = "0.1.0"

# Presets are starting points only; platform rules change. Verify in-app.
PRESETS = {
    "libtv": {"name": "LibTV", "unit": "积分", "daily": 20, "note": "每日登录送积分，当天清零（以平台规则为准）"},
    "kling": {"name": "可灵 Kling", "unit": "灵感值", "daily": 0, "note": "免费灵感值有到期日，过期清零"},
    "jimeng": {"name": "即梦 AI", "unit": "积分", "daily": 0, "note": "每日登录积分以平台规则为准"},
    "tongyi": {"name": "通义万相", "unit": "灵感值", "daily": 0, "note": "签到灵感值以平台规则为准"},
    "workbuddy": {"name": "WorkBuddy", "unit": "积分", "daily": 0, "note": "桌面端签到积分"},
    "doubao": {"name": "豆包", "unit": "额度", "daily": 0, "note": "活动额度有有效期"},
    "volcengine": {"name": "火山方舟", "unit": "Token", "daily": 0, "note": "免费推理额度，超量可能按量计费"},
    "tencent-tokenhub": {"name": "腾讯 TokenHub", "unit": "Token", "daily": 0, "note": "免费模型额度有有效期"},
}


@dataclass
class Entry:
    platform: str
    amount: float
    unit: str = "积分"
    expires: str = ""          # YYYY-MM-DD, empty = no expiry
    daily: float = 0           # daily check-in amount, 0 = none
    note: str = ""
    last_checkin: str = ""     # YYYY-MM-DD
    created: str = field(default_factory=lambda: date.today().isoformat())

    @property
    def days_left(self) -> int | None:
        if not self.expires:
            return None
        return (date.fromisoformat(self.expires) - date.today()).days

    @property
    def status(self) -> str:
        d = self.days_left
        if self.amount <= 0:
            return "用完"
        if d is None:
            return "长期"
        if d < 0:
            return "已过期"
        if d == 0:
            return "今天到期"
        if d <= 3:
            return "快过期"
        if d <= 7:
            return "一周内"
        return "正常"

    @property
    def urgency(self) -> float:
        """Higher = burn first. Expired/empty sink to the bottom."""
        d = self.days_left
        if self.amount <= 0 or (d is not None and d < 0):
            return -1
        if d is None:
            return 0
        return 1000 / (d + 1) + min(self.amount, 1000) / 1000


def default_db() -> Path:
    env = os.environ.get("BAIPIAO_RADAR_DB")
    if env:
        return Path(env)
    return Path.home() / ".baipiao-radar.json"


def load(db: Path) -> list[Entry]:
    if not db.exists():
        return []
    data = json.loads(db.read_text("utf-8"))
    return [Entry(**row) for row in data.get("entries", [])]


def save(db: Path, entries: list[Entry]) -> None:
    tmp = db.with_suffix(db.suffix + ".tmp")
    tmp.write_text(json.dumps({"entries": [asdict(e) for e in entries]},
                              ensure_ascii=False, indent=2), "utf-8")
    tmp.replace(db)


def fmt_amount(n: float) -> str:
    return str(int(n)) if float(n).is_integer() else str(n)


def sorted_entries(entries: list[Entry]) -> list[Entry]:
    return sorted(entries, key=lambda e: e.urgency, reverse=True)


def render_table(entries: list[Entry]) -> str:
    if not entries:
        return "还没有记录。先加一条：baipiao-radar add libtv 35 --expires 2026-12-20"
    rows = [("平台", "剩余", "到期", "状态", "备注")]
    for e in sorted_entries(entries):
        rows.append((e.platform, f"{fmt_amount(e.amount)} {e.unit}",
                     e.expires or "-", e.status, e.note))
    widths = [max(len(r[i]) for r in rows) for i in range(len(rows[0]))]
    lines = []
    for i, r in enumerate(rows):
        lines.append("  ".join(r[j].ljust(widths[j]) for j in range(len(r))))
        if i == 0:
            lines.append("  ".join("-" * w for w in widths))
    return "\n".join(lines)


def render_html(entries: list[Entry]) -> str:
    cards = []
    for e in sorted_entries(entries):
        cards.append(
            f'<div class="card"><h2>{html.escape(e.platform)}</h2>'
            f'<p class="amount">{fmt_amount(e.amount)} {html.escape(e.unit)}</p>'
            f'<p>到期：{html.escape(e.expires or "长期")} · {e.status}</p>'
            f'<p class="note">{html.escape(e.note)}</p></div>')
    return ("<!doctype html><html lang=\"zh-CN\"><meta charset=\"utf-8\">"
            "<title>白嫖雷达</title><style>body{font-family:system-ui;margin:24px}"
            ".grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px}"
            ".card{border:1px solid #ddd;border-radius:12px;padding:16px}"
            ".amount{font-size:28px;font-weight:700}.note{color:#666}</style>"
            f"<h1>白嫖雷达</h1><p>生成于 {datetime.now():%Y-%m-%d %H:%M}，先用快过期的。</p>"
            f"<div class=\"grid\">{''.join(cards)}</div></html>")


def cmd_add(args, db):
    entries = load(db)
    preset = PRESETS.get(args.platform.lower(), {})
    name = preset.get("name", args.platform)
    expires = args.expires
    if args.days is not None:
        expires = (date.today() + timedelta(days=args.days)).isoformat()
    entries.append(Entry(
        platform=name, amount=args.amount,
        unit=args.unit or preset.get("unit", "积分"),
        expires=expires or "",
        daily=args.daily if args.daily is not None else preset.get("daily", 0),
        note=args.note or preset.get("note", "")))
    save(db, entries)
    print(f"已记录：{name} {fmt_amount(args.amount)}，到期 {expires or '长期'}")


def cmd_list(args, db):
    print(render_table(load(db)))


def cmd_soon(args, db):
    entries = [e for e in load(db)
               if e.days_left is not None and 0 <= e.days_left <= args.within and e.amount > 0]
    if not entries:
        print(f"未来 {args.within} 天没有要过期的额度。")
        return
    print(f"未来 {args.within} 天到期，先用这些：")
    print(render_table(entries))


def cmd_use(args, db):
    entries = load(db)
    for e in entries:
        if e.platform.lower() == args.platform.lower() or e.platform == args.platform:
            e.amount = max(0, e.amount - args.amount)
            save(db, entries)
            print(f"{e.platform} 还剩 {fmt_amount(e.amount)} {e.unit}")
            return
    sys.exit(f"没找到平台：{args.platform}")


def cmd_checkin(args, db):
    entries = load(db)
    today = date.today().isoformat()
    done = []
    for e in entries:
        if e.daily > 0 and e.last_checkin != today:
            e.amount += e.daily
            e.last_checkin = today
            done.append(f"{e.platform} +{fmt_amount(e.daily)}")
    save(db, entries)
    print("今日签到：" + ("、".join(done) if done else "没有可签的（已签或未设每日额度）"))


def cmd_export(args, db):
    entries = load(db)
    out = Path(args.output)
    if out.suffix == ".html":
        out.write_text(render_html(entries), "utf-8")
    else:
        out.write_text(json.dumps([asdict(e) for e in entries],
                                  ensure_ascii=False, indent=2), "utf-8")
    print(f"已导出：{out}")


def cmd_presets(args, db):
    for key, p in PRESETS.items():
        print(f"{key:18} {p['name']}（{p['unit']}）{p['note']}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="baipiao-radar",
                                     description="免费 AI 额度到期雷达：先用快过期的，别让白嫖清零。")
    parser.add_argument("--db", default=None, help="数据文件路径（默认 ~/.baipiao-radar.json）")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("add", help="记录一笔免费额度")
    p.add_argument("platform", help="平台名或预设 key（见 presets）")
    p.add_argument("amount", type=float)
    p.add_argument("--expires", help="到期日 YYYY-MM-DD")
    p.add_argument("--days", type=int, help="或：多少天后到期")
    p.add_argument("--unit")
    p.add_argument("--daily", type=float, help="每日签到额度")
    p.add_argument("--note")
    p.set_defaults(fn=cmd_add)

    sub.add_parser("list", help="按紧急程度列出全部额度").set_defaults(fn=cmd_list)

    p = sub.add_parser("soon", help="只看快过期的")
    p.add_argument("--within", type=int, default=7)
    p.set_defaults(fn=cmd_soon)

    p = sub.add_parser("use", help="扣减已用额度")
    p.add_argument("platform")
    p.add_argument("amount", type=float)
    p.set_defaults(fn=cmd_use)

    sub.add_parser("checkin", help="给设了每日额度的平台记今日签到").set_defaults(fn=cmd_checkin)
    sub.add_parser("presets", help="看内置平台预设").set_defaults(fn=cmd_presets)

    p = sub.add_parser("export", help="导出 HTML 看板或 JSON")
    p.add_argument("output")
    p.set_defaults(fn=cmd_export)

    args = parser.parse_args(argv)
    db = Path(args.db) if args.db else default_db()
    args.fn(args, db)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
