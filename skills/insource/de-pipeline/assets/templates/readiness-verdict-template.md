# Consumer & Chart Readiness Verdict Template

Attach this contract when sources differ in cadence, coverage, or quality (`[Cadence & Frequency Alignment]`, `[Consumer / Chart Readiness Verdict]`).

---

## 1. Readiness Thresholds

| Metric / Signal | Healthy Threshold (`Renderable`) | Caveated Threshold (`RenderableWithCaveat`) | Suppress Condition (`NotComparable`) |
|---|---|---|---|
| **Active Cadence Mismatch** | Identical bucket cadence | Resampled/normalized cleanly (bucket or rate) | Raw unaligned snapshot vs. periodic series |
| **Field Coverage Ratio** | `>= 90%` non-`Absent` | `50% – 89%` non-`Absent` | `< 50%` coverage in active comparison |
| **`Unrecoverable` Rate** | `< 5%` | `5% – 20%` (quarantined rows excluded) | `> 20%` unrecoverable (upstream breakage) |
| **Minimum Sample Count** | `>= N` per series | Between `M` and `N` | `< M` total valid observations |

---

## 2. Wire Output Shape

```json
{
  "verdict": "RenderableWithCaveat",
  "alignmentApplied": "bucket_48h_common_window",
  "reasons": [
    "Source 'provider_b' updates every 48h; series resampled to 2-day windows."
  ],
  "lineageSummary": [
    {
      "sourceId": "provider_a",
      "validCount": 1420,
      "inferredDriftCount": 18,
      "unrecoverableCount": 2,
      "absentCount": 40
    }
  ]
}
```

---

## 3. Consumer Rendering Contract
- **`Renderable`:** Render visual normally.
- **`RenderableWithCaveat`:** Render visual + display caveat badge/caption summarizing `reasons` & `alignmentApplied`.
- **`NotComparable` / `Suppressed`:** Do **not** render misleading axis/series; display explicit diagnostic notice naming missing comparability prerequisites.
