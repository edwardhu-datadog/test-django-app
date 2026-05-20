# OpenTelemetry Instrumentation

## Dependencies added (`requirements.txt`)

| Package | Purpose |
|---|---|
| `opentelemetry-distro` | OTel distribution meta-package |
| `opentelemetry-sdk` | Core SDK (traces, metrics) |
| `opentelemetry-exporter-otlp` | OTLP HTTP/protobuf exporters |
| `opentelemetry-instrumentation-django` | Auto-instruments Django request spans |
| `python-dotenv` | Loads `.env` before SDK initializes |

## Files changed

| File | Change |
|---|---|
| `requirements.txt` | Added OTel packages above |
| `manage.py` | Sets `DJANGO_SETTINGS_MODULE`, then imports `telemetry` before Django runs |
| `telemetry.py` | New — bootstrap that configures providers and instruments Django |
| `.env.example` | New — placeholder env vars the user must fill in |

## How telemetry initializes

`manage.py` imports `telemetry` at module level (after setting `DJANGO_SETTINGS_MODULE`).
`telemetry._setup()` runs once (idempotent via `_initialized` flag) and:

1. Loads `.env` with `load_dotenv(override=False)` so real env vars are never overwritten.
2. Disables OTel logs export (`OTEL_LOGS_EXPORTER=none`) — Python SDK log support is still in development.
3. Sets delta temporality via `OTEL_EXPORTER_OTLP_METRICS_TEMPORALITY_PREFERENCE=delta`.
4. Builds a shared `Resource` (service name, environment, version) — override with env vars below.
5. If `DD_API_KEY` **and** `DD_OTLP_SOURCE` are set: configures a `TracerProvider` → `BatchSpanProcessor` → `OTLPSpanExporter` pointed at Datadog OTLP traces.
6. If `DD_API_KEY` is set: configures a `MeterProvider` → `PeriodicExportingMetricReader` → `OTLPMetricExporter` pointed at Datadog OTLP metrics.
7. Calls `DjangoInstrumentor().instrument()` regardless — so the app starts normally even when credentials are absent.

## Telemetry signals configured

| Signal | Configured | Notes |
|---|---|---|
| Traces | Yes | Requires `DD_API_KEY` + `DD_OTLP_SOURCE` |
| Metrics | Yes | Requires `DD_API_KEY`; uses delta temporality |
| Logs | No | Python OTel logs not configured — SDK support still in development |

## Existing run commands — unchanged

```bash
python manage.py runserver        # development
python manage.py runserver 0.0.0.0:8000  # bind all interfaces
```

No wrapper script or replacement launcher is needed. Telemetry is loaded automatically via the `import telemetry` line in `manage.py`.

## Required environment variables

Copy `.env.example` to `.env` and fill in real values. The `.env` file is gitignored.

```bash
cp .env.example .env
```

| Variable | Required for | Description |
|---|---|---|
| `DD_API_KEY` | Metrics + Traces | Your Datadog API key |
| `DD_OTLP_SOURCE` | Traces only | Datadog-provisioned OTLP source identifier |
| `OTEL_SERVICE_NAME` | Resource | Overrides the default `test-django-app` service name |
| `OTEL_RESOURCE_ATTRIBUTES` | Resource | e.g. `deployment.environment.name=production,service.version=1.2.0` |
| `OTEL_LOGS_EXPORTER` | Logs | Set to `none` (already defaulted in `telemetry.py`) |
| `OTEL_EXPORTER_OTLP_METRICS_TEMPORALITY_PREFERENCE` | Metrics | Set to `delta` (already defaulted in `telemetry.py`) |

## OTLP endpoints (Datadog us3 site)

| Signal | Endpoint |
|---|---|
| Traces | `https://otlp.us3.datadoghq.com/v1/traces` |
| Metrics | `https://otlp.us3.datadoghq.com/v1/metrics` |

## Local validation

```bash
pip install -r requirements.txt
DD_API_KEY=<key> DD_OTLP_SOURCE=<source> python manage.py runserver --noreload
curl http://127.0.0.1:8000/
```

Spans are flushed by `BatchSpanProcessor` on a background thread. Check Datadog APM for `test-django-app` after a few seconds.
