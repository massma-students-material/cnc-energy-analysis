# CNC milling energy analysis

This Python project estimates apparent power and energy from two synchronized RMS current channels recorded during CNC milling. The first channel covers the whole machine and the second covers the spindle. The analysis produces phase-annotated plots and a whole-machine energy summary.

## Run locally

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python analyze_cycle.py --input PATH_TO_CURRENT_CSV --phases PATH_TO_PHASE_CSV
```

The current CSV requires `timestamp_utc`, `elapsed_s`, `whole_machine_rms_a`, and `spindle_motor_rms_a` columns. If you have the original MongoDB export, prepare the CSV with `python extract_rms_current.py --input PATH_TO_EXPORT`. The extractor uses the Raspberry Pi message timestamps.

The phase CSV requires `phase`, `start_s`, and `end_s` columns. Use seconds relative to the first reading of the analysis window, as selected by `DEFAULT_PNG_START_S` in [plot_rms_current.py](plot_rms_current.py). Each phase must start at the previous phase’s end. The first and last boundaries set the integration window.

## Calculation

The model uses a balanced three-phase supply and a fixed 400 V line-to-line voltage to estimate apparent power from RMS current. The spindle voltage is a modeling assumption because the clamp location relative to its drive was unverified.

The analysis integrates the original apparent-power estimates using the trapezoidal rule and the recorded time intervals. It averages duplicate readings at the same timestamp and splits valid intervals at phase boundaries. It excludes intervals longer than 1 s or with missing endpoint readings. The 10-second moving average appears only in the interval-energy plot.

Results are expressed in kVA and kVAh. Active energy in kWh requires active-power measurements or a suitable power-factor measurement.

## Generated files

| Output | Contents |
|---|---|
| `rms_current_phases.png` | Whole-machine and spindle current with phase markers |
| `apparent_power.png` | Estimated apparent power for both channels |
| `apparent_energy_interval.png` | Apparent energy added between adjacent readings, with a moving average |
| `apparent_energy_cumulative.png` | Cumulative apparent energy for both channels |
| `cycle_energy_summary.csv` | Whole-machine duration, data coverage, mean kVA, kVAh, and percentage of cycle energy per phase |

Use `--output-dir PATH` to change the destination from `output/`.
