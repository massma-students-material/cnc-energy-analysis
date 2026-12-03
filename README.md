# CNC milling energy analysis

Offline analysis of one five-axis CNC milling cycle recorded by Group B at the ECIU Smart Machining Challenge in Toulouse on 2 December 2026. Channel 1 measures whole-machine RMS current. Channel 2 measures spindle RMS current.

The annotated cycle runs from **55 s to 1038 s** on the analysis time axis and produced one part. The estimated apparent energy is **3.281 kVAh** for the whole machine and **0.303 kVAh** for the spindle under the voltage assumption below. Both channels cover the full **983 s** cycle. D20 roughing lasts **615 s** and accounts for **62.6%** of the whole-machine total.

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

The [phase CSV](cycle_phases.csv) stores the estimated phase boundaries. Each phase must start at the previous phase’s end. The first and last boundaries set the integration window. To run with a different phase table or output directory, use `python analyze_cycle.py --phases PATH --output-dir PATH`.

## Phase identification

[Mac_T.MPF](assets/Mac_T.MPF) gives the toolpath order. It is dated 21 January 2026 and the [run sheet](data/run_sheet.csv) associates it with the January reference run. Its sequence fits the main features of the December spindle-current trace. The estimated times below use the December measurements and the annotated plot. Confirming the exact blocks and times would require a controller trace from the December run. All times are relative to the first reading in the original current plot, around 12:02 local time.

| Phase | Time window (s) | Evidence for the assignment |
|---|---:|---|
| Tool engagement | 55–77 | Initial cycle marker and spindle-current peak around 61 s before sustained loading |
| Roughing (D20) | 77–692 | `EBAUCHE_3D`, blocks N22–N1748. This tool runs through several passes, including the current change near 299 s |
| Tool change | 692–743 | D20 shutdown, D12 selection at N1752–N1754, and restart at N1758. The trace has a zero-current pause followed by a peak around 721 s |
| Hole 1 milling (D12) | 743–828 | Helical entry at N1768 on the positive-Y side. Spindle load rises around 743 s and drops before the next phase |
| Contour finishing (D12) | 828–961 | The two exterior passes begin at N1854 and N1886. They align with a stretch of lower spindle current between the hole-milling portions |
| Hole 2 milling (D12) | 961–1029.5 | Helical entry at N1930 on the negative-Y side. The spindle load rises again around 961 s |
| Tool disengagement | 1029.5–1038 | Retraction, spindle stop at N2008, and program end at N2014. The window contains the final spindle-current peak and return to 0 A |

## Calculation

- **Apparent power.** For each channel, estimate $S = \sqrt{3}\,V_{LL}\,I_{\mathrm{RMS}}$ in VA using a balanced three-phase model and a fixed line-to-line voltage of **400 V**. The spindle clamp position relative to the drive is unverified, so 400 V is a modeling assumption for that channel. The whole-machine measurement already includes the spindle load.
- **Apparent energy.** Integrate the original apparent-power estimates with the trapezoidal rule and the recorded time intervals. With power in kVA and time in seconds, each interval contributes $(S_i + S_{i+1})\,\Delta t / (2 \times 3600)$ kVAh. The analysis averages duplicate readings at the same timestamp and splits valid intervals at phase boundaries.
- **Coverage and smoothing.** Intervals longer than 1 s or with missing endpoint readings are excluded. Mean apparent power uses the covered duration. The centered 10-second moving average in the interval-energy plot is for display, while the calculations use the unsmoothed estimates.

Report the results in **kVAh**. Estimating active energy in kWh requires active-power readings or a suitable power-factor measurement.

## Outputs

The analysis generates the following files in `output/`. The phase bar chart is built from the summary CSV.

| File | Contents |
|---|---|
| [RMS current](output/rms_current_phases.png) | Synchronized current traces with phase markers, whole machine above spindle |
| [Apparent power](output/apparent_power.png) | Estimated power in kVA for both channels |
| [Interval energy](output/apparent_energy_interval.png) | Apparent energy added between adjacent readings, with the moving average overlaid |
| [Cumulative energy](output/apparent_energy_cumulative.png) | Running apparent energy in kVAh for both channels |
| [Cycle summary](output/cycle_energy_summary.csv) | Whole-machine duration, data coverage, mean kVA, kVAh, and percentage of cycle energy by phase and for the full cycle |
| [Energy by phase](output/cycle_energy_by_phase.png) | Whole-machine phase energies in process order, with duration and mean power alongside |
