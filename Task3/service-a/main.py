import os
import requests
from flask import Flask, jsonify
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry.sdk.resources import Resource

SERVICE_NAME = "service-a"
SERVICE_B_URL = os.environ.get("SERVICE_B_URL", "http://service-b:8080")
OTEL_ENDPOINT = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "http://simplest-query:4317")

resource = Resource.create({"service.name": SERVICE_NAME})
provider = TracerProvider(resource=resource)
exporter = OTLPSpanExporter(endpoint=OTEL_ENDPOINT, insecure=True)
provider.add_span_processor(BatchSpanProcessor(exporter))
trace.set_tracer_provider(provider)
tracer = trace.get_tracer(SERVICE_NAME)

app = Flask(__name__)
FlaskInstrumentor().instrument_app(app)
RequestsInstrumentor().instrument()


@app.get("/")
def handle():
    with tracer.start_as_current_span("service-a.calculate-price") as span:
        span.set_attribute("service.role", "price-calculator")
        span.set_attribute("order.source", "service-a")

        response = requests.get(f"{SERVICE_B_URL}/", timeout=10)
        order_data = response.json()

        span.set_attribute("order.id", order_data.get("order_id", "unknown"))
        result = {
            "service": SERVICE_NAME,
            "status": "price_calculated",
            "order_id": order_data.get("order_id"),
            "price": 1500.00,
            "currency": "RUB",
        }
        return jsonify(result)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
