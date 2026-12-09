# Flask CI/CD Pipeline

![CI/CD](https://github.com/avalbad/flask-cicd-pipeline/actions/workflows/ci.yml/badge.svg)

A small Flask + Redis API wrapped in a complete DevOps workflow: containerization,
automated tests, security scanning, image publishing and optional deployment.
The app is intentionally simple; the focus is the **pipeline and container setup**.

## Architecture

```mermaid
flowchart LR
    Dev[Developer] -->|git push / PR| GH[GitHub]
    GH --> CI[GitHub Actions]
    subgraph CI [GitHub Actions]
        L[flake8 lint] --> T[pytest + coverage] --> B[Docker build] --> S[Trivy scan] --> P[Push to GHCR]
    end
    P --> D[Deploy via SSH - optional]
    D --> Srv[Ubuntu server: docker compose]
    Srv --> Prom[Prometheus] --> Graf[Grafana]
```

## Features

- **Multi-stage Dockerfile**: small runtime image, non-root user, built-in `HEALTHCHECK`
- **docker-compose**: app + Redis with healthchecks, `depends_on` health conditions,
  CPU/memory limits, read-only filesystem, dropped capabilities
- **GitHub Actions**: lint and tests on Python 3.11 / 3.12, image build with layer cache,
  **Trivy** scan (fails on fixable HIGH/CRITICAL CVEs), push to GitHub Container Registry
- **Optional SSH deploy** job (enabled with a repository variable)
- **Observability**: `/metrics` endpoint (Prometheus) + Grafana, via a compose profile

## Quick start

```bash
docker compose up --build -d
curl localhost:8000/health
curl -X POST localhost:8000/items -H 'Content-Type: application/json' -d '{"name":"docker"}'
curl localhost:8000/items
```

With monitoring (Prometheus on :9090, Grafana on :3000, login `admin`/`admin`):

```bash
docker compose --profile monitoring up -d
```

## API

| Method | Path       | Description                    |
|--------|------------|--------------------------------|
| GET    | `/`        | Service name and version       |
| GET    | `/health`  | Liveness + Redis connectivity  |
| GET    | `/items`   | List items                     |
| POST   | `/items`   | Add item `{"name": "..."}`     |
| GET    | `/metrics` | Prometheus metrics             |

## Local development

```bash
python -m venv .venv && source .venv/bin/activate
make install
make lint
make test
```

## CI/CD pipeline

| Stage | Tool | Purpose |
|-------|------|---------|
| Lint  | flake8 | Code style / static checks |
| Test  | pytest + pytest-cov | Unit tests on a Python matrix |
| Build | Docker Buildx | Multi-stage image with GHA cache |
| Scan  | Trivy | Block images with fixable HIGH/CRITICAL CVEs |
| Push  | GHCR | Tags: `latest`, commit SHA, git tags (`v*`) |
| Deploy | SSH (optional) | `docker compose pull && up -d` on the server |

### Enabling deployment

Set repository **variable** `DEPLOY_ENABLED=true` and **secrets**
`DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_SSH_KEY`. The server needs Docker and a
`docker-compose.yml` in `/opt/flask-cicd-pipeline` that references the GHCR image.

## Project layout

```
app/                 Flask application
tests/               pytest tests
monitoring/          Prometheus + Grafana provisioning
.github/workflows/   CI/CD pipeline
Dockerfile           Multi-stage build
docker-compose.yml   App, Redis, optional monitoring
```

## Security notes

Non-root container user, read-only root filesystem, all Linux capabilities dropped,
`no-new-privileges`, resource limits, and automated image vulnerability scanning.
Change the default Grafana password before exposing it anywhere.
