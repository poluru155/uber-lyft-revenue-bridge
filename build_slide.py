"""Build the one-slide PDF and the 3:2 cover image from data/inputs.json."""
import json
import pathlib
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from bridge import bridge, metrics  # noqa: E402
from content import QUESTION, TITLE_LINES  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)
CO = json.loads((ROOT / "data" / "inputs.json").read_text())["companies"]
plt.rcParams["text.parse_math"] = False  # "$" is a currency sign here, not math
plt.rcParams["font.family"] = "DejaVu Sans"

INK, MUTED, UP, DOWN, TOT = "#1f2a37", "#5b6472", "#2f855a", "#c0392b", "#374151"
CNAME = {"Uber": "MAPCs", "Lyft": "Active Riders"}
YLIM = (-8, 27)  # one scale for both companies: % change in revenue vs Q4 2024


def usd(v):
    return f"{'+' if v >= 0 else '-'}${abs(v):,.0f}M"


def waterfall(ax, name, fs=10.5):
    b, m = bridge(CO[name]), metrics(CO[name])
    vol, sp = b["volume_pct"], b["spend_pct"]
    bars = [(0, 0, TOT), (0, vol, UP if vol >= 0 else DOWN), (vol, sp, UP if sp >= 0 else DOWN), (0, vol + sp, TOT)]
    for x, (base, h, col) in enumerate(bars):
        ax.bar(x, h if h else 0.25, bottom=base, color=col, width=0.62)
    ax.axhline(0, color=INK, lw=0.8)
    labels = [("Q4 2024\nbase", "0%"),
              (f"Customers\n({b['c1']-b['c0']:+.1f}M)", f"{vol:+.1f}%\n{usd(b['volume'])}"),
              (f"Spend per\ncustomer ({b['s1']-b['s0']:+.2f} $)", f"{sp:+.1f}%\n{usd(b['spend'])}"),
              ("Revenue\nchange", f"{vol+sp:+.1f}%\n{usd(b['r1']-b['r0'])}")]
    tops = [0, max(0, vol), max(vol, vol + sp, 0) if sp >= 0 else vol, max(0, vol + sp)]
    for x, (_, t) in enumerate(labels):
        bottoms = [0, min(0, vol), min(vol, vol + sp), min(0, vol + sp)]
        if x == 0:
            ax.text(x, 1.2, t, ha="center", va="bottom", fontsize=fs, fontweight="bold", color=INK)
        elif bars[x][1] >= 0 or x == 0:
            ax.text(x, tops[x] + 1.0, t, ha="center", va="bottom", fontsize=fs, fontweight="bold", color=INK, linespacing=1.15)
        else:
            ax.text(x, bottoms[x] - 1.0, t, ha="center", va="top", fontsize=fs, fontweight="bold", color=INK, linespacing=1.15,
                    bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="none"))
    ax.set_ylim(*YLIM)
    ax.set_yticks([0, 10, 20])
    ax.set_yticklabels(["0", "+10%", "+20%"], fontsize=fs - 1.5, color=MUTED)
    ax.set_xticks(range(4))
    ax.set_xticklabels([l for l, _ in labels], fontsize=fs - 1.5, color=INK)
    ax.tick_params(axis="x", length=0)
    ax.grid(axis="y", color="#e5e7eb", lw=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.set_title(f"{name}: ${b['r0']:,.1f}M to ${b['r1']:,.1f}M ({m['revenue']['growth']*100:+.1f}%)\n"
                 f"{CNAME[name]} {m['customers']['growth']*100:+.1f}%  |  revenue per customer {m['revenue_per_customer']['growth']*100:+.1f}%",
                 fontsize=fs + 1.5, fontweight="bold", color=INK, loc="left", linespacing=1.4, pad=14)


def inputs_table(ax):
    ax.axis("off")
    mu, ml = metrics(CO["Uber"]), metrics(CO["Lyft"])
    f = lambda v, d=0: f"{v:,.{d}f}"
    rows = [
        ["Customers (millions)", f(CO["Uber"]["customers"]["prior"]), f(CO["Uber"]["customers"]["current"]),
         f(CO["Lyft"]["customers"]["prior"], 1), f(CO["Lyft"]["customers"]["current"], 1)],
        ["Revenue ($M)", f(CO["Uber"]["revenue_musd"]["prior"]), f(CO["Uber"]["revenue_musd"]["current"]),
         f(CO["Lyft"]["revenue_musd"]["prior"], 1), f(CO["Lyft"]["revenue_musd"]["current"], 1)],
        ["Gross bookings ($M)", f(CO["Uber"]["gross_bookings_musd"]["prior"]), f(CO["Uber"]["gross_bookings_musd"]["current"]),
         f(CO["Lyft"]["gross_bookings_musd"]["prior"], 1), f(CO["Lyft"]["gross_bookings_musd"]["current"], 1)],
        ["Revenue per customer ($)*", f(mu["revenue_per_customer"]["prior"], 2), f(mu["revenue_per_customer"]["current"], 2),
         f(ml["revenue_per_customer"]["prior"], 2), f(ml["revenue_per_customer"]["current"], 2)],
        ["Gross bookings per customer ($)*", f(mu["gb_per_customer"]["prior"], 2), f(mu["gb_per_customer"]["current"], 2),
         f(ml["gb_per_customer"]["prior"], 2), f(ml["gb_per_customer"]["current"], 2)],
        ["Revenue as % of gross bookings*", f"{mu['take_rate']['prior']*100:.1f}%", f"{mu['take_rate']['current']*100:.1f}%",
         f"{ml['take_rate']['prior']*100:.1f}%", f"{ml['take_rate']['current']*100:.1f}%"],
    ]
    t = ax.table(cellText=rows, colLabels=["", "Uber Q4'24", "Uber Q4'25", "Lyft Q4'24", "Lyft Q4'25"],
                 colWidths=[0.34, 0.165, 0.165, 0.165, 0.165], loc="upper left", cellLoc="right")
    t.auto_set_font_size(False)
    t.set_fontsize(9.3)
    t.scale(1, 1.45)
    for (r, c), cell in t.get_celld().items():
        cell.set_edgecolor("#d9dde3")
        cell.set_linewidth(0.6)
        if c == 0:
            cell.set_text_props(ha="left")
            cell._loc = "left"
        if r == 0:
            cell.set_facecolor(INK)
            cell.set_text_props(color="white", fontweight="bold")
        elif r >= 4:
            cell.set_facecolor("#f3efe4")


def takeaways():
    bu, bl = bridge(CO["Uber"]), bridge(CO["Lyft"])
    ml = metrics(CO["Lyft"])
    adj = bridge(CO["Lyft"], adjusted=True)
    take_adj = metrics(CO["Lyft"], adjusted=True)["take_rate"]["current"]
    bullets = [
        f"Customers: both grew about 18% (Uber +{bu['volume_pct']:.1f} pts of revenue, Lyft +{bl['volume_pct']:.1f} pts). [1,2]",
        f"Spend per customer: Uber added {bu['spend_pct']:.1f} pts; Lyft took back {-bl['spend_pct']:.1f} pts. [1,2]",
        f"Context, not a cause: Lyft riders did not spend less (bookings per rider {ml['gb_per_customer']['growth']*100:+.1f}%). "
        f"Lyft's revenue share of bookings fell {ml['take_rate']['prior']*100:.1f}% to {ml['take_rate']['current']*100:.1f}% "
        f"({take_adj*100:.1f}% excluding a ${CO['Lyft']['revenue_adjustment_musd']}M reserve item; spend effect still {usd(adj['spend'])}). [2]",
    ]
    return "What this means\n" + "\n".join(textwrap.fill(b, 60, initial_indent="- ", subsequent_indent="  ") for b in bullets)


def build_slide():
    fig = plt.figure(figsize=(13.333, 7.5))
    fig.text(0.04, 0.965, "\n".join(TITLE_LINES), fontsize=19, fontweight="bold", color=INK, va="top", linespacing=1.3)
    fig.text(0.04, 0.862, "Change in revenue, Q4 2025 vs Q4 2024, as % of Q4 2024 revenue; same scale in both charts. "
             "Customers = change in customers x prior-year revenue per customer.\n"
             "Spend per customer = change in revenue per customer x current-year customers. $ millions shown beneath each %.",
             fontsize=9.2, color=MUTED, va="top", linespacing=1.4)
    waterfall(fig.add_axes([0.06, 0.48, 0.39, 0.24]), "Uber")
    waterfall(fig.add_axes([0.56, 0.48, 0.39, 0.24]), "Lyft")
    inputs_table(fig.add_axes([0.04, 0.185, 0.55, 0.215]))
    fig.text(0.615, 0.385, takeaways(), fontsize=9.2, color=INK, va="top", linespacing=1.4,
             bbox=dict(boxstyle="round,pad=0.5", fc="#f7f5ef", ec="#d9dde3"))
    fig.text(0.04, 0.132, "A question to ask next:  " + QUESTION, fontsize=10.5, fontweight="bold", color=INK, va="top",
             bbox=dict(boxstyle="round,pad=0.45", fc="#e8f0ec", ec="#c9ddd2"))
    fig.text(0.04, 0.086,
             "* Calculated from the reported figures. Uber customers = Monthly Active Platform Consumers (monthly); Lyft customers = Active Riders (unique riders\n"
             "in the quarter), so customer counts are not like-for-like across companies. Revenue per customer = quarterly revenue / customers.",
             fontsize=8, color=MUTED, va="top", linespacing=1.4)
    fig.text(0.04, 0.045,
             "[1] Uber, Announces Results for Fourth Quarter and Full Year 2025 (Feb 4, 2026), businesswire.com/news/home/20260204947622\n"
             "[2] Lyft, Reports Record Q4 and Full-Year 2025 Results (Feb 10, 2026), Exhibit 99.1, sec.gov/Archives/edgar/data/1759509/000162828026006817",
             fontsize=8, color=MUTED, va="top", linespacing=1.4)
    fig.savefig(OUT / "Uber vs Lyft Revenue Bridge Q4 2025.pdf", format="pdf")
    fig.savefig(OUT / "slide.png", dpi=150)
    plt.close(fig)


def build_cover():
    fig = plt.figure(figsize=(12, 8), facecolor="white")  # 3:2
    fig.text(0.05, 0.94, "Uber vs Lyft\nWho is in better shape?", fontsize=30, fontweight="bold", color=INK, va="top", linespacing=1.2)
    fig.text(0.05, 0.775, "Revenue bridge, Q4 2025 vs Q4 2024, from the companies' own earnings releases", fontsize=13, color=MUTED, va="top")
    waterfall(fig.add_axes([0.08, 0.27, 0.38, 0.38]), "Uber", fs=9)
    waterfall(fig.add_axes([0.57, 0.27, 0.38, 0.38]), "Lyft", fs=9)
    fig.text(0.05, 0.12, "Uber grew customers and revenue per customer.\nLyft grew riders just as fast but kept a smaller share of every booking.",
             fontsize=15, fontweight="bold", color=INK, va="top", linespacing=1.4)
    fig.savefig(OUT / "cover.png", dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    build_slide()
    build_cover()
    print("built", sorted(p.name for p in OUT.iterdir()))
