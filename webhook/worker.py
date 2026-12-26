"""Fetch the status history of every waiting order.

python -m webhook.worker                 one pass
python -m webhook.worker --every 20      one pass every 20 minutes
"""

import argparse
import time

import psycopg

from extract.alert import send_alert
from extract.run import DATABASE_URL, create_tables
from extract.shipping import HISTORY_SIZE, pull_histories

LOCK = 8001  # any fixed number; it stops two workers from running together

SAVE_EVENT = """
INSERT INTO raw_shipping.status_events (order_id, shipment_id, status, status_at)
VALUES (%s, %s, %s, %s)
ON CONFLICT DO NOTHING
"""
# A new event may arrive while the history is being fetched. Then received_at has changed,
# nothing is updated here, and the order stays in the queue for the next pass.
MARK_DONE = """
UPDATE raw_shipping.history_pending SET processed_at = now(), last_error = NULL
WHERE order_id = %s AND received_at = %s
"""
MARK_FAILED = """
UPDATE raw_shipping.history_pending SET attempt_count = attempt_count + 1, last_error = %s
WHERE order_id = ANY(%s)
"""


def process_pending(connection):
    """Return True if every waiting order was processed."""
    create_tables(connection)
    if not connection.execute("SELECT pg_try_advisory_lock(%s)", (LOCK,)).fetchone()[0]:
        print("Another worker is running")
        return True
    try:
        waiting = connection.execute(
            "SELECT order_id, received_at FROM raw_shipping.history_pending WHERE processed_at IS NULL ORDER BY received_at, order_id"
        ).fetchall()
        done = 0
        for start in range(0, len(waiting), HISTORY_SIZE):
            batch = dict(waiting[start:start + HISTORY_SIZE])
            try:
                histories = pull_histories(list(batch))
            except RuntimeError as error:
                connection.execute(MARK_FAILED, (str(error), list(batch)))
                send_alert(f"Status worker stopped, {len(waiting) - done} orders are waiting: {error}")
                return False

            found = [history["orderId"] for history in histories]
            missing = [order_id for order_id in batch if order_id not in found]
            with connection.transaction(), connection.cursor() as cursor:
                cursor.executemany(SAVE_EVENT, [
                    (order["orderId"], order["shipmentId"], event["status"], event["date"])
                    for order in histories for event in order["history"]
                ])
                cursor.executemany(MARK_DONE, [(order_id, batch[order_id]) for order_id in found])
                cursor.execute(MARK_FAILED, ("the shipping system does not know this order", missing))
            done += len(found)
        print(f"Done: {done} of {len(waiting)} waiting orders processed")
        return done == len(waiting)
    finally:
        connection.execute("SELECT pg_advisory_unlock(%s)", (LOCK,))


def one_pass():
    with psycopg.connect(DATABASE_URL, autocommit=True) as connection:
        return process_pending(connection)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fetch the history of waiting orders")
    parser.add_argument("--every", type=int, metavar="MINUTES", help="keep running, one pass every MINUTES")
    options = parser.parse_args()
    if options.every is None:
        raise SystemExit(0 if one_pass() else 1)
    while True:
        try:
            one_pass()
        except psycopg.Error as error:
            send_alert(f"Status worker could not use the database: {type(error).__name__}")
        time.sleep(options.every * 60)
