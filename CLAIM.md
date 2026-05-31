## Bounty #1113 Claim: RTC Token Distribution Analysis

GitHub: `@keon0711`
Wallet: `RTC1410e82d545ce0b3ffd21ca83e2465a8f2c3a64e`
Snapshot UTC: `2026-05-31T13:53:18+00:00`
Requested reward: `8 RTC`

Report repository:
https://github.com/keon0711/rtc-distribution-analysis-2026-05-31-keon

Key artifacts:
- Report: https://github.com/keon0711/rtc-distribution-analysis-2026-05-31-keon/blob/main/README.md
- Script: https://github.com/keon0711/rtc-distribution-analysis-2026-05-31-keon/blob/main/analyze_rtc_distribution.py
- Raw CSV: https://github.com/keon0711/rtc-distribution-analysis-2026-05-31-keon/blob/main/output/rtc_active_wallet_balances.csv
- Summary JSON: https://github.com/keon0711/rtc-distribution-analysis-2026-05-31-keon/blob/main/output/rtc_distribution_summary.json
- Charts: https://github.com/keon0711/rtc-distribution-analysis-2026-05-31-keon/tree/main/output

Summary:
- Active-visible wallets enumerated from `/api/miners?limit=1000`: `21`
- Broader `/api/stats` total miners: `768`
- Active-visible balance total: `931.588781 RTC`
- Broader `/api/stats` total balance: `443951.354583 RTC`
- Active-visible Gini: `0.8507`
- Non-founder-like active-visible Gini: `0.8208`
- Top 10 non-founder-like active-visible holders are listed in the README.

Coverage note: public `/api/miners` currently exposes active-visible miners. I also probed rich-list/all-wallet style endpoints and included those HTTP statuses in `output/api_probe_results.json`, so the report separates active-visible metrics from broader aggregate `/api/stats` totals.
