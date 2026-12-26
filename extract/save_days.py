"""Save a daily report. The source corrects recent days, so a day that is pulled again replaces what was saved."""


def replace_days(connection, table, insert, rows):
    with connection.transaction(), connection.cursor() as cursor:
        cursor.execute(f"DELETE FROM {table} WHERE date = ANY(%s::date[])", (list({row["date"] for row in rows}),))
        cursor.executemany(insert, rows)
