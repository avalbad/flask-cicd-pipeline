"""Small Flask items API used to demonstrate a CI/CD pipeline."""
import os
import time

import redis
from flask import Flask, Response, g, jsonify, request
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Histogram,
    generate_latest,
)


class MemoryStore:
    """Fallback store used in tests / when REDIS_URL is not set."""

    def __init__(self):
        self._items = []

    def add(self, name):
        self._items.append(name)

    def all(self):
        return list(self._items)

    def ping(self):
        return True


class RedisStore:
    KEY = "items"

    def __init__(self, client):
        self.client = client

    def add(self, name):
        self.client.rpush(self.KEY, name)

    def all(self):
        return self.client.lrange(self.KEY, 0, -1)

    def ping(self):
        try:
            return bool(self.client.ping())
        except redis.RedisError:
            return False


def create_app(store=None):
    app = Flask(__name__)

    if store is None:
        url = os.getenv("REDIS_URL")
        if url:
            store = RedisStore(redis.Redis.from_url(url, decode_responses=True))
        else:
            store = MemoryStore()
    app.config["STORE"] = store

    registry = CollectorRegistry()
    requests_total = Counter(
        "http_requests_total",
        "Total HTTP requests",
        ["method", "endpoint", "status"],
        registry=registry,
    )
    latency = Histogram(
        "http_request_duration_seconds",
        "Request latency in seconds",
        ["endpoint"],
        registry=registry,
    )

    @app.before_request
    def _start_timer():
        g.start = time.perf_counter()

    @app.after_request
    def _record(response):
        endpoint = request.endpoint or "unknown"
        requests_total.labels(request.method, endpoint, response.status_code).inc()
        latency.labels(endpoint).observe(time.perf_counter() - g.start)
        return response

    @app.get("/")
    def index():
        return jsonify(service="flask-cicd-pipeline", version=os.getenv("APP_VERSION", "dev"))

    @app.get("/health")
    def health():
        ok = app.config["STORE"].ping()
        return jsonify(status="ok" if ok else "degraded"), (200 if ok else 503)

    @app.get("/items")
    def list_items():
        return jsonify(items=app.config["STORE"].all())

    @app.post("/items")
    def add_item():
        data = request.get_json(silent=True) or {}
        name = str(data.get("name", "")).strip()
        if not name or len(name) > 100:
            return jsonify(error="'name' is required (max 100 chars)"), 400
        app.config["STORE"].add(name)
        return jsonify(name=name), 201

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(registry), mimetype=CONTENT_TYPE_LATEST)

    return app
