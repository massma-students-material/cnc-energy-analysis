"""Generate the PNG plots and CSV summary for the Group B milling cycle.

Run with `python analyze_cycle.py` from data_analysis. Phase times in
cycle_phases.csv are seconds from the first reading in the original current PNG.
Internal boundaries are digitized from the red lines in the annotated
spindle PNG. The original cycle start and end bound the integration.
"""

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from plot_rms_current import CHANNELS, DEFAULT_CSV, DEFAULT_PNG_START_S, PNG_GAP_S, load_csv


PHASE_CSV = Path(__file__).with_name("cycle_phases.csv")
LINE_VOLTAGE_V = 400
POWER_PER_AMP_KVA = np.sqrt(3) * LINE_VOLTAGE_V / 1000
TIME_LABEL = "Elapsed time (s)"


@dataclass(frozen=True)
class Phase:
    name: str
    start: float
    end: float


def read_phases(path):
    phases = []
    with path.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        if not {"phase", "start_s", "end_s"}.issubset(reader.fieldnames or []):
            raise ValueError("Phase CSV needs phase, start_s and end_s columns.")
        for row in reader:
            name = row["phase"].strip()
            start, end = float(row["start_s"]), float(row["end_s"])
            if not name or not (np.isfinite(start) and np.isfinite(end) and 0 <= start < end):
                raise ValueError(f"Invalid phase row: {row}.")
            if phases and start != phases[-1].end:
                raise ValueError(f"Phase {name} must start at the previous phase's end.")
            phases.append(Phase(name, start, end))
    if not phases:
        raise ValueError("Phase CSV has no phases.")
    return phases


def load_cycle_readings(path, start, end):
    elapsed, currents = load_csv(path)
    if not np.all(np.isfinite(elapsed)) or np.any(np.diff(elapsed) < 0):
        raise ValueError("Reading timestamps must be finite and in ascending order.")
    origin_index = np.searchsorted(elapsed, DEFAULT_PNG_START_S)
    if origin_index == len(elapsed):
        raise ValueError("The CSV has no readings at or after the original plot start.")
    seconds = elapsed[origin_index:] - elapsed[origin_index]
    if start < seconds[0] or end > seconds[-1]:
        raise ValueError("The cycle window extends beyond the recorded readings.")

    channels = [channel[origin_index:] for channel in currents]
    seconds, indices, counts = np.unique(seconds, return_index=True, return_counts=True)
    sampled = [channel[indices].copy() for channel in channels]
    for index in np.flatnonzero(counts > 1):
        for channel, values in zip(channels, sampled):
            readings = channel[indices[index]:indices[index] + counts[index]]
            # Equal timestamps represent one instant. Average the reported values.
            finite = readings[np.isfinite(readings)]
            if len(finite):
                values[index] = finite.mean()
    for channel in sampled:
        if np.any(channel < 0):
            raise ValueError("RMS current readings must be nonnegative.")
    cycle = (seconds >= start) & (seconds <= end)
    return seconds, sampled, int((counts[cycle] - 1).sum())


def clip_intervals(seconds, values, start, end, split_at=()):
    inside = (seconds > start) & (seconds < end)
    edges = np.unique(np.concatenate(([start, end], seconds[inside], split_at)))
    # Determine validity on the source interval before splitting it.
    source = np.searchsorted(seconds, edges[:-1], side="right") - 1
    step = seconds[source + 1] - seconds[source]
    valid = (
        (step <= PNG_GAP_S)
        & np.isfinite(values[source])
        & np.isfinite(values[source + 1])
    )
    interpolated = np.interp(edges, seconds, values)
    return edges, interpolated, valid


def interval_energy(edges, power, valid):
    mean_power = (power[:-1] + power[1:]) / 2
    return np.where(valid, mean_power * np.diff(edges) / 3600, 0.0)


def write_summary(path, phases, edges, energy, valid):
    total = float(energy.sum())
    steps = np.diff(edges)
    rows = []
    for phase in [*phases, Phase("Cycle total", phases[0].start, phases[-1].end)]:
        first, last = np.searchsorted(edges, [phase.start, phase.end])
        duration = phase.end - phase.start
        covered = float(steps[first:last][valid[first:last]].sum())
        amount = float(energy[first:last].sum())
        rows.append([
            phase.name, phase.start, phase.end, duration, round(covered, 6),
            round(100 * covered / duration, 6),
            round(amount * 3600 / covered, 9) if covered else "",
            round(amount, 9) if covered else "",
            round(100 * amount / total, 9) if covered and total > 0 else "",
        ])
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([
            "phase", "start_s_approx", "end_s_approx", "duration_s",
            "covered_s", "coverage_pct", "mean_apparent_power_kva",
            "apparent_energy_kvah", "share_of_cycle_pct",
        ])
        writer.writerows(rows)


def plot_segments(axis, edges, values, valid, color):
    # A NaN separator breaks the line at each unobserved time interval.
    x = np.where(valid, edges[:-1], np.nan)
    right = np.where(valid, edges[1:], np.nan)
    separators = np.full(len(valid), np.nan)
    axis.plot(
        np.column_stack((x, right, separators)).ravel(),
        np.column_stack((values[:-1], values[1:], separators)).ravel(),
        color=color, linewidth=0.8, alpha=0.85,
    )


def plot_interval_trace(axis, timestamps, energy, valid, color):
    """Draw the measured-interval energy and its display-only moving average."""
    split = np.flatnonzero(np.diff(valid)) + 1
    labeled = False
    for indices in np.split(np.arange(len(valid)), split):
        if len(indices) < 2 or not valid[indices[0]]:
            continue
        time = timestamps[indices]
        samples = energy[indices] * 1e6
        axis.plot(
            time, samples, color="#60737e", linewidth=0.5, alpha=0.38,
            label="Original interval energy" if not labeled else None,
        )

        # A centered 10-second window uses actual times and stops at recording gaps.
        left = np.searchsorted(time, time - 5)
        right = np.searchsorted(time, time + 5, side="right")
        sums = np.concatenate(([0.0], np.cumsum(samples)))
        moving_average = (sums[right] - sums[left]) / (right - left)
        axis.plot(
            time, moving_average, color=color, linewidth=1.65,
            label="10 s moving average" if not labeled else None,
        )
        labeled = True
    if labeled:
        axis.legend(loc="lower left", fontsize=8)


def draw_phases(axis, phases, label_phases=True):
    axis.set_axisbelow(True)
    axis.grid(axis="y", alpha=0.24)
    axis.spines[["right", "top"]].set_visible(False)
    tool_events = {"Tool engagement", "Tool disengagement", "Tool change"}
    for phase in phases:
        is_tool_event = phase.name in tool_events
        color = "#c89137" if is_tool_event else "#5497a4"
        axis.axvspan(phase.start, phase.end, color=color, alpha=0.14, linewidth=0)
        axis.axvline(phase.start, color="#b53128", alpha=0.65, linewidth=0.8)
        if label_phases:
            axis.text(
                (phase.start + phase.end) / 2, 1.07 if is_tool_event else 1.02, phase.name,
                transform=axis.get_xaxis_transform(),
                ha="center", va="bottom", fontsize=9, color="#18364b",
            )
    axis.axvline(phases[-1].end, color="#b53128", alpha=0.65, linewidth=0.8)


def make_energy_figure(title, phases, units):
    figure = Figure(figsize=(13, 7), dpi=165, layout="constrained")
    figure.suptitle(title, fontsize=15, color="#18364b")
    axes = figure.subplots(2, 1, sharex=True)
    for index, (axis, (label, _)) in enumerate(zip(axes, CHANNELS)):
        draw_phases(axis, phases, label_phases=index == 0)
        axis.set_ylabel(f"{label}\n{units}")
    axes[-1].set_xlim(phases[0].start - 55, phases[-1].end + 55)
    axes[-1].set_xlabel(TIME_LABEL)
    figure.supxlabel(
        "400 V phase-to-phase for both channels · Spindle voltage assumed",
        fontsize=9, color="#465b67",
    )
    return figure, axes


def write_current_plot(directory, phases, seconds, currents):
    figure = Figure(figsize=(13, 7), dpi=165, layout="constrained")
    figure.suptitle("RMS current during the CNC recording", fontsize=15, color="#18364b")
    machine_axis, spindle_axis = figure.subplots(2, 1, sharex=True)
    for axis, (label, color), current in zip((machine_axis, spindle_axis), CHANNELS, currents):
        draw_phases(axis, phases, label_phases=axis is machine_axis)
        valid = (
            (np.diff(seconds) <= PNG_GAP_S)
            & np.isfinite(current[:-1])
            & np.isfinite(current[1:])
        )
        plot_segments(axis, seconds, current, valid, color)
        axis.set_ylabel(f"{label}\nRMS current (A)")
    spindle_axis.set_xlim(seconds[0], seconds[-1])
    spindle_axis.set_xlabel(TIME_LABEL)
    FigureCanvasAgg(figure).print_png(directory / "rms_current_phases.png")


def write_energy_plots(directory, phases, seconds, currents):
    start, end = phases[0].start, phases[-1].end
    boundaries = [phase.end for phase in phases[:-1]]
    power_figure, power_axes = make_energy_figure(
        "Apparent power during the CNC cycle", phases, "Apparent power (kVA)"
    )
    interval_figure, interval_axes = make_energy_figure(
        "Apparent energy per reading interval", phases, "Interval energy ($10^{-6}$ kVAh)"
    )
    cumulative_figure, cumulative_axes = make_energy_figure(
        "Cumulative apparent energy", phases, "Cumulative energy (kVAh)"
    )
    cumulative_axes[-1].set_xlim(start - 55, end + 140)

    totals = []
    for index, (current, (_, color)) in enumerate(zip(currents, CHANNELS)):
        power = POWER_PER_AMP_KVA * current
        edges, values, valid = clip_intervals(seconds, power, start, end)
        per_sample = interval_energy(edges, values, valid)
        plot_segments(power_axes[index], edges, values, valid, color)
        plot_interval_trace(interval_axes[index], edges[1:], per_sample, valid, color)

        edges, values, valid = clip_intervals(seconds, power, start, end, boundaries)
        energy = interval_energy(edges, values, valid)
        cumulative = np.concatenate(([0.0], np.cumsum(energy)))
        covered = float(np.diff(edges)[valid].sum())
        axis = cumulative_axes[index]
        plot_segments(axis, edges, cumulative, valid, color)
        axis.margins(y=0.12)
        if covered:
            axis.scatter([start, end], [0.0, cumulative[-1]], color=color, s=18, zorder=5)
            axis.annotate(
                f"{cumulative[-1]:.3f} kVAh", (end, cumulative[-1]), xytext=(9, 0),
                textcoords="offset points", ha="left", va="center", fontsize=11, color=color,
            )

        if not np.isclose(per_sample.sum(), cumulative[-1], rtol=1e-10, atol=1e-12):
            raise ValueError(f"Splitting by phase changed the total for {CHANNELS[index][0]}.")
        if index == 0:
            write_summary(directory / "cycle_energy_summary.csv", phases, edges, energy, valid)
        totals.append((float(cumulative[-1]), covered))

    for figure, name in [
        (power_figure, "apparent_power"),
        (interval_figure, "apparent_energy_interval"),
        (cumulative_figure, "apparent_energy_cumulative"),
    ]:
        FigureCanvasAgg(figure).print_png(directory / f"{name}.png")
    return totals, end - start


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--phases", type=Path, default=PHASE_CSV)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_CSV.parent)
    args = parser.parse_args()
    try:
        phases = read_phases(args.phases)
        seconds, currents, duplicates = load_cycle_readings(
            args.input, phases[0].start, phases[-1].end
        )
        args.output_dir.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=args.output_dir) as temporary:
            directory = Path(temporary)
            write_current_plot(directory, phases, seconds, currents)
            totals, duration = write_energy_plots(directory, phases, seconds, currents)
            for output in directory.iterdir():
                output.replace(args.output_dir / output.name)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")
    for ((label, _), (energy, covered)) in zip(CHANNELS, totals):
        print(f"{label}: {energy:.6f} kVAh with {covered:.3f}/{duration:.3f} s coverage.")
    print(f"Duplicate readings averaged: {duplicates}.")
    print(f"Wrote plots and summary to {args.output_dir}")


if __name__ == "__main__":
    main()
