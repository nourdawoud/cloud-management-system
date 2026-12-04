# Acceptance plan — development release

Record date, environment versions, input, expected and observed output, screenshot/log filename, and PASS/FAIL. Do not convert an expected result into a PASS. Use disposable test names and local ports only. Repeat the baseline tests in this release before accepting changes.

## Prior baseline evidence (Windows, user-provided conversation)

| # | Feature | Observed evidence |
|---|---|---|
| 1 | List local images | hello-world:latest, ID 1e4c05b897a7 |
| 2 | Search local images | exact hello-world:latest found |
| 3 | Search Docker Hub | nginx official result; corrupted punctuation in some descriptions |
| 4 | Pull image | nginx:alpine downloaded |
| 5 | Create Dockerfile | saved to project directory |
| 6 | Build image | cloudsphere-web:v1; test page returned Welcome to CloudSphere |
| 7 | Running containers | cloudsphere-test Up, port 8080 → 80 |
| 8 | All containers | cloudsphere-test and exited nice_carson |
| 9 | Stop | stopped cloudsphere-test; running list empty |
| 10 | Delete | cloudsphere-test absent; nice_carson remained |
| 11 | Interactive VM | CloudSphere-VM01; Tiny Core kernel output via uname -a |
| 12 | Config VM | CloudSphere-VM02; Linux shell visible |

These are prior baseline results, not new release results. Config example initially had a nonexistent ISO path and was correctly rejected. All 12 must be retested in the updated version. Installation on D: resolved the QEMU setup problem on the tested host.

## New release tests (planned scenarios)

See [release validation](RELEASE_VALIDATION.md) for observed Windows results and remaining checks.

| Test | Controlled action | Expected |
|---|---|---|
| DEV01 | Environment check | Docker and QEMU versions visible |
| DEV02 | Run Container with existing cloudsphere-web:v1, new name cs-dev-web, 1 CPU, 256 MB, host 8080, guest 80 | Container Up and browser at localhost:8080 shows test page; if port occupied choose 8081 |
| DEV03 | Container Logs and Stats for cs-dev-web | actual logs and resource snapshot |
| DEV04 | Stop, start, restart cs-dev-web | status changes as requested; verify after each action |
| DEV05 | Delete stopped disposable container; remove disposable image only if unneeded | selected resources absent; unrelated objects remain |
| DEV06 | Search Docker Hub and list containers | no mojibake in text; record if still present |
| DEV07 | Create disposable VM cs-dev-vm using local CorePure64 ISO | shell boots; registry shows Running |
| DEV08 | sudo poweroff in guest; refresh registry | Stopped; disk and metadata retained |
| DEV09 | Start stopped VM with ISO checkbox on | same ID and disk reused, guest boots |
| DEV10 | Shut guest down, then confirm Delete stopped VM | only selected disposable VM directory removed |
| DEV11 | Optional forced stop of disposable live-boot VM | verified QEMU process stops; do not use on valuable disks |
| DEV12 | Monitor and refresh | real host CPU/RAM/disk/network counters |
| DEV13 | Advisor with request below/above available RAM minus reserve | decision and reasons change; no deployment triggered |
| DEV14 | Invalid ISO, invalid disk size, missing image, duplicate container name | meaningful error; existing data retained |

Validate persistent boot from disk separately with an actually installed guest; do not treat an empty disk boot failure as a regression. Never use important data for deletion/force-stop tests.
