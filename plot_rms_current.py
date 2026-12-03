"""Plot the extracted RMS current readings as a PNG."""

import argparse
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.ticker import AutoMinorLocator

from extract_rms_current import CSV_COLUMNS, DEFAULT_CSV


TITLE = "RMS current over time"
CURRENT_AXIS = "RMS current (A)"
CHANNELS = (("Ch 1 · Whole machine", "#145c95"), ("Ch 2 · Spindle motor", "#be5a15"))
# 12:02 Toulouse local time in the Group B recording.
DEFAULT_PNG_START_S = 11610.757
# Even the slower sections of this recording normally sample every 0.5 s.
PNG_GAP_S = 1.0


def load_csv(source):
    with source.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if not set(CSV_COLUMNS).issubset(reader.fieldnames or []):
            raise ValueError(f"Expected CSV columns: {', '.join(CSV_COLUMNS)}.")
        rows = [
            (
                float(row["elapsed_s"]),
                float(row["whole_machine_rms_a"] or "nan"),
                float(row["spindle_motor_rms_a"] or "nan"),
            )
            for row in reader
        ]
    if not rows:
        raise ValueError("The CSV contains no current readings.")
    elapsed, whole_machine, spindle_motor = np.array(rows, dtype=np.float64).T
    return elapsed, (whole_machine, spindle_motor)


def write_png(destination, elapsed, currents, start_s):
    selected = elapsed >= start_s
    if not selected.any():
        raise ValueError(f"No readings at or after {start_s:g} elapsed seconds.")
    seconds = elapsed[selected]
    gaps = np.flatnonzero(np.diff(seconds) > PNG_GAP_S) + 1
    seconds -= seconds.min()
    line_seconds = np.insert(seconds, gaps, np.nan)
    figure = Figure(figsize=(13, 6), dpi=180, layout="constrained")
    canvas = FigureCanvasAgg(figure)
    axes = figure.subplots(2, 1, sharex=True, height_ratios=(1, 2))
    figure.suptitle(TITLE)
    for axis, (name, color), current in zip(axes, CHANNELS, currents):
        line_current = np.insert(current[selected], gaps, np.nan)
        axis.plot(line_seconds, line_current, "-", color=color, linewidth=0.65,
                  marker="None", alpha=0.72)
        axis.set_title(name, loc="left", color=color)
        axis.set_ylabel(CURRENT_AXIS)
        axis.spines[["right", "top"]].set_visible(False)
        axis.grid(alpha=0.25)
        axis.grid(axis="x", which="minor", alpha=0.11)
        axis.set_axisbelow(True)

    time_axis = axes[-1]
    time_axis.xaxis.set_minor_locator(AutoMinorLocator(5))
    time_axis.ticklabel_format(axis="x", style="plain", useOffset=False)
    last_second = seconds.max()
    if last_second > 0:
        time_axis.set_xlim(0, last_second)
    time_axis.set_xlabel("Time from first plotted reading (s)")
    canvas.print_png(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_CSV, help="Extracted RMS current CSV")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_CSV.parent, help="Plot folder")
    parser.add_argument(
        "--png-start-s", type=float, default=DEFAULT_PNG_START_S,
        help="First elapsed second to include in the PNG (default: %(default)s)",
    )
    args = parser.parse_args()
    try:
        elapsed, currents = load_csv(args.input)
        args.output_dir.mkdir(parents=True, exist_ok=True)
        png = args.output_dir / f"{args.input.stem}.png"
        with TemporaryDirectory(dir=args.output_dir) as temp_directory:
            temp_png = Path(temp_directory) / png.name
            write_png(temp_png, elapsed, currents, args.png_start_s)
            temp_png.replace(png)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")
    print(f"Wrote {png}")


if __name__ == "__main__":
    main()
