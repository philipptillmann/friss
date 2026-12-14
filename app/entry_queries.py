"""Indexed diary reads; decode only relevant entries, keep exact Python times."""
import json
from datetime import datetime

DIARY = "coalesce(json_extract(payload,'$.recipe_id'),'')=''"
TIME = "julianday(json_extract(payload,'$.timestamp'))"
ALCOHOL = "(json_extract(payload,'$.drink')='alcohol' OR coalesce(json_extract(payload,'$.ethanol_g'),0)>0)"


def diary(connection, start=None, end=None, descending=False):
    bounds = []
    parameters = []
    # SQLite's date functions have millisecond precision. Use a generous coarse
    # range, then preserve Python's exact microseconds and UTC-offset semantics.
    if start is not None:
        bounds.append(TIME + ' >= julianday(?) - 0.00000002')
        parameters.append(start.isoformat())
    if end is not None:
        bounds.append(TIME + ' <= julianday(?) + 0.00000002')
        parameters.append(end.isoformat())
    where = DIARY
    if bounds:
        # Unusual legacy timezone offsets unsupported by SQLite still receive
        # Python's original date comparison rather than silently disappearing.
        where += ' AND (' + TIME + ' IS NULL OR (' + ' AND '.join(bounds) + '))'
    for row in connection.execute('SELECT payload FROM entries WHERE ' + where +
                                  ' ORDER BY rowid ' + ('DESC' if descending else 'ASC'), parameters):
        entry = json.loads(row['payload'])
        if start is not None or end is not None:
            timestamp = datetime.fromisoformat(entry['timestamp'])
            if start is not None and timestamp < start or end is not None and timestamp >= end:
                continue
        yield entry


def alcohol(connection, full=False):
    projection = 'payload' if full else ','.join("json_extract(payload,'$."+key+"') AS "+key for key in ('id','timestamp','finished_at','drink','status'))+",coalesce(json_extract(payload,'$.ethanol_g'),0) AS ethanol_g"
    rows = connection.execute('SELECT ' + projection + ' FROM entries WHERE ' + DIARY + ' AND ' + ALCOHOL)
    return [json.loads(row['payload']) if full else dict(row) for row in rows]
