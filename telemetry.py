import os

from dotenv import load_dotenv

load_dotenv(override=False)

_initialized = False
_DELTA_TEMPORALITY = None


def _delta_temporality():
    global _DELTA_TEMPORALITY
    if _DELTA_TEMPORALITY is not None:
        return _DELTA_TEMPORALITY

    from opentelemetry.sdk.metrics._internal.instrument import (
        Counter,
        Histogram,
        ObservableCounter,
        ObservableGauge,
        ObservableUpDownCounter,
        UpDownCounter,
    )
    from opentelemetry.sdk.metrics.export import AggregationTemporality

    _DELTA_TEMPORALITY = {
        Counter: AggregationTemporality.DELTA,
        UpDownCounter: AggregationTemporality.DELTA,
        Histogram: AggregationTemporality.DELTA,
        ObservableCounter: AggregationTemporality.DELTA,
        ObservableUpDownCounter: AggregationTemporality.DELTA,
        ObservableGauge: AggregationTemporality.DELTA,
    }
    return _DELTA_TEMPORALITY


def _setup():
    global _initialized
    if _initialized:
        return
    _initialized = True

    # Disable OTel logs export — Python SDK logs support is still in development.
    os.environ.setdefault("OTEL_LOGS_EXPORTER", "none")
    # Use delta temporality so the OTLP metric exporter sends deltas, not cumulative sums.
    os.environ.setdefault("OTEL_EXPORTER_OTLP_METRICS_TEMPORALITY_PREFERENCE", "delta")

    from opentelemetry.sdk.resources import Resource

    resource = Resource.create(
        {
            "service.name": "test-django-app",
            "deployment.environment.name": "development",
            "service.version": "0.1.0",
        }
    )

    api_key = os.environ.get("DD_API_KEY")
    otlp_source = os.environ.get("DD_OTLP_SOURCE")

    # --- Traces (requires both DD_API_KEY and DD_OTLP_SOURCE) ---
    if api_key and otlp_source:
        from opentelemetry import trace
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor

        tracer_provider = TracerProvider(resource=resource)
        tracer_provider.add_span_processor(
            BatchSpanProcessor(
                OTLPSpanExporter(
                    endpoint="https://otlp.us3.datadoghq.com/v1/traces",
                    headers={
                        "dd-api-key": api_key,
                        "dd-otlp-source": otlp_source,
                    },
                )
            )
        )
        trace.set_tracer_provider(tracer_provider)

    meter_provider = None

    # --- Metrics (requires DD_API_KEY) ---
    if api_key:
        from opentelemetry import metrics
        from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
        from opentelemetry.sdk.metrics import MeterProvider
        from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader

        metric_exporter = OTLPMetricExporter(
            endpoint="https://otlp.us3.datadoghq.com/v1/metrics",
            headers={
                "dd-api-key": api_key,
                "dd-otel-metric-config": '{"resource_attributes_as_tags":true}',
            },
            preferred_temporality=_delta_temporality(),
        )
        meter_provider = MeterProvider(
            resource=resource,
            metric_readers=[PeriodicExportingMetricReader(metric_exporter)],
        )
        metrics.set_meter_provider(meter_provider)

    # --- Django instrumentation (always register so the app starts normally) ---
    from opentelemetry.instrumentation.django import DjangoInstrumentor

    instrumentor_kwargs = {}
    if meter_provider:
        instrumentor_kwargs["meter_provider"] = meter_provider
    DjangoInstrumentor().instrument(**instrumentor_kwargs)


_setup()
