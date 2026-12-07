# Performance benchmark

- **Run at:** 2026-12-07 10:36 UTC
- **Git commit:** `396e978f45cd37e3bd6214288ab1b7bf8d2c52c4`
- **Mode:** offline (rule-based agents); **Dataset:** `datasets/evaluation/core/incident_eval.jsonl`
- **Environment:** Python 3.14.6 on Windows-11 (12 CPUs)

End-to-end workflow latency (investigate -> retrieve -> diagnose -> plan -> approval decision).

| Concurrency | Runs | Errors | Throughput (runs/s) | p50 (ms) | p95 (ms) | p99 (ms) | Max (ms) |
|---|---|---|---|---|---|---|---|
| 1 | 48 | 0 | 92.0 | 9.8 | 21.8 | 31.2 | 34.9 |
| 4 | 48 | 0 | 71.7 | 47.4 | 102.7 | 113.1 | 114.9 |
| 16 | 48 | 0 | 115.5 | 125.0 | 171.1 | 181.6 | 189.7 |
