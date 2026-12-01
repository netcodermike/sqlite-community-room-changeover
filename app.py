"""Audit room calendars with a SQLite window query."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import sqlite3
import sys

EPOCH = datetime(2000, 1, 1, tzinfo=timezone.utc)
QUERY = Path(__file__).with_name("changeover.sql")


def minute(iso):
    if not isinstance(iso, str) or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d(?:Z|[+-]\d\d:\d\d)", iso):
        raise ValueError("Use a date and minute with an explicit UTC offset, such as 2026-12-03T09:30-05:00.")
    return (datetime.fromisoformat(iso) - EPOCH) // timedelta(minutes=1)


def utc(value):
    return (EPOCH + timedelta(minutes=value)).isoformat(timespec="minutes")


def key(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Room and booking IDs must be nonempty strings.")
    return text


def audit(spec):
    if not isinstance(spec["rooms"], list) or not isinstance(spec["bookings"], list):
        raise ValueError("rooms and bookings must be lists.")
    rooms = []
    for room in spec["rooms"]:
        duration = room["changeoverMinutes"]
        if type(duration) is not int or not 0 <= duration <= 1440:
            raise ValueError("changeoverMinutes must be a whole number from 0 to 1440.")
        rooms.append((key(room["room"]), duration))
    bookings = []
    for record in spec["bookings"]:
        start, end = minute(record["begins"]), minute(record["ends"])
        if end <= start:
            raise ValueError("Each booking must end after it begins.")
        bookings.append((key(record["room"]), key(record["id"]), start, end))

    with sqlite3.connect(":memory:") as database:
        database.executescript("""
            PRAGMA foreign_keys = ON;
            CREATE TABLE rooms (room TEXT PRIMARY KEY, changeover_minutes INTEGER NOT NULL);
            CREATE TABLE bookings (
                room TEXT NOT NULL REFERENCES rooms(room),
                booking_id TEXT PRIMARY KEY,
                begins INTEGER NOT NULL,
                ends INTEGER NOT NULL
            );
        """)
        database.executemany("INSERT INTO rooms VALUES (?, ?)", rooms)
        database.executemany("INSERT INTO bookings VALUES (?, ?, ?, ?)", bookings)
        rows = database.execute(QUERY.read_text(encoding="utf-8"))
        results = [dict(room=room, id=booking_id, beginsUtc=utc(start), endsUtc=utc(end),
                        freeMinutes=free_minutes, changeoverMinutes=needed, status=status)
                   for room, booking_id, start, end, free_minutes, needed, status in rows]
    return {"bookingCount": len(results), "issueCount": sum(
        item["status"] in {"overlap", "short_changeover"} for item in results), "bookings": results}


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("Usage: python app.py input.json")
        payload = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
        print(json.dumps(audit(payload), allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError, OverflowError, sqlite3.Error) as error:
        print(error, file=sys.stderr)
        sys.exit(2)
