"""Build docs/index.html (GitHub Pages) from data/inputs.json: interactive, dependency-free, accessible."""
import html
import json
import pathlib
import shutil

from bridge import bridge, metrics
from content import QUESTION, TITLE_LINES

ROOT = pathlib.Path(__file__).resolve().parent
DOCS = ROOT / "docs"
DOCS.mkdir(exist_ok=True)
CO = json.loads((ROOT / "data" / "inputs.json").read_text())["companies"]
CNAME = {"Uber": "MAPCs", "Lyft": "Active Riders"}
SRC_NUM = {"Uber": 1, "Lyft": 2}
YMIN, YMAX = -8, 27
esc = html.escape


def usd(v, d=0):
    return f"{'+' if v >= 0 else '-'}${abs(v):,.{d}f}M"


def chart_svg(name):
    b = bridge(CO[name])
    vol, sp = b["volume_pct"], b["spend_pct"]
    W, H, L, R, T, B = 520, 300, 46, 10, 30, 56
    y = lambda v: T + (YMAX - v) / (YMAX - YMIN) * (H - T - B)
    xs = [L + (W - L - R) * (i + 0.5) / 4 for i in range(4)]
    bars = [(0, 0, "#374151"), (0, vol, "#2f855a" if vol >= 0 else "#c0392b"),
            (vol, sp, "#2f855a" if sp >= 0 else "#c0392b"), (0, vol + sp, "#374151")]
    cats = ["Q4 2024 base", "Customers", "Spend per customer", "Revenue change"]
    subs = ["", f"{b['c1']-b['c0']:+.1f}M {CNAME[name]}", f"{b['s1']-b['s0']:+.2f} $ each", ""]
    pct = ["0%", f"{vol:+.1f}%", f"{sp:+.1f}%", f"{vol+sp:+.1f}%"]
    dol = ["", usd(b["volume"]), usd(b["spend"]), usd(b["r1"] - b["r0"])]
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-labelledby="t-{name} d-{name}">',
           f'<title id="t-{name}">{name} revenue bridge</title>',
           f'<desc id="d-{name}">{name} revenue changed {vol+sp:+.1f}% from Q4 2024 to Q4 2025: customers contributed {vol:+.1f} percentage points '
           f'and revenue per customer {sp:+.1f} percentage points.</desc>']
    for g in (0, 10, 20):
        out.append(f'<line x1="{L}" x2="{W-R}" y1="{y(g):.1f}" y2="{y(g):.1f}" class="grid{" zero" if g == 0 else ""}"/>'
                   f'<text x="{L-6}" y="{y(g)+4:.1f}" class="ax" text-anchor="end">{"0" if g == 0 else f"+{g}%"}</text>')
    for i, ((base, h, col), x) in enumerate(zip(bars, xs)):
        top, bot = max(base, base + h), min(base, base + h)
        hh = max(y(bot) - y(top), 2)
        out.append(f'<rect x="{x-34:.1f}" y="{y(top):.1f}" width="68" height="{hh:.1f}" fill="{col}" rx="2"/>')
        neg = h < 0
        ly = (y(bot) + 14) if neg else (y(top) - (30 if dol[i] else 8))
        out.append(f'<text x="{x:.1f}" y="{ly:.1f}" text-anchor="middle" class="lab">{pct[i]}</text>')
        if dol[i]:
            out.append(f'<text x="{x:.1f}" y="{ly+14:.1f}" text-anchor="middle" class="lab2">{dol[i]}</text>')
        out.append(f'<text x="{x:.1f}" y="{H-B+18}" text-anchor="middle" class="cat">{cats[i]}</text>')
        if subs[i]:
            out.append(f'<text x="{x:.1f}" y="{H-B+32}" text-anchor="middle" class="sub">{subs[i]}</text>')
    out.append("</svg>")
    return "".join(out)


def dialog(name):
    c, b, m = CO[name], bridge(CO[name]), metrics(CO[name])
    f = lambda v, d=0: f"{v:,.{d}f}"
    rows = [("Customers, millions (" + CNAME[name] + ")", f(b["c0"], 1), f(b["c1"], 1)),
            ("Revenue, $M", f(b["r0"], 1), f(b["r1"], 1)),
            ("Revenue per customer, $", f(b["s0"], 2), f(b["s1"], 2)),
            ("Gross bookings, $M", f(c["gross_bookings_musd"]["prior"], 1), f(c["gross_bookings_musd"]["current"], 1)),
            ("Gross bookings per customer, $", f(m["gb_per_customer"]["prior"], 2), f(m["gb_per_customer"]["current"], 2)),
            ("Revenue as % of gross bookings", f"{m['take_rate']['prior']*100:.1f}%", f"{m['take_rate']['current']*100:.1f}%")]
    trs = "".join(f"<tr><td>{esc(a)}</td><td>{x}</td><td>{z}</td></tr>" for a, x, z in rows)
    printed = "".join(f"<li><code>{esc(r)}</code></li>" for r in c["source"]["rows_as_printed"])
    extra = ""
    if "revenue_adjustment_musd" in c:
        adj, ma = bridge(c, adjusted=True), metrics(c, adjusted=True)
        extra = (f'<p class="note"><strong>One-time item.</strong> {esc(c["revenue_adjustment_note"])} Adding it back gives revenue of '
                 f'${adj["r1"]:,.1f}M ({ma["revenue"]["growth"]*100:+.1f}%) and a spend effect of {usd(adj["spend"], 1)}, still negative, '
                 f'so the conclusion does not depend on it.</p>')
    return f'''<dialog id="dlg-{name}" aria-labelledby="dh-{name}">
<div class="dhead"><h2 id="dh-{name}">{name}: follow the numbers</h2><button class="close" data-close aria-label="Close">Close &times;</button></div>
<p class="meta">{esc(c["customer_metric"])} &middot; Q4 2024 to Q4 2025 &middot; <a href="{esc(c["source"]["url"])}" target="_blank" rel="noopener">Earnings release [{SRC_NUM[name]}] &#8599;</a></p>
<table><thead><tr><th>Metric</th><th>Q4 2024</th><th>Q4 2025</th></tr></thead><tbody>{trs}</tbody></table>
<div class="calc">
<p><strong>Customers:</strong> ({b["c1"]:g} &minus; {b["c0"]:g}) &times; ${b["s0"]:,.2f} = {usd(b["volume"], 1)} ({b["volume_pct"]:+.1f}% of Q4 2024 revenue)</p>
<p><strong>Spend per customer:</strong> {b["c1"]:g} &times; (${b["s1"]:,.2f} &minus; ${b["s0"]:,.2f}) = {usd(b["spend"], 1)} ({b["spend_pct"]:+.1f}%)</p>
<p><strong>Check:</strong> {usd(b["volume"], 1)} and {usd(b["spend"], 1)} sum to {usd(b["volume"]+b["spend"], 1)}; reported change = ${b["r1"]:,.1f}M &minus; ${b["r0"]:,.1f}M = {usd(b["r1"]-b["r0"], 1)}</p>
</div>{extra}
<p class="note">Rows as printed in the release:</p><ul class="rows">{printed}</ul>
</dialog>'''


def card(name):
    b, m = bridge(CO[name]), metrics(CO[name])
    return f'''<section class="card" aria-label="{name}">
<div class="chead"><div><h2>{name}</h2>
<p class="range">${b["r0"]:,.1f}M &rarr; ${b["r1"]:,.1f}M &middot; {m["revenue"]["growth"]*100:+.1f}%</p>
<p class="small">{CNAME[name]} {m["customers"]["growth"]*100:+.1f}% &middot; revenue per customer {m["revenue_per_customer"]["growth"]*100:+.1f}%</p></div>
<button class="inspect" data-open="dlg-{name}">Inspect numbers &#8599;</button></div>
<p class="small">Change in revenue vs Q4 2024, as % of Q4 2024 revenue; same scale in both charts.</p>
{chart_svg(name)}</section>'''


def page():
    bu, bl, ml, mu = bridge(CO["Uber"]), bridge(CO["Lyft"]), metrics(CO["Lyft"]), metrics(CO["Uber"])
    ta = metrics(CO["Lyft"], adjusted=True)["take_rate"]["current"]
    title = " ".join(TITLE_LINES)
    desc = "Uber vs Lyft, Q4 2025 vs Q4 2024: a revenue bridge splitting each company's revenue change into customers and spend per customer, from their own earnings releases."
    return f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Uber vs Lyft: Q4 2025 revenue bridge</title><meta name="description" content="{esc(desc)}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:image" content="cover.png"><link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 32 32%27%3E%3Crect width=%2732%27 height=%2732%27 rx=%276%27 fill=%27%231f2a37%27/%3E%3Crect x=%277%27 y=%2716%27 width=%276%27 height=%279%27 fill=%27%232f855a%27/%3E%3Crect x=%2713%27 y=%279%27 width=%276%27 height=%2716%27 fill=%27%232f855a%27/%3E%3Crect x=%2719%27 y=%2713%27 width=%276%27 height=%2712%27 fill=%27%23c0392b%27/%3E%3C/svg%3E">
<style>
:root{{--ink:#1f2a37;--muted:#5b6472;--bg:#f4f3ee;--card:#fff;--hl:#e4eee8;--line:#d9dde3;--g:#2f855a;--r:#c0392b}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}}
main{{max-width:1080px;margin:0 auto;padding:28px 20px 48px}}
.head{{background:var(--hl);padding:22px 26px;border-radius:12px}}
.eyebrow{{font-size:.8rem;letter-spacing:.06em;text-transform:uppercase;color:#2d6a4f;font-weight:600;margin:0 0 8px}}
h1{{font-size:clamp(1.4rem,3.2vw,2.1rem);line-height:1.25;margin:0 0 8px}}.head p{{margin:0;color:var(--muted)}}
.cards{{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin:18px 0}}
.card{{background:var(--card);border-radius:12px;padding:18px 18px 8px}}
.chead{{display:flex;justify-content:space-between;gap:12px;align-items:flex-start;min-height:96px}}
h2{{margin:0;font-size:1.35rem}}.range{{margin:2px 0 0;color:var(--g);font-weight:600;font-size:1.02rem;white-space:nowrap}}.small{{margin:2px 0 6px;color:var(--muted);font-size:.85rem}}
button{{font:inherit;cursor:pointer}}
.inspect{{background:var(--hl);color:#1d5a40;border:0;border-radius:8px;padding:8px 12px;font-weight:600;white-space:nowrap}}
.inspect:hover,.close:hover{{background:#d3e6dc}}button:focus-visible,a:focus-visible{{outline:3px solid #1d5a40;outline-offset:2px}}
svg{{width:100%;height:auto;display:block}}.grid{{stroke:#e5e7eb}}.grid.zero{{stroke:var(--ink)}}
.ax{{font-size:11px;fill:var(--muted)}}.lab{{font-size:14px;font-weight:700;fill:var(--ink)}}.lab2{{font-size:12px;font-weight:600;fill:var(--ink)}}
.cat{{font-size:11.5px;fill:var(--ink);font-weight:600}}.sub{{font-size:10.5px;fill:var(--muted)}}
.insights{{display:grid;grid-template-columns:repeat(3,1fr);gap:22px;margin:26px 4px}}
.insights .k{{font-size:.78rem;letter-spacing:.06em;color:#2d6a4f;font-weight:700;margin:0}}.insights h3{{margin:4px 0;font-size:1.15rem;line-height:1.3}}.insights p{{margin:0;color:var(--muted)}}
.question{{background:var(--hl);border-radius:10px;padding:16px 20px;font-weight:600}}.question span{{font-size:.78rem;letter-spacing:.06em;color:#2d6a4f;text-transform:uppercase;margin-right:8px}}
.foot{{margin-top:20px;font-size:.82rem;color:var(--muted)}}.foot p{{margin:4px 0}}.foot a{{color:#1d5a40}}
.links{{margin-top:14px;display:flex;gap:16px;flex-wrap:wrap;font-size:.9rem}}.links a{{color:#1d5a40;font-weight:600}}
dialog{{border:0;border-radius:14px;max-width:720px;width:calc(100% - 32px);padding:22px 24px;color:var(--ink)}}dialog::backdrop{{background:rgba(15,23,32,.55)}}
.dhead{{display:flex;justify-content:space-between;align-items:center;gap:12px}}.dhead h2{{font-size:1.5rem}}
.close{{background:var(--hl);border:0;border-radius:8px;padding:8px 12px;font-weight:600}}
.meta{{color:var(--muted);margin:6px 0 12px}}.meta a{{color:#1d5a40}}
table{{width:100%;border-collapse:collapse;font-size:.95rem}}th,td{{padding:9px 10px;border-bottom:1px solid var(--line);text-align:right}}th:first-child,td:first-child{{text-align:left}}thead th{{background:#eef3f0}}
.calc{{background:#eef3f0;border-radius:8px;padding:6px 14px;margin:14px 0;font-variant-numeric:tabular-nums}}.calc p{{margin:8px 0}}
.note{{color:var(--muted);font-size:.9rem}}.rows{{margin:4px 0 0;padding-left:18px;font-size:.8rem;color:var(--muted)}}code{{font:inherit;word-break:break-word}}
@media(max-width:820px){{.cards,.insights{{grid-template-columns:1fr}}.chead{{flex-direction:column}}}}
@media(prefers-reduced-motion:no-preference){{dialog[open]{{animation:f .15s ease-out}}@keyframes f{{from{{opacity:0;transform:translateY(6px)}}}}}}
</style></head><body><main>
<header class="head"><p class="eyebrow">A revenue comparison / Uber + Lyft</p><h1>{esc(title)}</h1>
<p>Revenue, Q4 2025 vs Q4 2024, split into customers and spend per customer. Built only from each company's own earnings release.</p></header>
<div class="cards">{card("Uber")}{card("Lyft")}</div>
<div class="insights">
<div><p class="k">01 CUSTOMERS</p><h3>Both grew about 18%</h3><p>Uber {mu["customers"]["growth"]*100:+.1f}%, Lyft {ml["customers"]["growth"]*100:+.1f}%. That added {bu["volume_pct"]:.1f} and {bl["volume_pct"]:.1f} points of revenue growth. [1,2]</p></div>
<div><p class="k">02 SPEND PER CUSTOMER</p><h3>Uber's rose, Lyft's fell</h3><p>Revenue per customer {mu["revenue_per_customer"]["growth"]*100:+.1f}% at Uber vs {ml["revenue_per_customer"]["growth"]*100:+.1f}% at Lyft, which took back {-bl["spend_pct"]:.1f} points of growth. [1,2]</p></div>
<div><p class="k">03 SHARE OF BOOKINGS</p><h3>Lyft's riders did not spend less</h3><p>Gross bookings per rider were {ml["gb_per_customer"]["growth"]*100:+.1f}%, but Lyft's revenue share of bookings fell {ml["take_rate"]["prior"]*100:.1f}% to {ml["take_rate"]["current"]*100:.1f}% ({ta*100:.1f}% excluding a ${CO["Lyft"]["revenue_adjustment_musd"]}M reserve item). Context, not a cause. [2]</p></div>
</div>
<div class="question"><span>A question to ask next</span>{esc(QUESTION)}</div>
<div class="foot">
<p>Scope: quarterly revenue, Q4 2025 vs Q4 2024. Customers = change in customers x prior-year revenue per customer; spend per customer = change in revenue per customer x current-year customers; the two sum exactly to the reported change. Uber counts Monthly Active Platform Consumers (monthly), Lyft counts Active Riders (unique riders in the quarter), so customer counts are not like-for-like across companies.</p>
<p>[1] <a href="{esc(CO["Uber"]["source"]["url"])}" target="_blank" rel="noopener">{esc(CO["Uber"]["source"]["document"])}</a></p>
<p>[2] <a href="{esc(CO["Lyft"]["source"]["url"])}" target="_blank" rel="noopener">{esc(CO["Lyft"]["source"]["document"])}</a></p></div>
<div class="links"><a href="Uber%20vs%20Lyft%20Revenue%20Bridge%20Q4%202025.pdf">Download the one-slide PDF</a><a href="https://github.com/poluru155/uber-lyft-revenue-bridge">Source code and data</a></div>
</main>{dialog("Uber")}{dialog("Lyft")}
<script>
document.querySelectorAll("[data-open]").forEach(b=>b.addEventListener("click",()=>document.getElementById(b.dataset.open).showModal()));
document.querySelectorAll("dialog").forEach(d=>{{d.addEventListener("click",e=>{{if(e.target===d||e.target.hasAttribute("data-close"))d.close()}})}});
</script></body></html>'''


if __name__ == "__main__":
    (DOCS / "index.html").write_text(page(), encoding="utf-8")
    shutil.copy(ROOT / "output" / "Uber vs Lyft Revenue Bridge Q4 2025.pdf", DOCS)
    shutil.copy(ROOT / "output" / "cover.png", DOCS)
    (DOCS / ".nojekyll").write_text("")
    print("built docs/", sorted(p.name for p in DOCS.iterdir()))
