# AGENTS.md

## Cursor Cloud specific instructions

ERRANT is a standalone Python library + CLI (`errant`) for grammatical error annotation. There are **no servers, databases, or long-running services** — everything runs as one-shot CLI commands or an in-process Python API. Usage details (CLI flags, API) live in `README.md`.

### Environment layout

- Dependencies are installed into a virtualenv at `/workspace/errant_env` (git-ignored). The startup update script recreates/refreshes it, so you do not need to install anything manually.
- Run tools via the venv without activating it, e.g. `errant_env/bin/python ...`, `errant_env/bin/errant_parallel ...`. Alternatively `source errant_env/bin/activate` for an interactive shell.
- The spaCy English model `en_core_web_sm` is required for parsing/annotation and is installed by the update script; ERRANT fails to load without it.

### Lint / test / build

- There is **no automated test suite and no linter config** in this repo (no `tests/`, `pytest`, `tox`, `ruff`, `flake8`, or CI config). Do not expect a `make test` / `pytest` target to exist.
- The package builds via `hatchling` (see `pyproject.toml`); for development the editable install (`errant_env/bin/pip install -e .`) is what you want, not a production build.

### Quick smoke test

```bash
errant_env/bin/python -c "import errant; a=errant.load('en'); print([e.type for e in a.annotate(a.parse('This are a test .'), a.parse('These are a test .'))])"
```
