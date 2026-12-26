"""Receive status changes from the shipping system.

The webhook only writes down which order changed and answers at once.
The worker fetches the details later, so a slow API never blocks the sender.
"""

import hashlib
import hmac
import os

import psycopg
from flask import Flask, jsonify, request

from extract.run import DATABASE_URL, create_tables

SECRET = os.getenv("WEBHOOK_SECRET", "demo-webhook-secret")

QUEUE = """
INSERT INTO raw_shipping.history_pending (order_id) VALUES (%s)
ON CONFLICT (order_id) DO UPDATE SET
    received_at = clock_timestamp(), attempt_count = 0, last_error = NULL, processed_at = NULL
"""


def sign(body, secret=SECRET):
    return hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def create_app(database_url=DATABASE_URL):
    app = Flask(__name__)
    with psycopg.connect(database_url, autocommit=True) as connection:
        create_tables(connection)

    @app.post("/webhook/shipping")
    def shipping_event():
        # Only the shipping system knows the secret, so nobody else can send a valid signature.
        if not hmac.compare_digest(sign(request.get_data()), request.headers.get("X-Signature", "")):
            return jsonify(error="wrong signature"), 401
        body = request.get_json(silent=True)
        order_id = body.get("orderId") if isinstance(body, dict) else None
        if not isinstance(order_id, str) or not order_id:
            return jsonify(error="orderId is missing"), 400
        try:
            with psycopg.connect(database_url, connect_timeout=5) as connection:
                connection.execute(QUEUE, (order_id,))
        except psycopg.Error:
            return jsonify(error="not saved, send it again"), 503
        return jsonify(saved=order_id)

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=int(os.getenv("WEBHOOK_PORT", "8001")))
