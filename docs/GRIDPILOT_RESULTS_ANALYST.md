# GridPilot Results Analyst — initial engineering core

This branch introduces a deterministic, software-neutral analysis core inside
the existing PSCAD MCP repository. It does not change PSCAD execution tools.

## Scope

- Typed sampled-channel and dataset models.
- Wide CSV import with explicit unit mapping.
- Basic signal statistics, steady-window means, extrema, peak sample-to-sample
  slope and absolute-band settling-time detection.
- Frequency nadir, zenith and sample-to-sample RoCoF metrics.
- Unit and time-vector validation.
- Unit tests using analytically known synthetic signals.

## Important limitations

1. This is an initial core, not a validated grid-code compliance engine.
2. The settling tolerance is an absolute signal-unit band. It is not a
   percentage unless a caller explicitly converts it.
3. RoCoF is currently the maximum sample-to-sample derivative. It is
   noise-sensitive and must not be treated as a protection-grade RoCoF
   measurement. Filtering and derivative-method selection are future work.
4. Automatic event detection, damping estimation, PSOUT integration,
   PSS/E OUT integration, plots, reports and AI interpretation are not yet
   implemented.
5. The importer expects a wide CSV with a numeric time column and numeric
   signal columns. Channel units must be supplied explicitly.
6. No project acceptance limits are embedded. Criteria must come from an
   identified specification or standard.

## Quick start

```python
from pscad_mcp.analysis import load_csv, analyse_signal

dataset = load_csv(
    "results.csv",
    units={"POI_V": "pu", "SYNCON_Q": "MVAr"},
    software="PSCAD",
)
metrics = analyse_signal(
    dataset.channels["POI_V"],
    initial_window_s=(0.0, 0.5),
    final_window_s=(8.0, 10.0),
    settling_tolerance=0.01,
)
print(metrics)
```

## Tests

```bash
python -m unittest tests.test_gridpilot_analysis -v
```
