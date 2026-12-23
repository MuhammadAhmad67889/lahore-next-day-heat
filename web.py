"""Web page for Lahore Next-Day Heat.

Zero dependencies: a small WSGI app over the same snapshot and model as
heat.py. The persistence number always sits beside the model number,
and the snapshot age is shown instead of pretending this is live.
"""

import html
import json
from datetime import date, timedelta

from heat import backtest_year, features_for, fit_ridge, load_days, predict

DAYS = load_days()


def next_day_estimate(days=DAYS):
    """Estimate the day after the snapshot ends, from earlier days only."""
    target = days[-1]["date"] + timedelta(days=1)
    # The dummy row only carries the target date; features never read it.
    extended = days + [{"date": target, "max": 0.0, "min": 0.0, "mean": 0.0}]
    weights = fit_ridge(extended, list(range(7, len(days))))
    model = predict(weights, features_for(extended, len(days)))
    return {
        "target_date": target.isoformat(),
        "snapshot_end": days[-1]["date"].isoformat(),
        "persistence_c": round(days[-1]["max"], 1),
        "model_c": round(model, 1),
    }


def monthly_errors(days, year):
    """Mean absolute error by month for persistence vs the lag ridge."""
    train = [i for i in range(7, len(days)) if days[i]["date"].year < year]
    weights = fit_ridge(days, train)
    buckets = {}
    for i in range(7, len(days)):
        day = days[i]
        if day["date"].year != year:
            continue
        bucket = buckets.setdefault(day["date"].month, {"p": [], "m": []})
        bucket["p"].append(abs(days[i - 1]["max"] - day["max"]))
        bucket["m"].append(
            abs(predict(weights, features_for(days, i)) - day["max"])
        )
    return [
        {
            "month": date(year, month, 1).strftime("%b"),
            "persistence": round(sum(v["p"]) / len(v["p"]), 2),
            "model": round(sum(v["m"]) / len(v["m"]), 2),
        }
        for month, v in sorted(buckets.items())
    ]


def _bars(days):
    recent = days[-14:]
    low = min(d["max"] for d in recent) - 2
    high = max(d["max"] for d in recent) + 2
    bars = []
    for day in recent:
        height = 12 + 76 * (day["max"] - low) / (high - low)
        bars.append(
            f'<div class="bar-wrap" title="{day["date"]} max {day["max"]} C">'
            f'<span class="bar-val">{day["max"]:.0f}</span>'
            f'<div class="bar" style="height:{height:.0f}px"></div>'
            f'<span class="bar-day">{day["date"].day}</span></div>'
        )
    return "".join(bars)


def _month_rows(rows):
    out = []
    for row in rows:
        better = "model" if row["model"] < row["persistence"] else "persistence"
        out.append(
            f"<tr><td>{row['month']}</td><td>{row['persistence']:.2f}</td>"
            f"<td>{row['model']:.2f}</td><td>{better}</td></tr>"
        )
    return "".join(out)


def render_page(today=None):
    today = today or date.today()
    est = next_day_estimate()
    age = (today - DAYS[-1]["date"]).days
    stale = (
        f"Snapshot ended {est['snapshot_end']} ({age} days ago), so this "
        f"estimate is for {est['target_date']}, not tomorrow. It is a "
        "worked example on dated data, not a live forecast."
        if age > 1
        else f"Snapshot ended {est['snapshot_end']}; estimate for "
        f"{est['target_date']}."
    )
    y2025 = backtest_year(DAYS, 2025)
    y2026 = backtest_year(DAYS, 2026)
    months = _month_rows(monthly_errors(DAYS, 2026))
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Lahore Next-Day Heat</title>
<style>
  :root {{ --ink:#1d2a26; --paper:#faf6ee; --teal:#0f5f56; --amber:#c96a12;
           --line:#e2d9c8; --card:#fffdf7; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:Georgia,'Times New Roman',serif; color:var(--ink);
          background:var(--paper); line-height:1.55; }}
  main {{ max-width:880px; margin:0 auto; padding:32px 20px 56px; }}
  h1 {{ font-size:2.2rem; margin:0 0 6px; letter-spacing:-.01em; }}
  .sub {{ color:#5a6a63; margin:0 0 20px; }}
  .stale {{ border:1px solid var(--amber); background:#fdf1e0; border-radius:10px;
            padding:12px 16px; margin-bottom:22px; font-size:.95rem; }}
  .cards {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:14px;
           padding:20px; }}
  .card .label {{ text-transform:uppercase; letter-spacing:.08em; font-size:.72rem;
                  color:#5a6a63; font-family:Verdana,sans-serif; }}
  .card .big {{ font-size:3rem; margin:6px 0 2px; }}
  .card.model .big {{ color:var(--teal); }}
  .card.persist .big {{ color:var(--amber); }}
  .verdict {{ font-size:1.05rem; margin:20px 0 28px; }}
  h2 {{ font-size:1.3rem; margin:34px 0 10px; }}
  .chart {{ display:flex; align-items:flex-end; gap:6px; background:var(--card);
            border:1px solid var(--line); border-radius:14px; padding:18px 14px 10px; }}
  .bar-wrap {{ flex:1; display:flex; flex-direction:column; align-items:center; gap:4px; }}
  .bar {{ width:100%; max-width:34px; background:linear-gradient(#e8a24a,#c96a12);
          border-radius:5px 5px 0 0; }}
  .bar-val {{ font-size:.75rem; color:#5a6a63; }}
  .bar-day {{ font-size:.72rem; color:#5a6a63; }}
  table {{ width:100%; border-collapse:collapse; background:var(--card);
           border:1px solid var(--line); border-radius:14px; overflow:hidden; }}
  th,td {{ padding:9px 14px; text-align:left; border-bottom:1px solid var(--line); }}
  th {{ font-family:Verdana,sans-serif; font-size:.72rem; text-transform:uppercase;
        letter-spacing:.06em; color:#5a6a63; }}
  .warn {{ border-left:4px solid var(--amber); padding:4px 0 4px 16px; margin:22px 0; }}
  footer {{ margin-top:40px; color:#5a6a63; font-size:.88rem; }}
  @media (max-width:560px) {{ .cards {{ grid-template-columns:1fr; }}
    h1 {{ font-size:1.7rem; }} .card .big {{ font-size:2.4rem; }} }}
</style>
</head>
<body>
<main>
  <h1>Lahore Next-Day Heat</h1>
  <p class="sub">Tomorrow's maximum temperature, estimated two ways and
  checked against each other. Not an official forecast, not a health alert.</p>

  <div class="stale">{html.escape(stale)}</div>

  <section class="cards" aria-label="Estimate for {est['target_date']}">
    <div class="card model">
      <div class="label">Lag model estimate</div>
      <div class="big">{est['model_c']:.1f}&deg;C</div>
      <div>Uses the last week of maxima, last night's minimum, and the
      time of year. Trained only on days before the target.</div>
    </div>
    <div class="card persist">
      <div class="label">Persistence (tomorrow = today)</div>
      <div class="big">{est['persistence_c']:.1f}&deg;C</div>
      <div>The dumbest honest baseline: {est['snapshot_end']} reached
      {est['persistence_c']:.1f}&deg;C, so guess the same again.</div>
    </div>
  </section>

  <p class="verdict">They agree to a tenth of a degree here, and that is
  the honest headline of this project: the model barely beats
  persistence overall, and loses to it on the hottest days.</p>

  <h2>Last 14 days in the snapshot</h2>
  <div class="chart" role="img" aria-label="Daily maximum temperature, last 14 snapshot days">{_bars(DAYS)}</div>

  <h2>Backtest: mean absolute error, lower is better</h2>
  <table>
    <tr><th>Year</th><th>Persistence</th><th>Lag model</th><th>Heatwave days (40&deg;C+)</th></tr>
    <tr><td>2025 ({y2025['days']} days)</td><td>{y2025['persistence']:.3f}&deg;C</td>
        <td>{y2025['lag_ridge']:.3f}&deg;C</td>
        <td>persistence {y2025['persistence_heatwave']:.3f} vs model {y2025['lag_ridge_heatwave']:.3f}</td></tr>
    <tr><td>2026 ({y2026['days']} days)</td><td>{y2026['persistence']:.3f}&deg;C</td>
        <td>{y2026['lag_ridge']:.3f}&deg;C</td>
        <td>persistence {y2026['persistence_heatwave']:.3f} vs model {y2026['lag_ridge_heatwave']:.3f}</td></tr>
  </table>

  <div class="warn">On heatwave days the model smooths toward normal
  weather, which is exactly wrong when it is dangerously hot. That is
  why the persistence number stays on this page, beside the model,
  every time.</div>

  <h2>2026 by month</h2>
  <table>
    <tr><th>Month</th><th>Persistence</th><th>Lag model</th><th>Better</th></tr>
    {months}
  </table>

  <h2>Method and limits</h2>
  <p>Rolling backtest by year: train on earlier years only, score the
  next year day by day. No random split, and a test checks that changing
  the target day cannot move the features. The data is a dated snapshot
  of {len(DAYS):,} days ({DAYS[0]['date']} to {DAYS[-1]['date']}), not a
  live feed, so nothing here should be read as today's weather.</p>

  <footer>Data: Open-Meteo historical archive for Lahore (31.5497,
  74.3436), Asia/Karachi, CC BY 4.0. Snapshot fetched 22 Dec 2026.</footer>
</main>
</body>
</html>"""


def application(environ, start_response):
    path = environ.get("PATH_INFO", "/")
    if path == "/health":
        body = json.dumps({"status": "ok", "snapshot_end": str(DAYS[-1]["date"])})
        start_response("200 OK", [("Content-Type", "application/json")])
        return [body.encode()]
    if path == "/api/forecast":
        start_response("200 OK", [("Content-Type", "application/json")])
        return [json.dumps(next_day_estimate()).encode()]
    if path != "/":
        start_response("404 Not Found", [("Content-Type", "text/plain")])
        return [b"Not found"]
    start_response("200 OK", [("Content-Type", "text/html; charset=utf-8")])
    return [render_page().encode()]


if __name__ == "__main__":
    from wsgiref.simple_server import make_server

    print("Serving on http://127.0.0.1:8000")
    make_server("127.0.0.1", 8000, application).serve_forever()
