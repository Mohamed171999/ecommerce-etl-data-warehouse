"""Shared fixtures. Tests that need the database are skipped when it is not running."""

import os
import threading
from datetime import date

import psycopg
import pytest
from werkzeug.serving import make_server

from extract import ads, calls, one_day, run, shipping, web_analytics
from store.api import create_app

SERVER = os.getenv("TEST_SERVER_URL", "postgresql://store:store@127.0.0.1:5440")
TODAY = date(2026, 9, 8)


@pytest.fixture(scope="session")
def test_database():
    """An empty database of its own, removed at the end. The project's data is never touched."""
    name = f"store_test_{os.getpid()}"
    try:
        admin = psycopg.connect(f"{SERVER}/postgres", autocommit=True, connect_timeout=3)
    except psycopg.OperationalError:
        pytest.skip("the database is not running")
    with admin:
        admin.execute(f"CREATE DATABASE {name}")
        yield f"{SERVER}/{name}"
        admin.execute(f"DROP DATABASE {name} WITH (FORCE)")


@pytest.fixture
def database(test_database):
    with psycopg.connect(test_database, autocommit=True) as connection:
        connection.execute(
            "DROP SCHEMA IF EXISTS dwh, staging, raw_shop, raw_shipping, raw_web, raw_ads, raw_erp, monitoring CASCADE")
        yield connection


@pytest.fixture
def serve():
    """Start apps on free ports, and stop them after the test."""
    servers = []

    def start(app):
        server = make_server("127.0.0.1", 0, app, threaded=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
        return f"http://127.0.0.1:{server.server_port}"

    yield start
    for server in servers:
        server.shutdown()


@pytest.fixture
def connect_store(serve, monkeypatch):
    """Start a store that the jobs will call. Returns a client that controls it."""
    def start(**settings):
        app = create_app(**settings)
        url = serve(app)
        monkeypatch.setattr(one_day, "URL", f"{url}/shop/orders")
        monkeypatch.setattr(shipping, "URL", f"{url}/shipping")
        monkeypatch.setattr(shipping, "_token", None)
        monkeypatch.setattr(web_analytics, "STORE", url)
        monkeypatch.setattr(ads, "STORE", url)
        monkeypatch.setattr(calls.time, "sleep", lambda seconds: None)
        monkeypatch.setattr(run, "TODAY", TODAY)
        monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
        return app.test_client()
    return start


@pytest.fixture
def shop(connect_store):
    return connect_store()
