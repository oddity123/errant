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

### HTTP API contract (for Java / khankiddo)

Base URL (default): `http://<host>:8000`  
Content-Type: `application/json`  
Interactive OpenAPI: `http://<host>:8000/docs`  
No authentication header is required today.

#### `GET /health`

Liveness / readiness. Returns `200` when the spaCy/ERRANT annotator is loaded.

Response:

```json
{"status": "ok"}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `status` | string | Always `"ok"` on success |

Error: `503` if annotator is not ready (`{"detail":"Annotator not ready"}`).

#### `POST /v1/annotate`

Batch-classify grammatical error types for one or more original/corrected sentence pairs. Use this after your grammar-correction service produces the corrected text.

**Request body**

```json
{
  "sentences": [
    {
      "id": "1",
      "original": "This are a test.",
      "corrected": "These are a test."
    },
    {
      "id": "2",
      "original": "He go home.",
      "corrected": "He goes home."
    }
  ],
  "tokenise": true
}
```

| Field | Type | Required | Default | Meaning |
| --- | --- | --- | --- | --- |
| `sentences` | array | yes | — | At least one sentence pair; empty array → `422` |
| `sentences[].id` | string \| null | no | `null` | Client correlation id; echoed in the response |
| `sentences[].original` | string | yes | — | Learner / original English sentence (non-empty) |
| `sentences[].corrected` | string | yes | — | Corrected English sentence (non-empty) |
| `tokenise` | boolean | no | `true` | `true` = spaCy tokenizes raw text (recommended for Java). `false` = inputs are already whitespace-tokenized |

**Success response `200`**

```json
{
  "results": [
    {
      "id": "1",
      "original": "This are a test.",
      "corrected": "These are a test.",
      "edits": [
        {
          "o_start": 0,
          "o_end": 1,
          "o_str": "This",
          "c_start": 0,
          "c_end": 1,
          "c_str": "These",
          "type": "R:DET"
        }
      ],
      "error": null
    },
    {
      "id": "2",
      "original": "He go home.",
      "corrected": "He goes home.",
      "edits": [
        {
          "o_start": 1,
          "o_end": 2,
          "o_str": "go",
          "c_start": 1,
          "c_end": 2,
          "c_str": "goes",
          "type": "R:VERB:SVA"
        }
      ],
      "error": null
    }
  ]
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `results` | array | One entry per request sentence, **same order** as input |
| `results[].id` | string \| null | Echo of request `id` |
| `results[].original` | string | Echo of request `original` |
| `results[].corrected` | string | Echo of request `corrected` |
| `results[].edits` | array | ERRANT edits; empty if no change or on per-item failure |
| `results[].edits[].o_start` | int | Token start index in **original** (inclusive) |
| `results[].edits[].o_end` | int | Token end index in **original** (exclusive) |
| `results[].edits[].o_str` | string | Original token span text |
| `results[].edits[].c_start` | int | Token start index in **corrected** (inclusive) |
| `results[].edits[].c_end` | int | Token end index in **corrected** (exclusive) |
| `results[].edits[].c_str` | string | Corrected token span text |
| `results[].edits[].type` | string | ERRANT error type, e.g. `R:VERB:SVA`, `M:DET`, `R:SPELL` (operation + category) |
| `results[].error` | string \| null | Per-item error message; `null` on success. Batch still returns `200` if other items succeed |

**HTTP errors**

| Status | When |
| --- | --- |
| `422` | Invalid body (missing fields, empty `sentences`, empty `original`/`corrected`) |
| `503` | Annotator not loaded yet |

#### Java call example (JDK `HttpClient` + Jackson)

```java
// DTOs (Jackson / records — field names match JSON)
public record SentencePair(String id, String original, String corrected) {}
public record AnnotateRequest(List<SentencePair> sentences, Boolean tokenise) {}
public record EditOut(int o_start, int o_end, String o_str,
                      int c_start, int c_end, String c_str, String type) {}
public record SentenceResult(String id, String original, String corrected,
                             List<EditOut> edits, String error) {}
public record AnnotateResponse(List<SentenceResult> results) {}

String baseUrl = "http://127.0.0.1:8000"; // or your server
ObjectMapper mapper = new ObjectMapper();

AnnotateRequest req = new AnnotateRequest(
    List.of(
        new SentencePair("1", "This are a test.", "These are a test."),
        new SentencePair("2", "He go home.", "He goes home.")
    ),
    true
);

HttpRequest httpReq = HttpRequest.newBuilder()
    .uri(URI.create(baseUrl + "/v1/annotate"))
    .header("Content-Type", "application/json")
    .POST(HttpRequest.BodyPublishers.ofString(mapper.writeValueAsString(req)))
    .build();

HttpResponse<String> httpRes = HttpClient.newHttpClient()
    .send(httpReq, HttpResponse.BodyHandlers.ofString());

if (httpRes.statusCode() != 200) {
    throw new IllegalStateException("ERRANT HTTP " + httpRes.statusCode() + ": " + httpRes.body());
}
AnnotateResponse body = mapper.readValue(httpRes.body(), AnnotateResponse.class);
for (SentenceResult r : body.results()) {
    if (r.error() != null) {
        // handle per-item failure
        continue;
    }
    for (EditOut e : r.edits()) {
        // e.type() e.g. "R:VERB:SVA"
    }
}
```

If you use Spring `WebClient` / `RestClient`, POST the same JSON to `/v1/annotate` and bind to equivalent POJOs. Prefer setting `tokenise` to `true` (or omit it) when sentences are normal English from your GEC model.

### Deploy HTTP service to a server

Preferred path: build a Docker image, export a tarball, upload manually, then load and run on the server. Image tag: `errant-service:latest`. API listens on port `8000` (`GET /health`, `POST /v1/annotate`). No auth in the current service — prefer private network or put a reverse proxy in front for public exposure.

#### 1. Build and export (dev machine / this Cloud Agent)

```bash
# From repo root
docker build -t errant-service:latest .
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
