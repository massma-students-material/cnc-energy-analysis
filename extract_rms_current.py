"""Convert the MongoDB sensor export into a CSV of RMS current readings."""

import argparse
import csv
import json
from datetime import datetime, timezone
from math import isfinite
from pathlib import Path
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
DEFAULT_SOURCE = ROOT / "data" / "groupb_2026.arduino_sensor.json"
DEFAULT_CSV = ROOT / "output" / "rms_current.csv"
CSV_COLUMNS = ("timestamp_utc", "elapsed_s", "whole_machine_rms_a", "spindle_motor_rms_a")


def load_readings(source):
    with source.open(encoding="utf-8-sig") as file:
        records = json.load(file)
    if not isinstance(records, list) or not records:
        raise ValueError("Expected a nonempty JSON array of sensor readings.")

    readings = []
    for row_number, record in enumerate(records, start=1):
        try:
            message = record["message"]
            timestamp = datetime.fromisoformat(message["timestamp"]["$date"])
            if timestamp.utcoffset() is None:
                raise ValueError("The Raspberry Pi timestamp needs a UTC offset.")
            whole_machine = message.get("rms_current")
            spindle_motor = message.get("rms_current_2")
            if spindle_motor is None:
                spindle_motor = message.get("rms_current 2")
            for value in (whole_machine, spindle_motor):
                if value is not None and (type(value) not in (int, float) or not isfinite(value)):
                    raise ValueError(f"Expected a numeric RMS current, got {value!r}.")
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"Invalid sensor reading at record {row_number}: {error}") from error
        readings.append((timestamp, whole_machine, spindle_motor))

    # Python's stable sort preserves the source order for simultaneous readings.
    readings.sort(key=lambda reading: reading[0])
    return readings


def write_csv(readings, destination):
    first_timestamp = readings[0][0]
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temp_directory:
        temporary_csv = Path(temp_directory) / destination.name
        with temporary_csv.open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(CSV_COLUMNS)
            for timestamp, whole_machine, spindle_motor in readings:
                elapsed_seconds = (timestamp - first_timestamp).total_seconds()
                utc = timestamp.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
                writer.writerow((utc, elapsed_seconds, whole_machine, spindle_motor))
        temporary_csv.replace(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_SOURCE, help="MongoDB JSON export")
    parser.add_argument("--output", type=Path, default=DEFAULT_CSV, help="Destination CSV file")
    args = parser.parse_args()
    try:
        if args.input.resolve() == args.output.resolve():
            raise ValueError("The output must be a different file from the JSON export.")
        readings = load_readings(args.input)
        write_csv(readings, args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")
    print(f"Wrote {len(readings):,} readings to {args.output}")


if __name__ == "__main__":
    main()
