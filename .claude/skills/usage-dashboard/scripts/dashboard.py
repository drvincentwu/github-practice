#!/usr/bin/env python3
"""Claude & ChatGPT 用量儀表板：抓 API 用量、讀手動填的訂閱額度，輸出單一 HTML。"""
import argparse
import html
import json
import os
import random
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

UA = "usage-dashboard/1.0"


def http_get(url, headers):
    req = urllib.request.Request(url, headers={**headers, "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:200]
        raise RuntimeError(f"HTTP {e.code}: {body}")
    except Exception as e:  # 網路被擋、逾時等
        raise RuntimeError(str(e))


def day_key(ts):
    if isinstance(ts, (int, float)):
        return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d")
    return str(ts)[:10]


def fetch_anthropic(key, days):
    h = {"x-api-key": key, "anthropic-version": "2023-06-01"}
    start = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT00:00:00Z")
    tokens, cost = {}, {}
    page = None
    for _ in range(10):
        q = {"starting_at": start, "bucket_width": "1d", "limit": str(min(days, 31))}
        if page:
            q["page"] = page
        d = http_get("https://api.anthropic.com/v1/organizations/usage_report/messages?"
                     + urllib.parse.urlencode(q), h)
        for b in d.get("data", []):
            n = 0
            for r in b.get("results", []):
                cc = r.get("cache_creation") or {}
                n += (r.get("uncached_input_tokens", 0) + r.get("cache_read_input_tokens", 0)
                      + r.get("output_tokens", 0) + sum(v for v in cc.values() if isinstance(v, int)))
            tokens[day_key(b["starting_at"])] = tokens.get(day_key(b["starting_at"]), 0) + n
        page = d.get("next_page")
        if not (d.get("has_more") and page):
            break
    page = None
    for _ in range(10):
        q = {"starting_at": start, "bucket_width": "1d", "limit": str(min(days, 31))}
        if page:
            q["page"] = page
        d = http_get("https://api.anthropic.com/v1/organizations/cost_report?"
                     + urllib.parse.urlencode(q), h)
        for b in d.get("data", []):
            k = day_key(b["starting_at"])
            cost[k] = cost.get(k, 0) + sum(float(r.get("amount", 0)) for r in b.get("results", [])) / 100
        page = d.get("next_page")
        if not (d.get("has_more") and page):
            break
    return tokens, cost


def fetch_openai(key, days):
    h = {"Authorization": f"Bearer {key}"}
    start = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp())
    tokens, cost = {}, {}
    page = None
    for _ in range(10):
        q = {"start_time": str(start), "bucket_width": "1d", "limit": str(min(days, 31))}
        if page:
            q["page"] = page
        d = http_get("https://api.openai.com/v1/organization/usage/completions?"
                     + urllib.parse.urlencode(q), h)
        for b in d.get("data", []):
            k = day_key(b["start_time"])
            tokens[k] = tokens.get(k, 0) + sum(
                r.get("input_tokens", 0) + r.get("output_tokens", 0) for r in b.get("results", []))
        page = d.get("next_page")
        if not (d.get("has_more") and page):
            break
    page = None
    for _ in range(10):
        q = {"start_time": str(start), "bucket_width": "1d", "limit": str(min(days, 31))}
        if page:
            q["page"] = page
        d = http_get("https://api.openai.com/v1/organization/costs?" + urllib.parse.urlencode(q), h)
        for b in d.get("data", []):
            k = day_key(b["start_time"])
            cost[k] = cost.get(k, 0) + sum(
                float((r.get("amount") or {}).get("value", 0)) for r in b.get("results", []))
        page = d.get("next_page")
        if not (d.get("has_more") and page):
            break
    return tokens, cost


def demo(days):
    rnd = random.Random(7)
    t, c = {}, {}
    for i in range(days):
        k = (datetime.now(timezone.utc) - timedelta(days=days - 1 - i)).strftime("%Y-%m-%d")
        t[k] = rnd.randint(50_000, 900_000)
        c[k] = round(t[k] / 1e6 * 6, 2)
    return t, c


def fmt_tokens(n):
    return f"{n/1e6:.2f}M" if n >= 1e6 else f"{n/1e3:.1f}K" if n >= 1e3 else str(int(n))


def bar_color(p):
    return "#d64545" if p >= 85 else "#e0a030" if p >= 60 else "#3a9d6e"


def quota_html(items):
    if not items:
        return '<p class="muted">尚未提供訂閱額度（可用 --quota quota.json）</p>'
    out = []
    for q in items:
        p = max(0, min(100, float(q.get("used_pct", 0))))
        out.append(
            f'<div class="q"><div class="qh"><span>{html.escape(str(q.get("name", "")))}</span>'
            f'<span>已用 {p:.0f}%　<span class="muted">重置：{html.escape(str(q.get("resets", "—")))}</span></span></div>'
            f'<div class="track"><div class="fill" style="width:{p}%;background:{bar_color(p)}"></div></div></div>')
    return "".join(out)


def chart_html(tokens):
    if not tokens:
        return ""
    ks = sorted(tokens)
    mx = max(tokens.values()) or 1
    bars = "".join(
        f'<div class="b" title="{k}：{fmt_tokens(tokens[k])} tokens" '
        f'style="height:{max(2, tokens[k] / mx * 100):.1f}%"></div>' for k in ks)
    return f'<div class="chart">{bars}</div><div class="axis"><span>{ks[0]}</span><span>{ks[-1]}</span></div>'


def card(title, color, res, quota):
    body = quota_html(quota)
    if res["status"] == "ok":
        t, c = res["tokens"], res["cost"]
        peak = max(t, key=t.get) if t else "—"
        api = (f'<div class="kpis"><div><b>{fmt_tokens(sum(t.values()))}</b><span>tokens</span></div>'
               f'<div><b>${sum(c.values()):,.2f}</b><span>費用</span></div>'
               f'<div><b>{html.escape(peak)}</b><span>用量最高日</span></div></div>{chart_html(t)}')
    else:
        api = f'<p class="muted">API 用量：{html.escape(res["status"])}</p>'
    return (f'<section class="card" style="--c:{color}"><h2>{title}</h2>'
            f'<h3>訂閱額度</h3>{body}<h3>API 用量（近 {res["days"]} 天）</h3>{api}</section>')


CSS = """
:root{color-scheme:light dark;--bg:#f6f6f4;--fg:#1d1d1b;--card:#fff;--line:#e3e3df;--mut:#77776f}
@media(prefers-color-scheme:dark){:root{--bg:#161616;--fg:#eee;--card:#202020;--line:#333;--mut:#999}}
body{margin:0;padding:24px;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,"Noto Sans TC",sans-serif}
h1{font-size:20px;margin:0 0 4px}.sub{color:var(--mut);margin-bottom:20px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:16px}
.card{background:var(--card);border:1px solid var(--line);border-top:4px solid var(--c);border-radius:10px;padding:16px 18px}
h2{font-size:17px;margin:0 0 8px}h3{font-size:12px;letter-spacing:.06em;color:var(--mut);margin:16px 0 6px}
.muted{color:var(--mut)}.q{margin:8px 0}.qh{display:flex;justify-content:space-between;font-size:13px;margin-bottom:3px}
.track{height:10px;border-radius:5px;background:var(--line);overflow:hidden}.fill{height:100%}
.kpis{display:flex;gap:18px;flex-wrap:wrap}.kpis b{display:block;font-size:20px}.kpis span{font-size:12px;color:var(--mut)}
.chart{display:flex;align-items:flex-end;gap:2px;height:90px;margin-top:12px}
.b{flex:1;background:var(--c);opacity:.85;border-radius:2px 2px 0 0}
.axis{display:flex;justify-content:space-between;font-size:11px;color:var(--mut)}
.tag{display:inline-block;background:#e0a030;color:#000;border-radius:4px;padding:0 6px;font-size:12px;margin-left:8px}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--quota", help="訂閱額度 JSON 檔")
    ap.add_argument("--out", default="usage-dashboard.html")
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    days = max(1, min(a.days, 31))

    quota = {}
    if a.quota and os.path.exists(a.quota):
        with open(a.quota, encoding="utf-8") as f:
            quota = json.load(f)

    results = {}
    for name, env, fn in (("claude", "ANTHROPIC_ADMIN_KEY", fetch_anthropic),
                          ("chatgpt", "OPENAI_ADMIN_KEY", fetch_openai)):
        r = {"days": days, "tokens": {}, "cost": {}}
        if a.demo:
            r["tokens"], r["cost"] = demo(days)
            r["status"] = "ok"
        elif not os.environ.get(env):
            r["status"] = f"未設定 {env}"
        else:
            try:
                r["tokens"], r["cost"] = fn(os.environ[env], days)
                r["status"] = "ok"
            except RuntimeError as e:
                r["status"] = f"抓取失敗：{e}"
        results[name] = r
        print(f"[{name}] {r['status']}" + (
            f"  tokens={fmt_tokens(sum(r['tokens'].values()))}  cost=${sum(r['cost'].values()):.2f}"
            if r["status"] == "ok" else ""), file=sys.stderr)

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    tag = '<span class="tag">示範資料</span>' if a.demo else ""
    page = (f'<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>用量儀表板</title><style>{CSS}</style></head><body>'
            f'<h1>用量儀表板{tag}</h1><div class="sub">更新時間 {now}</div><div class="grid">'
            + card("Claude", "#d97757", results["claude"], quota.get("claude"))
            + card("ChatGPT", "#10a37f", results["chatgpt"], quota.get("chatgpt"))
            + '</div></body></html>')
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(page)
    print(os.path.abspath(a.out))


if __name__ == "__main__":
    main()
