# Lahore Next-Day Heat

A plain estimate of tomorrow's maximum temperature in Lahore, checked
against the dumbest honest baseline: tomorrow equals today.

This is not an official weather forecast and not a health alert.

## What I checked first

Snapshot: 2,180 daily rows, 1 Jan 2021 to 20 Dec 2026, no missing days.
Source: Open-Meteo historical archive for Lahore (31.5497, 74.3436),
timezone Asia/Karachi, fetched 22 Dec 2026. Open-Meteo data is CC BY 4.0;
attribution stays with the data wherever this is shown.

Backtest, rolling by year — train on earlier years only, score the next
year day by day. Mean absolute error, lower is better:

| Year | Persistence (tomorrow = today) | 7-day mean | Lag ridge |
|---|---|---|---|
| 2025 (365 days) | 1.335 C | 1.885 C | 1.312 C |
| 2026 (354 days) | 1.466 C | 2.097 C | 1.468 C |

On heatwave days (actual maximum 40 C or more), persistence beats the
model both years: 1.329 C vs 1.484 C in 2025 (31 days), and 1.132 C vs
1.419 C in 2026 (19 days). The model smooths toward normal days, which
is exactly wrong when it is dangerously hot.

So the honest headline: a small lag model barely beats persistence
overall and loses where it matters most. Any web page for this project
must show the persistence number beside the model number, every time.

## Rules kept

- Features use only days before the target day. A test changes the
  target day's value and checks the features do not move.
- No random split. Time only moves forward.
- The snapshot is a dated file, not a live feed. Stale data gets
  labelled, never presented as current.

## Run it

```
python3 heat.py
python3 -m unittest
```

Zero dependencies, Python standard library only.

## Next

Web page in the same pattern as the earlier projects: tomorrow's
estimate beside persistence, snapshot age, backtest explorer by month
and heatwave days, method and limits on the page.
