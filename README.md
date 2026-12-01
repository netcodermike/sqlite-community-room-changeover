# SQLite Community Room Changeover

Flag overlapping or too-close room bookings using a SQLite window query and synthetic reservations.

![Output from the bundled sample run](docs/demo.webp)

## Run

Use Python 3.11 or newer with its bundled SQLite.

```sh
python app.py sample.json
```

List the rooms, each with its minimum changeover minutes, and the bookings with explicit UTC offsets. The SQL query orders reservations per room and compares each new arrival with the latest ending among all earlier bookings. A nested reservation cannot hide a conflict with a longer one. Negative free minutes mean overlap. The report uses UTC.

Run `python check.py` with Python 3.11 or newer to verify the sample and validation behavior.
