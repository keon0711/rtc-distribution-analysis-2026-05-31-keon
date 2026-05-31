# RTC Token Distribution Analysis - 2026-05-31

Snapshot timestamp: `2026-05-31T13:53:18+00:00`

This repository is a reproducible claim artifact for RustChain bounty #1113. The analysis queries the public RustChain API, stores the raw active-visible wallet balances, calculates concentration metrics, and renders chart artifacts.

## API Scope

- Active miner enumeration: `https://rustchain.org/api/miners?limit=1000`
- Wallet balance lookup: `https://rustchain.org/wallet/balance?miner_id=<miner>`
- Epoch metadata: `https://rustchain.org/epoch`
- Broader network stats: `https://50.28.86.131/api/stats`

Important coverage note: `/api/miners` currently exposes the active-visible miner set only. At snapshot time, public rich-list/all-wallet endpoints returned 404 or were unavailable, while `/api/stats` reported broader network totals. This report therefore separates active-visible distribution metrics from broader network aggregate totals.

## Key Findings

- Active-visible wallets enumerated: **21**
- Broader `api/stats` total miners: **768**
- Active-visible balance total: **931.588781 RTC**
- Broader `api/stats` total balance: **443951.354583 RTC**
- Active-visible share of broader reported balance: **0.2098%**
- Gini coefficient, active-visible set: **0.8507**
- Gini coefficient, non-founder-like active-visible set: **0.8208**
- Founder/project-like active-visible wallets flagged by name heuristic: **3**
- Founder/project-like active-visible balance share: **65.61%**

## Top 10 Non-Founder-Like Active-Visible Holders

| Rank | Miner | RTC | Share of non-founder visible | Device family |
| --- | --- | --- | --- | --- |
| 1 | `RTC5800896ed658aa511D029361b6d7388ddb29248B` | 185.391445 | 57.86% | Apple Silicon |
| 2 | `RTC74b80ab40602e5ae31819912b2fca974484e5dab` | 60.000116 | 18.73% | ARM |
| 3 | `RTC1c5093d221006a8c83132b808b86739cb26e809e` | 25.187576 | 7.86% | Windows |
| 4 | `RTC219810c1e939b0f1a8887a5528949da0e5c97b78` | 12.595846 | 3.93% | Apple Silicon |
| 5 | `bb` | 10.000000 | 3.12% | Windows |
| 6 | `trawolta` | 10.000000 | 3.12% | Windows |
| 7 | `RTC14f06ee294f327f5685d3de5e1ed501cffab33e7` | 9.342515 | 2.92% | Apple Silicon |
| 8 | `RTC` | 5.000000 | 1.56% | Windows |
| 9 | `claw-qinlingrongdeMacBook-Pro-48097` | 1.220267 | 0.38% | Apple Silicon |
| 10 | `t40-thinkpad-banias` | 0.619790 | 0.19% | x86 |

Founder/project-like exclusion is a conservative name heuristic matching `sophia`, `scott`, `elyan`, `elya`, `founder`, `foundation`, `treasury`, `genesis`, `community`, `project`, or `admin`. The raw CSV includes the `founder_like` flag so the exclusion can be audited.

## Balance Histogram

| Balance bucket, RTC | Wallet count |
| --- | --- |
| 0 | 2 |
| (0, 1) | 8 |
| [1, 10) | 3 |
| [10, 100) | 6 |
| [100, 1000) | 2 |
| >=1000 | 0 |

![RTC balance histogram](output/rtc_balance_histogram.svg)

## Lorenz Curve

![RTC Lorenz curve](output/rtc_lorenz_curve.svg)

## Small-Cap Crypto Comparison

Using the usual concentration checks for young or small-cap networks:

- **Top-holder share:** RTC's active-visible top wallet owns 55.97% of active-visible RTC. In small-cap token reviews, a single holder above roughly one third of circulating/visible supply is usually read as high concentration.
- **Top-10 share:** RTC's active-visible top 10 own 99.66% of active-visible RTC. Young networks often have high top-10 concentration, but this is still materially concentrated in the public active-visible subset.
- **Gini:** RTC's active-visible Gini is 0.8507. A value near 0 would mean equal balances; a value near 1 would mean one wallet holds nearly everything. This snapshot is concentrated, but the broader `/api/stats` total balance suggests most RTC is outside the currently enumerable active miner list.

## Endpoint Probe Results

| Endpoint | HTTP status |
| --- | --- |
| `https://rustchain.org/api/miners?limit=1000` | 200 |
| `https://rustchain.org/wallet/balance?miner_id=RTC1410e82d545ce0b3ffd21ca83e2465a8f2c3a64e` | 200 |
| `https://rustchain.org/api/stats` | 404 |
| `https://50.28.86.131/api/stats` | 200 |
| `https://rustchain.org/api/wallets` | 404 |
| `https://rustchain.org/api/balances` | 404 |
| `https://rustchain.org/api/holders` | 404 |
| `https://rustchain.org/wallet/rich-list` | 404 |
| `https://rustchain.org/api/rich-list` | 404 |

## Reproduce

```bash
python3 analyze_rtc_distribution.py
```

Outputs:

- `output/rtc_active_wallet_balances.csv`
- `output/rtc_distribution_summary.json`
- `output/api_probe_results.json`
- `output/rtc_balance_histogram.svg`
- `output/rtc_lorenz_curve.svg`
