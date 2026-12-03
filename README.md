# CNC milling energy analysis

Offline analysis of one five-axis CNC milling cycle recorded by Group B at the ECIU Smart Machining Challenge in Toulouse on 2 December 2026. Channel 1 measures whole-machine RMS current. Channel 2 measures spindle RMS current.

The annotated cycle runs from **55 s to 1038 s** on the analysis time axis and produced one part. The estimated apparent energy is **3.281 kVAh** for the whole machine and **0.303 kVAh** for the spindle under the voltage assumption below. Both channels cover the full **983 s** cycle. Contouring accounts for **41.4%** of the whole-machine total and lasts **408.7 s**, the longest phase.

![Whole-machine apparent energy by phase, with duration and mean apparent power](output/cycle_energy_by_phase.png)

## Run the analysis

From the `data_analysis` directory, set up Python and run the analysis.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python analyze_cycle.py
```

The script uses the existing [RMS current CSV](output/rms_current.csv). To rebuild it from the MongoDB export, run `python extract_rms_current.py` before the analysis. The extractor uses the Raspberry Pi message timestamps and preserves both current channels. See the [data notes](data/README.md) for recording details.

The [phase CSV](cycle_phases.csv) stores the approximate boundaries read from the annotated current plot. Times are relative to the first reading in the original current plot, around 12:02 local time. Each phase must start at the previous phase’s end. The first and last boundaries set the integration window. To run with a different phase table or output directory, use `python analyze_cycle.py --phases PATH --output-dir PATH`.

## Calculation

- **Apparent power.** For each channel, estimate $S = \sqrt{3}\,V_{LL}\,I_{\mathrm{RMS}}$ in VA using a balanced three-phase model and a fixed line-to-line voltage of **400 V**. The spindle clamp position relative to the drive is unverified, so 400 V is a modeling assumption for that channel. The whole-machine measurement already includes the spindle load.
- **Apparent energy.** Integrate the original apparent-power estimates with the trapezoidal rule and the recorded time intervals. With power in kVA and time in seconds, each interval contributes $(S_i + S_{i+1})\,\Delta t / (2 \times 3600)$ kVAh. The analysis averages duplicate readings at the same timestamp and splits valid intervals at phase boundaries.
- **Coverage and smoothing.** Intervals longer than 1 s or with missing endpoint readings are excluded. Mean apparent power uses the covered duration. The centered 10-second moving average in the interval-energy plot is for display, while the calculations use the unsmoothed estimates.

Report the results in **kVAh**. Estimating active energy in kWh requires active-power readings or a suitable power-factor measurement.

## Outputs

The analysis generates the first five files below in `output/`. The phase bar chart is a saved visualization of the current summary CSV.

| File | Contents |
|---|---|
| [RMS current](output/rms_current_phases.png) | Synchronized current traces with phase markers, whole machine above spindle |
| [Apparent power](output/apparent_power.png) | Estimated power in kVA for both channels |
| [Interval energy](output/apparent_energy_interval.png) | Apparent energy added between adjacent readings, with the moving average overlaid |
| [Cumulative energy](output/apparent_energy_cumulative.png) | Running apparent energy in kVAh for both channels |
| [Cycle summary](output/cycle_energy_summary.csv) | Whole-machine duration, data coverage, mean kVA, kVAh, and percentage of cycle energy by phase and for the full cycle |
| [Energy by phase](output/cycle_energy_by_phase.png) | Whole-machine phase energies in process order, with duration and mean power alongside |
