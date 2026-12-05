# CloudSphere v0.2 — release validation

Evidence recorded from the December 4–5, 2026 project session. Windows integration observations are supplied by the user; they are not independently captured by the assistant. This packaging revision changes documentation, ignore rules and the example ISO path only; application and test source are unchanged.

## Automated checks

- Windows: 43/43 tests passed (reported terminal output, 1.381 s), pip check passed.
- Linux: 43/43 tests passed on the packaged source; see TEST_RESULTS.txt. External tools are mocked; this is not a Linux integration test.
- CI workflow provided; no remote CI result claimed.
- Prior baseline: 12/12 happy-path Windows integration features observed on the earlier release, not a complete v0.2 regression.

## v0.2 Windows integration evidence

| Area | Observed result | Status |
|---|---|---|
| Environment | Docker engine and QEMU tools detected | PASS |
| VM creation and boot | Disposable 1 vCPU, 512 MB, 2G QCOW2 VM reached Tiny Core shell from ISO | PASS |
| VM registry/status | Running process observed, then stopped status | PASS |
| VM start | Same VM ID/disk; PID changed 21760 to 33372; guest shell visible | PASS |
| VM force stop | User reported force stop; later PID 33372 absent | Final state verified; action timing not independently captured |
| VM deletion | No registered VMs; Test-Path of disposable VM directory returned False | PASS |
| Docker run | Existing test image launched via UI; localhost test page returned Welcome to CloudSphere | PASS |
| Docker limits | inspect: NanoCpus=1000000000, Memory=268435456 bytes | PASS |
| Docker logs | Nginx startup and HTTP 200 access log | PASS |
| Docker stats | CPU 0.00%, RAM 8.672 MiB / 256 MiB, network and block I/O, PIDs 9 | PASS |
| Docker restart | running, new StartedAt 23:24:34 UTC compared to original 23:19:21 UTC | PASS |
| Docker stop/delete | UI reported completed for both operations | PASS |
| Docker image removal | Missing-image and dependent-container errors surfaced; after container deletion, untagged and deleted test image | PASS |
| Resource monitor | CPU 14.3%, RAM 81.7%, disk 42.6%, free 199.44 GiB, cumulative network bytes | PASS (snapshot only) |
| Advisor normal | 1 CPU, 512 MB RAM, 1024 MB reserve; max RAM 1963 MB; Passes snapshot rules | PASS |
| Advisor insufficient RAM | 1 CPU, 8192 MB RAM, 1024 MB reserve; max RAM 1967 MB; Review / reduce request with explanation | PASS |

## Remaining before final academic submission

1. Repeat the original baseline functions on v0.2, including config-file VM creation, Dockerfile/build/search/pull and list views. Verify original Docker Hub encoding issue. Test Docker start from stopped separately from restart.
2. Capture VM force-stop immediate process/status evidence if needed; normal guest shutdown method was not independently recorded. Persistent installed guest boot remains unverified.
3. Complete validation of malformed inputs, duplicate names, and recovery, plus repeatable performance tests. Test snapshots, ISO installation and advanced networking/SSH only after implementing or confirming their required behavior.
4. Confirm the university rubric against the implementation. No final course-completion or research-performance claim is made. Advisor is rules only, not automatic resource allocation or ML.
5. Review repository diff and license, push a feature branch, verify CI, and merge by team review.

**Decision:** conditional GO for a development branch, not a final academic or production release.
