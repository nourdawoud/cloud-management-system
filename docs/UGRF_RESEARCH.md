# UGRF research plan — proposed, not evaluated

**Proposed title:** CloudSphere: Resource-Aware Cloud and Virtualization Management System.

**Question:** Does a transparent resource-aware recommendation policy reduce rejected/unsafe VM deployment requests while preserving workload performance compared with fixed and manual resource allocation on a constrained local host?

**Current implementation:** host snapshots and a preliminary threshold-based CPU/RAM advisory; no workload profiling, automatic scheduler or learned model yet. First validate all management functions. Perform a literature review before making novelty claims.

## Experimental design

Compare manual user-requested allocations, a predeclared fixed configuration, and a proposed resource-aware policy using the same workload, host, VM images, versions, initial conditions and host reserve. Predefine policy rules and constraints before collecting evaluation results. Randomize method order, repeat at least five times per scenario initially and increase repetitions if variability is high. Record workload type, concurrent workload, requested/assigned CPU/RAM, host snapshot, outcome, elapsed time, workload throughput/latency, and peak memory. Define errors and successful deployment before running experiments. Measure host and Docker engine resource use separately where relevant. Avoid deliberately exhausting the host; stop experiments at a predeclared safety limit. Report all runs, failures, descriptive statistics and uncertainty; do not invent numbers. A policy that rejects more requests may improve safety but reduce useful throughput: report trade-offs, not only successes.

## Five-person work allocation (proposed)

| Owner | Deliverable |
|---|---|
| Member 1 | VM operations and lifecycle validation |
| Member 2 | Docker operations and limits validation |
| Member 3 | Monitoring, workload telemetry and data export |
| Member 4 | Recommendation policy, baselines and experimental protocol |
| Member 5 | Dashboard, integration, reproducible report and release documentation |

Each contributor owns tests and a feature branch; no results claim until evidenced.
