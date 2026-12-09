"""Build the one-slide PDF and the 3:2 cover image from data/inputs.json."""
import json
import pathlib
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from bridge import bridge, metrics  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)
SPEC = json.loads((ROOT / "data" / "inputs.json").read_text())
CO = SPEC["companies"]
plt.rcParams["text.parse_math"] = False  # "$" is a currency sign here, not math
plt.rcParams["font.family"] = "DejaVu Sans"

INK, MUTED, UP, DOWN, TOT = "#1f2a37", "#5b6472", "#2f855a", "#c0392b", "#374151"
CNAME = {"Uber": "MAPCs", "Lyft": "Active Riders"}
TITLE = ("Uber is in better shape: customers and revenue per customer both grew,\n"
         "while Lyft grew riders just as fast but kept a smaller share of every booking")


def waterfall(ax, name, fs=10.5):
    b = bridge(CO[name])
    m = metrics(CO[name])
    steps = [(0, b["r0"], TOT), (b["r0"], b["volume"], UP if b["volume"] >= 0 else DOWN),
             (b["r0"] + b["volume"], b["spend"], UP if b["spend"] >= 0 else DOWN), (0, b["r1"], TOT)]
    levels = [b["r0"], b["r0"] + b["volume"], b["r0"] + b["volume"] + b["spend"], b["r1"]]
    lo = min(levels) - (max(levels) - min(levels)) * 0.45  # truncated axis so small effects stay visible
    hi = max(levels) + (max(levels) - min(levels)) * 0.22
    for x, (base, h, col) in enumerate(steps):
        ax.bar(x, h, bottom=base, color=col, width=0.62)
    tops = [b["r0"], b["r0"] + max(b["volume"], 0), levels[1] + max(b["spend"], 0), b["r1"]]
    texts = [f"${b['r0']:,.1f}M", f"{b['volume']:+,.1f}", f"{b['spend']:+,.1f}", f"${b['r1']:,.1f}M"]
    for x, (t, s) in enumerate(zip(tops, texts)):
        ax.text(x, t + (hi - lo) * 0.015, s, ha="center", va="bottom", fontsize=fs + 1, fontweight="bold", color=INK)
    ax.set_ylim(lo, hi)
    ax.set_yticks([])
    ax.set_xticks(range(4))
    ax.set_xticklabels([f"Q4 2024\nrevenue", f"Volume effect\n({b['c1']-b['c0']:+.1f}M customers)",
                        f"Spend effect\n({b['s1']-b['s0']:+.2f} $ each)", "Q4 2025\nrevenue"], fontsize=fs - 0.5, color=INK)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.set_title(f"{name}: revenue {m['revenue']['growth']*100:+.1f}%\n{CNAME[name]} {m['customers']['growth']*100:+.1f}%"
                 f"  |  revenue per customer {m['revenue_per_customer']['growth']*100:+.1f}%",
                 fontsize=fs + 1.5, fontweight="bold", color=INK, loc="left", linespacing=1.4)
    ax.text(0.0, -0.30, "Axis truncated; bars are not drawn to zero", transform=ax.transAxes, fontsize=8, color=MUTED, style="italic")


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
    t.set_fontsize(9.5)
    t.scale(1, 1.55)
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


def build_slide():
    fig = plt.figure(figsize=(13.333, 7.5))
    fig.text(0.04, 0.96, TITLE, fontsize=19, fontweight="bold", color=INK, va="top", linespacing=1.3)
    fig.text(0.04, 0.862, "Revenue bridge, Q4 2025 vs Q4 2024, $ millions.  Volume effect = change in customers x prior-year revenue per customer.\n"
             "Spend effect = change in revenue per customer x current-year customers.", fontsize=9.5, color=MUTED, va="top", linespacing=1.4)
    waterfall(fig.add_axes([0.05, 0.49, 0.40, 0.23]), "Uber")
    waterfall(fig.add_axes([0.55, 0.49, 0.40, 0.23]), "Lyft")
    inputs_table(fig.add_axes([0.04, 0.155, 0.55, 0.23]))
    bu, bl = bridge(CO["Uber"]), bridge(CO["Lyft"])
    mu, ml = metrics(CO["Uber"]), metrics(CO["Lyft"])
    adj = bridge(CO["Lyft"], adjusted=True)
    take_adj = metrics(CO["Lyft"], adjusted=True)["take_rate"]["current"]
    bullets = [
        f"Uber: {bu['volume']/(bu['r1']-bu['r0'])*100:.0f}% of its growth came from more customers (+${bu['volume']:,.0f}M); spend per customer added ${bu['spend']:,.0f}M.",
        f"Lyft: riders {ml['customers']['growth']*100:+.1f}% added ${bl['volume']:,.0f}M, but revenue per rider {ml['revenue_per_customer']['growth']*100:+.1f}% took back ${-bl['spend']:,.0f}M.",
        f"Riders did not spend less: gross bookings per rider were {ml['gb_per_customer']['growth']*100:+.1f}%. Lyft's revenue share of bookings fell "
        f"{ml['take_rate']['prior']*100:.1f}% to {ml['take_rate']['current']*100:.1f}% ({take_adj*100:.1f}% excluding a ${CO['Lyft']['revenue_adjustment_musd']}M reserve item; "
        f"the spend effect is still {adj['spend']:+,.0f}M).",
        "For a pitch: probe what is lowering Lyft's revenue share, not rider demand.",
    ]
    take = "What this means\n" + "\n".join(textwrap.fill(b, 62, initial_indent="- ", subsequent_indent="  ") for b in bullets)
    fig.text(0.615, 0.375, take, fontsize=9.3, color=INK, va="top", linespacing=1.4,
             bbox=dict(boxstyle="round,pad=0.5", fc="#f7f5ef", ec="#d9dde3"))
    fig.text(0.04, 0.100,
             "* Calculated from the reported figures. Uber customers = Monthly Active Platform Consumers (monthly); Lyft customers = Active Riders\n"
             "(unique riders in the quarter), so customer counts are not like-for-like across companies.",
             fontsize=8.3, color=MUTED, va="top", linespacing=1.4)
    fig.text(0.04, 0.055,
             f"Sources: {CO['Uber']['source']['document']}, businesswire.com/news/home/20260204947622\n"
             f"{CO['Lyft']['source']['document']}, sec.gov/Archives/edgar/data/1759509/000162828026006817",
             fontsize=8.3, color=MUTED, va="top", linespacing=1.4)
    fig.savefig(OUT / "Uber vs Lyft Revenue Bridge Q4 2025.pdf", format="pdf")
    plt.close(fig)


def build_cover():
    fig = plt.figure(figsize=(12, 8), facecolor="white")  # 3:2
    fig.text(0.05, 0.94, "Uber vs Lyft\nWho is in better shape?", fontsize=30, fontweight="bold", color=INK, va="top", linespacing=1.2)
    fig.text(0.05, 0.775, "Revenue bridge, Q4 2025 vs Q4 2024, from the companies' own earnings releases", fontsize=13, color=MUTED, va="top")
    waterfall(fig.add_axes([0.06, 0.30, 0.40, 0.36]), "Uber", fs=9)
    waterfall(fig.add_axes([0.56, 0.30, 0.40, 0.36]), "Lyft", fs=9)
    fig.text(0.05, 0.12, "Uber grew customers and revenue per customer.\nLyft grew riders just as fast but kept a smaller share of every booking.",
             fontsize=15, fontweight="bold", color=INK, va="top", linespacing=1.4)
    fig.savefig(OUT / "cover.png", dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    build_slide()
    build_cover()
    print("built", sorted(p.name for p in OUT.iterdir()))
