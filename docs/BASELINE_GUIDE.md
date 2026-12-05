# CloudSphere — repaired course baseline

Independent implementation of the twelve operations found in the reference project (https://github.com/MennaSherieff/Cloud-Management-and-Virtualization-System, reviewed revision ae8079e1c98dae71e026cc4337a76792cb7ffd76). This package does not copy the original source tree; it implements the same functional requirements using Python and Streamlit. No GitHub repository was modified. It does not include the proposed UGRF research engine yet.

## Run on Windows

Prerequisites: Python 3.10+ (3.12 recommended), Docker Desktop running in Linux-container mode, QEMU with `qemu-img` and `qemu-system-x86_64` on PATH, a local x86-64 bootable installation ISO, and an internet connection for installation and Docker Hub. Use a trusted local user only; this application controls the host's Docker and QEMU tools. Do not expose it to other users or a network. No authentication or isolation boundary is implemented.

Open PowerShell in the extracted folder containing `app.py`:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Or run `powershell -ExecutionPolicy Bypass -File .\start.ps1` if you intentionally permit the local script for that process. The manual commands above avoid changing execution policy. Open http://localhost:8501 and use **Environment check** first. It checks Docker CLI, Docker Engine, QEMU and qemu-img independently.

## Manual acceptance tests (not yet executed)

Use a dedicated test host and only disposable project containers. Capture screenshots and logs for each test. A passing unit test is not proof of real Docker or QEMU operation.

| ID | Dashboard operation | Input / setup | Expected |
|---|---|---|---|
| 01 | Create VM (Interactive) | demo, 2 cores, 2048 MB, 10G, real local ISO | New unique QCOW2, graphical QEMU boot window; verify installer opens |
| 02 | Create VM from Config File | Edit and upload configs/vm.example.txt; close first VM if resources are limited | Independent VM and disk; installer opens |
| 03 | Create Dockerfile | Existing disposable directory, `FROM alpine:3.22` | Dockerfile created; second write blocked unless confirmed |
| 04 | Build Docker Image | Actual Dockerfile path, cloudsphere-demo:1 | Build succeeds; tag appears locally |
| 05 | List Local Docker Images | After build | cloudsphere-demo:1 is listed |
| 06 | Search Local Docker Image | cloudsphere-demo:1 | Matching repository and tag appear |
| 07 | Search DockerHub Images | alpine | Search results appear |
| 08 | Pull Docker Image | alpine:3.22 | Image is pulled and listed |
| 09 | List Running Containers | Start disposable test container below | cloudsphere-test appears |
| 10 | List All Containers | After stopping test container | Stopped cloudsphere-test still appears |
| 11 | Stop Container | cloudsphere-test; confirmation enabled | Test container exits |
| 12 | Delete Container | Stopped cloudsphere-test; confirmation enabled | Test container removed |

For tests 09–12 create a disposable running container from PowerShell after pulling the image:

```powershell
docker run -d --name cloudsphere-test alpine:3.22 sleep 600
```

If that name already exists, choose another unique test name and use it consistently. Do not stop or remove other containers. Close the QEMU window normally after the VM tests. The application does not yet manage restarting or deleting VM instances; generated disks/logs are in `vm_data/` and can be inspected or removed manually only after their VM is stopped. The ISO is not bundled. A startup check only shows the QEMU process survived one second; it does not prove the guest OS booted. QEMU uses user networking and no explicit hardware acceleration options, so performance can vary. The disk is sparse QCOW2; configured capacity is not guaranteed free physical storage.

## Automated verification

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

See `TEST_RESULTS.txt` for the actual isolated test run. Tests use temporary filesystem data and mocked Docker/QEMU subprocesses, not real virtualization. Streamlit was unavailable in the test environment, so the UI was only syntax-checked. No full end-to-end tests, Windows compatibility verification, guest boot verification, or security audit have been performed. Host RAM/CPU checks are conservative point-in-time guards, not resource reservations or guarantees. Long Docker builds/pulls wait for completion and can time out; inspect Docker state before retrying.

## Scope after acceptance

Phase 2: lifecycle management, metrics, resource history, and dashboard improvements. Phase 3: resource-aware recommendations and controlled benchmarking against a fixed/manual allocation baseline. No research improvement is claimed yet. Obtain the original author's permission before incorporating their original code.
