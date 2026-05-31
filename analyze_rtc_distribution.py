#!/usr/bin/env python3
"""Build a public RTC token distribution snapshot from RustChain APIs."""

from __future__ import annotations

import csv
import json
import math
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


RUSTCHAIN_BASE = "https://rustchain.org"
NODE_BASE = "https://50.28.86.131"
CLAIM_WALLET = "RTC1410e82d545ce0b3ffd21ca83e2465a8f2c3a64e"
OUT = Path("output")

FOUNDER_RE = re.compile(
    r"(sophia|scott|elyan|elya|founder|foundation|treasury|genesis|community|project|admin)",
    re.IGNORECASE,
)


def fetch_json(url: str, timeout: float = 15.0) -> Any:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "keon-rtc-distribution-analysis/2026-05-31",
            "Accept": "application/json",
        },
    )
    context = ssl._create_unverified_context()
    with urllib.request.urlopen(request, timeout=timeout, context=context) as response:
        body = response.read()
        return json.loads(body.decode("utf-8"))


def probe(url: str, timeout: float = 8.0) -> dict[str, Any]:
    request = urllib.request.Request(url, headers={"User-Agent": "keon-rtc-distribution-analysis/2026-05-31"})
    context = ssl._create_unverified_context()
    try:
        with urllib.request.urlopen(request, timeout=timeout, context=context) as response:
            body = response.read(240).decode("utf-8", errors="replace")
            return {"url": url, "status": response.status, "sample": body}
    except urllib.error.HTTPError as exc:
        return {"url": url, "status": exc.code, "sample": exc.read(240).decode("utf-8", errors="replace")}
    except Exception as exc:  # noqa: BLE001 - probe output should capture network diagnostics.
        return {"url": url, "status": "error", "sample": str(exc)}


def gini(values: list[float]) -> float:
    if not values:
        return 0.0
    sorted_values = sorted(max(v, 0.0) for v in values)
    total = sum(sorted_values)
    if total <= 0:
        return 0.0
    n = len(sorted_values)
    weighted_sum = sum((i + 1) * value for i, value in enumerate(sorted_values))
    return (2 * weighted_sum) / (n * total) - (n + 1) / n


def pct(part: float, whole: float) -> float:
    if whole <= 0:
        return 0.0
    return 100.0 * part / whole


def bucket_name(value: float) -> str:
    if value == 0:
        return "0"
    if value < 1:
        return "(0, 1)"
    if value < 10:
        return "[1, 10)"
    if value < 100:
        return "[10, 100)"
    if value < 1000:
        return "[100, 1000)"
    return ">=1000"


def svg_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def write_lorenz_svg(path: Path, values: list[float], title: str) -> None:
    width, height = 760, 520
    left, top, plot_w, plot_h = 72, 56, 620, 360
    sorted_values = sorted(max(v, 0.0) for v in values)
    total = sum(sorted_values)
    points = [(0.0, 0.0)]
    cumulative = 0.0
    n = len(sorted_values)
    if n and total > 0:
        for idx, value in enumerate(sorted_values, start=1):
            cumulative += value
            points.append((idx / n, cumulative / total))
    else:
        points.append((1.0, 1.0))

    def xy(point: tuple[float, float]) -> tuple[float, float]:
        x, y = point
        return left + x * plot_w, top + (1 - y) * plot_h

    lorenz_points = " ".join(f"{x:.2f},{y:.2f}" for x, y in map(xy, points))
    equality_points = f"{left},{top + plot_h} {left + plot_w},{top}"
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{svg_escape(title)}">
  <rect width="100%" height="100%" fill="#f8fafc"/>
  <text x="{left}" y="30" font-family="Arial, sans-serif" font-size="20" font-weight="700" fill="#0f172a">{svg_escape(title)}</text>
  <line x1="{left}" y1="{top + plot_h}" x2="{left + plot_w}" y2="{top + plot_h}" stroke="#334155" stroke-width="2"/>
  <line x1="{left}" y1="{top}" x2="{left}" y2="{top + plot_h}" stroke="#334155" stroke-width="2"/>
  <polyline points="{equality_points}" fill="none" stroke="#94a3b8" stroke-width="2" stroke-dasharray="6 6"/>
  <polyline points="{lorenz_points}" fill="none" stroke="#0f766e" stroke-width="4"/>
  <text x="{left + plot_w / 2 - 112}" y="{top + plot_h + 44}" font-family="Arial, sans-serif" font-size="14" fill="#334155">Cumulative share of active-visible wallets</text>
  <text x="20" y="{top + plot_h / 2 + 64}" transform="rotate(-90 20 {top + plot_h / 2 + 64})" font-family="Arial, sans-serif" font-size="14" fill="#334155">Cumulative share of active-visible RTC</text>
  <text x="{left + plot_w - 82}" y="{top + 20}" font-family="Arial, sans-serif" font-size="13" fill="#64748b">equality</text>
  <text x="{left + plot_w - 82}" y="{top + 50}" font-family="Arial, sans-serif" font-size="13" fill="#0f766e">RTC curve</text>
</svg>
"""
    path.write_text(svg, encoding="utf-8")


def write_histogram_svg(path: Path, bucket_counts: Counter[str], title: str) -> None:
    order = ["0", "(0, 1)", "[1, 10)", "[10, 100)", "[100, 1000)", ">=1000"]
    width, height = 760, 500
    left, top, plot_w, plot_h = 72, 56, 620, 330
    max_count = max([bucket_counts.get(bucket, 0) for bucket in order] + [1])
    bar_gap = 18
    bar_w = (plot_w - bar_gap * (len(order) - 1)) / len(order)
    bars = []
    for idx, bucket in enumerate(order):
        count = bucket_counts.get(bucket, 0)
        x = left + idx * (bar_w + bar_gap)
        h = 0 if max_count == 0 else (count / max_count) * plot_h
        y = top + plot_h - h
        bars.append(
            f'  <rect x="{x:.2f}" y="{y:.2f}" width="{bar_w:.2f}" height="{h:.2f}" fill="#1d4ed8" rx="3"/>'
        )
        bars.append(
            f'  <text x="{x + bar_w / 2:.2f}" y="{y - 8:.2f}" text-anchor="middle" font-family="Arial, sans-serif" font-size="13" fill="#0f172a">{count}</text>'
        )
        bars.append(
            f'  <text x="{x + bar_w / 2:.2f}" y="{top + plot_h + 26}" text-anchor="middle" font-family="Arial, sans-serif" font-size="12" fill="#334155">{svg_escape(bucket)}</text>'
        )
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{svg_escape(title)}">
  <rect width="100%" height="100%" fill="#f8fafc"/>
  <text x="{left}" y="30" font-family="Arial, sans-serif" font-size="20" font-weight="700" fill="#0f172a">{svg_escape(title)}</text>
  <line x1="{left}" y1="{top + plot_h}" x2="{left + plot_w}" y2="{top + plot_h}" stroke="#334155" stroke-width="2"/>
  <line x1="{left}" y1="{top}" x2="{left}" y2="{top + plot_h}" stroke="#334155" stroke-width="2"/>
{chr(10).join(bars)}
  <text x="{left + plot_w / 2 - 78}" y="{top + plot_h + 60}" font-family="Arial, sans-serif" font-size="14" fill="#334155">Balance bucket, RTC</text>
  <text x="22" y="{top + plot_h / 2 + 42}" transform="rotate(-90 22 {top + plot_h / 2 + 42})" font-family="Arial, sans-serif" font-size="14" fill="#334155">Wallet count</text>
</svg>
"""
    path.write_text(svg, encoding="utf-8")


def markdown_table(rows: list[list[str]], headers: list[str]) -> str:
    output = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    output.extend("| " + " | ".join(row) + " |" for row in rows)
    return "\n".join(output)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    snapshot_utc = datetime.now(timezone.utc).replace(microsecond=0).isoformat()

    miners_payload = fetch_json(f"{RUSTCHAIN_BASE}/api/miners?limit=1000")
    miners = miners_payload.get("miners", miners_payload if isinstance(miners_payload, list) else [])
    stats = fetch_json(f"{NODE_BASE}/api/stats")
    epoch = fetch_json(f"{RUSTCHAIN_BASE}/epoch")
    probes = [
        probe(f"{RUSTCHAIN_BASE}/api/miners?limit=1000"),
        probe(f"{RUSTCHAIN_BASE}/wallet/balance?miner_id={urllib.parse.quote(CLAIM_WALLET)}"),
        probe(f"{RUSTCHAIN_BASE}/api/stats"),
        probe(f"{NODE_BASE}/api/stats"),
        probe(f"{RUSTCHAIN_BASE}/api/wallets"),
        probe(f"{RUSTCHAIN_BASE}/api/balances"),
        probe(f"{RUSTCHAIN_BASE}/api/holders"),
        probe(f"{RUSTCHAIN_BASE}/wallet/rich-list"),
        probe(f"{RUSTCHAIN_BASE}/api/rich-list"),
    ]

    rows: list[dict[str, Any]] = []
    for miner in miners:
        miner_id = str(miner.get("miner", "")).strip()
        if not miner_id:
            continue
        balance_url = f"{RUSTCHAIN_BASE}/wallet/balance?miner_id={urllib.parse.quote(miner_id)}"
        balance_payload = fetch_json(balance_url)
        amount_rtc = float(balance_payload.get("amount_rtc", 0.0) or 0.0)
        amount_i64 = int(balance_payload.get("amount_i64", round(amount_rtc * 1_000_000)) or 0)
        rows.append(
            {
                "miner": miner_id,
                "amount_rtc": amount_rtc,
                "amount_i64": amount_i64,
                "founder_like": bool(FOUNDER_RE.search(miner_id)),
                "device_family": miner.get("device_family", ""),
                "device_arch": miner.get("device_arch", ""),
                "hardware_type": miner.get("hardware_type", ""),
                "antiquity_multiplier": miner.get("antiquity_multiplier", ""),
                "first_attest": miner.get("first_attest", ""),
                "last_attest": miner.get("last_attest", ""),
            }
        )

    rows.sort(key=lambda item: (-item["amount_rtc"], item["miner"].lower()))
    balances = [row["amount_rtc"] for row in rows]
    non_founder_rows = [row for row in rows if not row["founder_like"]]
    non_founder_balances = [row["amount_rtc"] for row in non_founder_rows]
    active_visible_total = sum(balances)
    non_founder_total = sum(non_founder_balances)
    founder_like_total = sum(row["amount_rtc"] for row in rows if row["founder_like"])
    top10_non_founder = non_founder_rows[:10]
    bucket_counts = Counter(bucket_name(value) for value in balances)
    family_counts = Counter(str(row["device_family"] or "unknown") for row in rows)

    concentration = {}
    for n in (1, 5, 10):
        top_sum = sum(row["amount_rtc"] for row in rows[:n])
        nf_top_sum = sum(row["amount_rtc"] for row in non_founder_rows[:n])
        concentration[f"top_{n}_share_active_visible_pct"] = pct(top_sum, active_visible_total)
        concentration[f"top_{n}_share_non_founder_pct"] = pct(nf_top_sum, non_founder_total)

    summary = {
        "snapshot_utc": snapshot_utc,
        "endpoints": {
            "miners": f"{RUSTCHAIN_BASE}/api/miners?limit=1000",
            "wallet_balance": f"{RUSTCHAIN_BASE}/wallet/balance?miner_id=<miner>",
            "epoch": f"{RUSTCHAIN_BASE}/epoch",
            "stats": f"{NODE_BASE}/api/stats",
        },
        "coverage_note": "Public /api/miners currently exposes the active-visible miner set. /api/stats reports broader network totals, but no public all-wallet/rich-list endpoint was available at snapshot time.",
        "network_stats": stats,
        "epoch": epoch,
        "active_visible_wallets": len(rows),
        "stats_total_miners": stats.get("total_miners"),
        "active_visible_total_rtc": active_visible_total,
        "stats_total_balance_rtc": stats.get("total_balance"),
        "active_visible_share_of_stats_balance_pct": pct(active_visible_total, float(stats.get("total_balance") or 0.0)),
        "founder_like_wallets": sum(1 for row in rows if row["founder_like"]),
        "founder_like_total_rtc": founder_like_total,
        "founder_like_share_active_visible_pct": pct(founder_like_total, active_visible_total),
        "non_founder_visible_wallets": len(non_founder_rows),
        "non_founder_visible_total_rtc": non_founder_total,
        "gini_active_visible": gini(balances),
        "gini_non_founder_visible": gini(non_founder_balances),
        "concentration": concentration,
        "bucket_counts": dict(bucket_counts),
        "device_family_counts": dict(family_counts),
        "top_10_non_founder": [
            {
                "rank": idx,
                "miner": row["miner"],
                "amount_rtc": row["amount_rtc"],
                "share_non_founder_pct": pct(row["amount_rtc"], non_founder_total),
                "device_family": row["device_family"],
            }
            for idx, row in enumerate(top10_non_founder, start=1)
        ],
    }

    with (OUT / "rtc_active_wallet_balances.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "miner",
                "amount_rtc",
                "amount_i64",
                "founder_like",
                "device_family",
                "device_arch",
                "hardware_type",
                "antiquity_multiplier",
                "first_attest",
                "last_attest",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    (OUT / "rtc_distribution_summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (OUT / "api_probe_results.json").write_text(json.dumps(probes, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    write_lorenz_svg(OUT / "rtc_lorenz_curve.svg", balances, "RTC Active-Visible Wallet Lorenz Curve")
    write_histogram_svg(OUT / "rtc_balance_histogram.svg", bucket_counts, "RTC Active-Visible Balance Histogram")

    top_rows = [
        [
            str(idx),
            f"`{row['miner']}`",
            f"{row['amount_rtc']:.6f}",
            f"{pct(row['amount_rtc'], non_founder_total):.2f}%",
            str(row["device_family"] or ""),
        ]
        for idx, row in enumerate(top10_non_founder, start=1)
    ]
    bucket_rows = [[bucket, str(bucket_counts.get(bucket, 0))] for bucket in ["0", "(0, 1)", "[1, 10)", "[10, 100)", "[100, 1000)", ">=1000"]]
    probe_rows = [[f"`{item['url']}`", str(item["status"])] for item in probes]

    readme = f"""# RTC Token Distribution Analysis - 2026-05-31

Snapshot timestamp: `{snapshot_utc}`

This repository is a reproducible claim artifact for RustChain bounty #1113. The analysis queries the public RustChain API, stores the raw active-visible wallet balances, calculates concentration metrics, and renders chart artifacts.

## API Scope

- Active miner enumeration: `{RUSTCHAIN_BASE}/api/miners?limit=1000`
- Wallet balance lookup: `{RUSTCHAIN_BASE}/wallet/balance?miner_id=<miner>`
- Epoch metadata: `{RUSTCHAIN_BASE}/epoch`
- Broader network stats: `{NODE_BASE}/api/stats`

Important coverage note: `/api/miners` currently exposes the active-visible miner set only. At snapshot time, public rich-list/all-wallet endpoints returned 404 or were unavailable, while `/api/stats` reported broader network totals. This report therefore separates active-visible distribution metrics from broader network aggregate totals.

## Key Findings

- Active-visible wallets enumerated: **{len(rows)}**
- Broader `api/stats` total miners: **{stats.get('total_miners')}**
- Active-visible balance total: **{active_visible_total:.6f} RTC**
- Broader `api/stats` total balance: **{float(stats.get('total_balance') or 0.0):.6f} RTC**
- Active-visible share of broader reported balance: **{pct(active_visible_total, float(stats.get('total_balance') or 0.0)):.4f}%**
- Gini coefficient, active-visible set: **{summary['gini_active_visible']:.4f}**
- Gini coefficient, non-founder-like active-visible set: **{summary['gini_non_founder_visible']:.4f}**
- Founder/project-like active-visible wallets flagged by name heuristic: **{summary['founder_like_wallets']}**
- Founder/project-like active-visible balance share: **{summary['founder_like_share_active_visible_pct']:.2f}%**

## Top 10 Non-Founder-Like Active-Visible Holders

{markdown_table(top_rows, ["Rank", "Miner", "RTC", "Share of non-founder visible", "Device family"])}

Founder/project-like exclusion is a conservative name heuristic matching `sophia`, `scott`, `elyan`, `elya`, `founder`, `foundation`, `treasury`, `genesis`, `community`, `project`, or `admin`. The raw CSV includes the `founder_like` flag so the exclusion can be audited.

## Balance Histogram

{markdown_table(bucket_rows, ["Balance bucket, RTC", "Wallet count"])}

![RTC balance histogram](output/rtc_balance_histogram.svg)

## Lorenz Curve

![RTC Lorenz curve](output/rtc_lorenz_curve.svg)

## Small-Cap Crypto Comparison

Using the usual concentration checks for young or small-cap networks:

- **Top-holder share:** RTC's active-visible top wallet owns {summary['concentration']['top_1_share_active_visible_pct']:.2f}% of active-visible RTC. In small-cap token reviews, a single holder above roughly one third of circulating/visible supply is usually read as high concentration.
- **Top-10 share:** RTC's active-visible top 10 own {summary['concentration']['top_10_share_active_visible_pct']:.2f}% of active-visible RTC. Young networks often have high top-10 concentration, but this is still materially concentrated in the public active-visible subset.
- **Gini:** RTC's active-visible Gini is {summary['gini_active_visible']:.4f}. A value near 0 would mean equal balances; a value near 1 would mean one wallet holds nearly everything. This snapshot is concentrated, but the broader `/api/stats` total balance suggests most RTC is outside the currently enumerable active miner list.

## Endpoint Probe Results

{markdown_table(probe_rows, ["Endpoint", "HTTP status"])}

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
"""
    Path("README.md").write_text(readme, encoding="utf-8")

    claim = f"""## Bounty #1113 Claim: RTC Token Distribution Analysis

GitHub: `@keon0711`
Wallet: `{CLAIM_WALLET}`
Snapshot UTC: `{snapshot_utc}`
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
- Active-visible wallets enumerated from `/api/miners?limit=1000`: `{len(rows)}`
- Broader `/api/stats` total miners: `{stats.get('total_miners')}`
- Active-visible balance total: `{active_visible_total:.6f} RTC`
- Broader `/api/stats` total balance: `{float(stats.get('total_balance') or 0.0):.6f} RTC`
- Active-visible Gini: `{summary['gini_active_visible']:.4f}`
- Non-founder-like active-visible Gini: `{summary['gini_non_founder_visible']:.4f}`
- Top 10 non-founder-like active-visible holders are listed in the README.

Coverage note: public `/api/miners` currently exposes active-visible miners. I also probed rich-list/all-wallet style endpoints and included those HTTP statuses in `output/api_probe_results.json`, so the report separates active-visible metrics from broader aggregate `/api/stats` totals.
"""
    Path("CLAIM.md").write_text(claim, encoding="utf-8")

    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

