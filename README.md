# CNC milling energy analysis

Group B recorded the RMS current of a five-axis CNC milling machine and its spindle during one cycle at the ECIU Smart Machining Challenge in Toulouse on 2 December 2026. This project identifies the machining phases and estimates apparent power and energy from the two current traces.

## Run the analysis

From the repository root, run:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python analyze_cycle.py
```

The analysis reads `output/rms_current.csv` and writes the plots and summary to `output/`. To rebuild the input CSV from the [MongoDB export](data/README.md), run `python extract_rms_current.py` before `python analyze_cycle.py`.

## Results

The **983 s** cycle produced one part. Estimated apparent energy was **3.281 kVAh** for the whole machine, including the spindle, and **0.303 kVAh** for the spindle alone. D20 roughing used **2.054 kVAh**, or **62.6%** of the whole-machine total, and lasted **615 s**. [Phase totals and mean apparent power](output/cycle_energy_summary.csv)

Apparent power uses a balanced three-phase model with **400 V line-to-line** for both channels. The spindle supply voltage is assumed. Trapezoidal integration over the recorded time intervals gives the estimates in kVAh.

### RMS current by machining phase

Phase boundaries are estimated from the spindle trace using the operation order in the [reference CNC program](assets/Mac_T.MPF). The analysis uses the boundaries in [cycle_phases.csv](cycle_phases.csv).

![Whole-machine and spindle RMS current with machining phases marked](output/rms_current_phases.png)

### Cumulative apparent energy

![Cumulative apparent energy for the whole machine and spindle](output/apparent_energy_cumulative.png)

See also the [apparent power trace](output/apparent_power.png) and the [apparent energy per reading interval](output/apparent_energy_interval.png).

### Whole-machine apparent energy by phase

![Whole-machine apparent energy by phase with duration and mean apparent power](output/cycle_energy_by_phase.png)
