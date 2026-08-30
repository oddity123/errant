# AGENTS.md

## Cursor Cloud specific instructions

ERRANT is a Python library + CLI (`errant`) for grammatical error annotation, plus an optional FastAPI HTTP service under `service/` for remote batch annotation. There are **no databases**; the HTTP service is a one-process uvicorn app (spaCy model loaded at startup). Usage details (CLI flags, API, HTTP) live in `README.md`.

### Environment layout

- Dependencies are installed into a virtualenv at `/workspace/errant_env` (git-ignored). The startup update script recreates/refreshes it, so you do not need to install anything manually.
- Run tools via the venv without activating it, e.g. `errant_env/bin/python ...`, `errant_env/bin/errant_parallel ...`. Alternatively `source errant_env/bin/activate` for an interactive shell.
- The spaCy English model `en_core_web_sm` is required for parsing/annotation and is installed by the update script; ERRANT fails to load without it.
- HTTP service deps: `errant_env/bin/pip install -r service/requirements.txt` (fastapi / uvicorn), then start with `errant_env/bin/uvicorn service.app:app --host 0.0.0.0 --port 8000` from the repo root.

### Lint / test / build

- There is **no automated test suite and no linter config** in this repo (no `tests/`, `pytest`, `tox`, `ruff`, `flake8`, or CI config). Do not expect a `make test` / `pytest` target to exist.
- The package builds via `hatchling` (see `pyproject.toml`); for development the editable install (`errant_env/bin/pip install -e .`) is what you want, not a production build.

### Quick smoke test

Library:

```bash
errant_env/bin/python -c "import errant; a=errant.load('en'); print([e.type for e in a.annotate(a.parse('This are a test .'), a.parse('These are a test .'))])"
```

HTTP service (after `pip install -r service/requirements.txt` and starting uvicorn):

```bash
curl -s http://127.0.0.1:8000/health
curl -s http://127.0.0.1:8000/v1/annotate -H 'Content-Type: application/json' \
  -d '{"sentences":[{"id":"1","original":"This are a test.","corrected":"These are a test."}]}'
```

Request/response field details and Java client examples: see `README.md` → **HTTP Service**.

### Deploy HTTP service to a server

Preferred path: build a Docker image, export a tarball, upload manually, then load and run on the server. Image tag: `errant-service:latest`. API listens on port `8000` (`GET /health`, `POST /v1/annotate`). No auth in the current service — prefer private network or put a reverse proxy in front for public exposure.

#### 1. Build and export (dev machine / this Cloud Agent)

```bash
# From repo root (Dockerfile defaults to Aliyun Debian mirrors)
docker build -t errant-service:latest .
# Optional: Tsinghua / USTC / official
# docker build --build-arg DEBIAN_MIRROR=https://mirrors.tuna.tsinghua.edu.cn -t errant-service:latest .
mkdir -p dist
docker save errant-service:latest | gzip > dist/errant-service-latest.tar.gz
sha256sum dist/errant-service-latest.tar.gz
```

`dist/` is git-ignored. Expected size is roughly ~270MB compressed. In this Cloud Agent environment, large tarballs may not fit under `/opt/cursor/artifacts/` — keep the file under `/workspace/dist/` and download from the workspace.

#### 2. Upload to the server

```bash
# Example: scp from your laptop after downloading the tarball
scp dist/errant-service-latest.tar.gz user@YOUR_SERVER:/path/to/
```

#### 3. Load and run on the server

```bash
gunzip -c errant-service-latest.tar.gz | docker load
docker run -d --restart unless-stopped -p 8000:8000 --name errant-service errant-service:latest

curl -s http://127.0.0.1:8000/health
# Expect: {"status":"ok"}
```

Clients (e.g. khankiddo) call `http://SERVER_IP:8000/v1/annotate`. Same host as the Java app: use `http://127.0.0.1:8000`.

Useful ops:

```bash
docker logs -f errant-service
docker restart errant-service
docker rm -f errant-service
```

#### 4. Alternative: run without Docker on the server

```bash
git clone <repo> && cd errant
python3 -m venv errant_env
source errant_env/bin/activate
pip install -e .
pip install -r service/requirements.txt
python -m spacy download en_core_web_sm
uvicorn service.app:app --host 0.0.0.0 --port 8000
```

Use systemd/supervisor (or similar) to keep the process up in production.
