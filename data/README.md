Group B - ECIU Smart Machining - data of 2 December 2026

groupb_2026.arduino_sensor.json
    Raw export from MongoDB, one document per reading, exactly as recorded.
    message.rms_current    channel 1, amperes
    message.rms_current_2  channel 2, amperes
    message.apparent_power the Arduino's own power figure. Do not use it:
                           it assumes 230 V single phase, the machine is
                           400 V three phase. Recompute from the current.
    message.timestamp      the Raspberry Pi's clock, use this one
    timestamp              when the laptop stored it, about 3 s later

fact_power.csv, fact_run_summary.csv, energy_breakdown.csv, dim_*.csv
    Processed tables: cleaned, power recomputed for three phase, energy
    integrated on real timestamps, machine states labelled.

run_sheet.csv
    One row per run: times, clamp location, power model used.
