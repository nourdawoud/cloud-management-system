# Cloud Management System

A beginner-friendly Cloud Management System built with **Python**, **Flask**, **QEMU**, and **Docker**.

## Project overview

The system will provide a simple web dashboard for managing virtual machines, Docker images, and containers.

## Required features

### Virtual machine management (QEMU)
- Create a VM by entering CPU, memory, and disk settings.
- Support interactive input and configuration-file input.

### Docker image management
- Create a Dockerfile by specifying its path and contents.
- Build a Docker image using an image name and tag.
- List local Docker images.
- Search local images by name or tag.
- Search Docker Hub and pull an image.

### Container management
- List running containers.
- Stop a selected container.

## Planned enhancements

After the required features are implemented and tested, the team may add:
- Resource monitoring.
- Activity logs.
- VM templates.
- Clear validation and error messages.

## Technology stack

- Python
- Flask
- QEMU
- Docker
- HTML, CSS, and JavaScript

## Team branches

Each member should work on their own branch:

| Team member | Branch | Responsibility |
|---|---|---|
| Abdullah | `feature/vm-management` | QEMU VM creation, configuration, and listing |
| Noor | `feature/docker-images` | Dockerfile creation, image building, listing, searching, and pulling |
| You (repository owner) | `feature/web-dashboard` | Flask routes, dashboard pages, and navigation; coordinate integration |
| Nada | `feature/container-management` | Listing and stopping containers |
| Abdelrahman | `feature/monitoring-testing` | Testing, error handling, documentation, and optional monitoring enhancements |

## Suggested project structure

```text
cloud-management-system/
├── app.py
├── config.py
├── requirements.txt
├── modules/
│   ├── vm_manager.py
│   ├── docker_images.py
│   └── container_manager.py
├── templates/
├── static/
├── tests/
└── docs/
```

The team may adjust this structure as implementation progresses.

## GitHub workflow

1. Switch to your assigned feature branch before working.
2. Make small, focused commits with clear messages.
3. Push your branch to GitHub.
4. Open a Pull Request from your feature branch into `main`.
5. Ask another team member to review and test the changes.
6. Merge only after the Pull Request is reviewed and the changes work.

**Important:** Do not work directly on `main`. Keep the `main` branch stable.
