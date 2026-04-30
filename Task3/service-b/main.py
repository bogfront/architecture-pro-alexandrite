import os
import uuid
from flask import Flask, jsonify
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.sdk.resources import Resource

SERVICE_NAME = "service-b"
OTEL_ENDPOINT = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "http://simplest-query:4317")

resource = Resource.create({"service.name": SERVICE_NAME})
provider = TracerProvider(resource=resource)
exporter = OTLPSpanExporter(endpoint=OTEL_ENDPOINT, insecure=True)
provider.add_span_processor(BatchSpanProcessor(exporter))
trace.set_tracer_provider(provider)
tracer = trace.get_tracer(SERVICE_NAME)

app = Flask(__name__)
FlaskInstrumentor().instrument_app(app)


@app.get("/")
def handle():
    with tracer.start_as_current_span("service-b.create-order") as span:
        order_id = str(uuid.uuid4())
        span.set_attribute("order.id", order_id)
        span.set_attribute("order.status", "INITIATED")
        result = {
            "service": SERVICE_NAME,
            "order_id": order_id,
            "status": "INITIATED",
            "items": [
                {"sku": "RING-GOLD-001", "quantity": 1}
            ],
        }
        return jsonify(result)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
