# CloudSphere — Cloud Management & Virtualization

A local, educational management dashboard for QEMU virtual machines and Docker images/containers. Developed for Cloud Computing and Networking; extended toward a resource-aware UGRF research prototype. **Development release, not production software.**

## What it does

| Area | Capabilities |
|---|---|
| QEMU | Interactive and configuration-file creation, isolated QCOW2 disks, boot from ISO, registered VM list/status, start from ISO or installed disk, confirmed forced stop and deletion of stopped registered VMs |
| Docker | Dockerfile creation, build/list/search/pull images, list/stop/delete containers, run/start/restart containers, CPU/RAM limits, localhost port publishing, logs, stats, image removal |
| Host resources | CPU/RAM/disk snapshots and cumulative network counters |
| Resource advisor | Explainable rules for requested VM CPU and RAM against a host snapshot and configurable memory reserve |

## Architecture

```mermaid
flowchart TD
    U[Local user] --> S[Streamlit dashboard]
    S --> V[VM operations and registry]
    S --> D[Docker operations]
    S --> M[Host monitoring and advisory rules]
    V --> Q[QEMU and qemu-img]
    D --> E[Docker CLI and Engine]
    M --> P[psutil]
    V --> R[Local VM metadata and disks]
```

Python executes commands as argument lists without a shell. QEMU is a separate native window. Docker runs through the locally configured Engine, not through a cloud service. VM metadata is stored beside disks; pre-existing baseline VMs are intentionally not imported.

## Windows setup

Requirements: Python 3.12 recommended, Docker Desktop running in Linux-container mode, QEMU for Windows, and a downloaded bootable x86-64 ISO. Keep adequate free space on system and VM storage drives. The ISO and external binaries are not bundled.

Clone the repository or extract the release to a folder with adequate space. Do not copy runtime `vm_data` from the baseline. In PowerShell in the repository root:

```powershell
python -m venv .venv
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install -r requirements.txt --index-url https://pypi.org/simple
# If QEMU is not already on PATH, use its actual installation directory:
# $env:Path += ';D:\QEMU'
& $python -m pip check
& $python -m unittest discover -s tests -v
& $python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8503
```

Reuse a compatible existing environment instead of reinstalling if available. The QEMU PATH setting is session-local. Open http://127.0.0.1:8503 and run Environment check. Use a single dashboard instance.

## Usage and verification

See [acceptance plan](docs/ACCEPTANCE.md) for test inputs, expected outcomes and evidence status. [Baseline guide](docs/BASELINE_GUIDE.md) records earlier usage. Copy `configs/vm.example.txt` and replace its placeholder ISO path with an actual local ISO path. The known successful test used CorePure64 Linux with 1 vCPU, 512 MB RAM and 2G disk. Tiny Core is live-booted from ISO; this is not evidence that the guest is installed to disk. Use `sudo poweroff` inside the guest for normal shutdown. Only use forced stop on disposable VMs when necessary.

## Repository layout

```text
app.py                     Streamlit UI
cloudsphere/commands.py    Subprocess execution and environment checks
cloudsphere/vm_ops.py      Input validation, disk creation and VM launch
cloudsphere/registry.py    VM metadata, lifecycle and process verification
cloudsphere/docker_ops.py  Docker operations
cloudsphere/monitoring.py  Host metrics and rule-based advice
configs/                   Example VM configuration
tests/                     Automated tests
docs/                      Acceptance, research plan and baseline guide
.github/workflows/         Automated test workflow on push/PR (remote run pending)
```

## Evidence and limitations

- Baseline: user-reported real Windows integration evidence in the project conversation for all 12 original features (10 Docker, 2 QEMU ISO boots).
- This development release: 43 automated tests passed in both the reported Windows session and the assistant's Linux environment. External commands are mocked in the unit tests; local file and host snapshot tests are real. User-provided Windows integration results are recorded in [release validation](docs/RELEASE_VALIDATION.md). Full baseline regression on this release is still pending. No independent inspection of the user's machine was performed.
- UTF-8 decoding is explicitly selected to address reported Docker output corruption; the tested logs and stats were readable; repeat Docker Hub search to verify the original encoding issue.
- VM status checks process identity, not guest health. The registry assumes a trusted single user and no concurrent mutations, manual metadata edits, or external launches using the same managed disks. Interrupted launches can leave an unverified record; inspect manually. Forced termination risks data loss. Legacy baseline VMs are not managed.
- Resource advisor is a preliminary rule-based demonstration, not adaptive scheduling, ML, a reservation, or a performance guarantee. Host memory and Docker Engine memory are different on Windows.
- No authentication or multi-tenant isolation; bind to localhost only. Do not expose publicly. Docker access is privileged; use trusted images and Dockerfiles. Building and pulling can take time; operations are synchronous except VM launch.
- Disk images grow dynamically. Initial free-space guard is not capacity reservation. Full persistent guest installation, load testing, concurrent operation safety, snapshots and advanced networking are not validated.

## Research and next steps

See [UGRF research plan](docs/UGRF_RESEARCH.md). Complete remaining Windows acceptance and course requirements, then collect repeatable workload results. No claim of improved performance or novelty has been established.

## Credits and repository hygiene

The public [reference project](https://github.com/MennaSherieff/Cloud-Management-and-Virtualization-System) was studied for requirements and behavior. This implementation is an independently written baseline and extension, not a redistribution of the reference files. Follow course rules for disclosure of AI assistance and acknowledge the reference. Preserve the team's existing repository license; confirm it with the owner before publishing. Do not commit `.venv`, ISO files, QCOW2 images, logs, runtime metadata, credentials or private evidence. Each team member should own and test their contribution.
