# Uber vs Lyft: Q4 2025 revenue bridge

**Live page:** https://poluru155.github.io/uber-lyft-revenue-bridge/  (interactive; click "Inspect numbers" on either chart)

One-slide comparison of two ride-hailing competitors, built only from their own earnings releases.
Each company's change in revenue (Q4 2025 vs Q4 2024) is split into:

- **Volume effect** = change in customers x prior-year revenue per customer
- **Spend effect** = change in revenue per customer x current-year customers

The two effects always sum exactly to the reported change in revenue (checked in code and in tests).

## Finding

| | Uber | Lyft |
|---|---|---|
| Revenue | $11,959M to $14,366M (+20.1%) | $1,550.3M to $1,592.7M (+2.7%) |
| Customers | 171M to 202M (+18.1%) | 24.7M to 29.2M (+18.2%) |
| Volume effect | +$2,168M | +$282.4M |
| Spend effect | +$239M | -$240.0M |
| Gross bookings per customer | +3.7% | +0.3% |
| Revenue as % of gross bookings | 27.1% to 26.5% | 36.2% to 31.4% |

Uber is in better shape: both customers and revenue per customer grew. Lyft grew riders just as fast, but its riders
did not spend less (bookings per rider were flat); Lyft kept a smaller share of each booking. Lyft's Q4 2025 revenue includes
a $168M reduction from legal, tax and regulatory reserve changes; excluding it the spend effect is still negative (-$72M).

## Caveats

- Uber's customer count is Monthly Active Platform Consumers (monthly); Lyft's is Active Riders (unique riders in the quarter).
  Counts are not like-for-like across companies, so the comparison is about each company's own change.
- Revenue per customer uses quarterly revenue divided by customers.
- Waterfall axes are truncated so small effects are visible; the slide says so.

## Sources

- Uber: [Uber Announces Results for Fourth Quarter and Full Year 2025](https://www.businesswire.com/news/home/20260204947622/en/Uber-Announces-Results-for-Fourth-Quarter-and-Full-Year-2025) (Feb 4, 2026)
- Lyft: [Lyft Reports Record Q4 and Full-Year 2025 Results, Exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1759509/000162828026006817/lyft-2025x12x31pressreleas.htm) (Feb 10, 2026)

Exact input rows as printed are in `data/inputs.json`.

## How it is built

- One clear takeaway in the title; the same chart form and the same scale (% of Q4 2024 revenue) for both companies.
- Evidence stays close: each chart opens its inputs, calculation, check and source rows; the slide carries an inputs table and numbered citations.
- Ends with a question to ask next.

## Run

```sh
pip install -r requirements.txt
python -m unittest discover -s tests
python build_slide.py      # writes output/*.pdf, slide.png and cover.png
python build_site.py       # writes docs/ (GitHub Pages)
```
