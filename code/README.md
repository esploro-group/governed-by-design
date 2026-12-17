# Companion code

Code for the *Governed by Design* series.

```
code/
├── governance/      # Governance & Risk: templates, checklists and GOV-4 replication scripts
└── implementation/  # Implementation & Operations: runnable companion code
```

## *Implementation & Operations* at a glance

| Part | Stack | Chapters | Status |
|------|-------|----------|--------|
| `implementation/config/jurisdictions/` | YAML profile (UK example) | IMP-5, IMP-9, IMP-10, IMP-21 | Runs; read by Python, Java and OPA |
| `implementation/python/` | Python 3.12, FastAPI, LiteLLM, LangGraph, MCP SDK v2 | IMP-6 to IMP-9, IMP-11 to IMP-14, IMP-16 | Runs; 59 offline tests |
| `implementation/java/` | Java 21, Spring Boot 3.5, LangChain4j 1.x | IMP-3 to IMP-7, IMP-10, IMP-13, IMP-14, IMP-21 | Builds; 22 tests |
| `implementation/policies/` | OPA 1.x, Rego v1 | IMP-5, IMP-21 | Runs; 15 policy tests |
| `implementation/kubernetes/` | Kustomize base + UK overlay | IMP-18 | Validated with kubeconform |
| `implementation/monitoring/` | Prometheus rules | IMP-16, IMP-19 | Validated with promtool |
| `implementation/ci-cd/` | GitHub Actions example | IMP-17 | Template |

Everything above runs **without API keys**. Parts that need a model, a
database or extra downloads are marked as such in each README, and the
parts that are sketches rather than working code are listed in
[`implementation/README.md`](implementation/README.md#what-is-a-sketch).

## Checks

From `code/implementation`:

```bash
# Python (3.11+)
cd python && pip install -r requirements-dev.txt && ruff check . && pytest -q && cd ..
python -m compileall -q python

# Java 21 (or: docker run --rm -v "$PWD":/w -w /w/java gradle:jdk21 gradle build)
cd java && ./gradlew build && cd ..

# Policies
docker run --rm -v "$PWD":/w -w /w openpolicyagent/opa:latest \
  test policies config/jurisdictions/uk.yaml -v

# Kubernetes manifests
kubectl kustomize kubernetes/overlays/uk \
  | docker run --rm -i ghcr.io/yannh/kubeconform:latest -strict -summary

# Prometheus rules
docker run --rm -v "$PWD/monitoring/prometheus:/p" --entrypoint promtool \
  prom/prometheus:latest check rules /p/rules/agent-alerts.yml
```

## How the book refers to this code

Every listing in *Implementation & Operations* starts with a comment. `Fragment; runnable
version: code/implementation/<path>` means a working version of the same idea is in
that file (the listing may be shortened). `Fragment: illustrative, not
compiled.` means there is no runnable counterpart.

## Not production code

This is teaching code for a fictional bank. It has demo data, no real
authentication on admin endpoints, and example thresholds. Nothing here is
legal or regulatory advice. Contributions are welcome: see the repository's
contributing guide.

## Licence

Code in `code/` is licensed under the Apache License 2.0 (see the
repository root). The book text is licensed separately.

The [GOV-4 two-card exercise](governance/exercises/gov-4-two-cards/) uses only the Python 3 standard library.
