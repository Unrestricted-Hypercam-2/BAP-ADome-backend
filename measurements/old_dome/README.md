# Old dome measurements

Two real frames from the previous dome (36 sensors, `slot_tables/slots_old36.csv` order), received 6 Nov 2026.
Each `.mat` holds `valuesdB`, 2 x 36: the two antenna channels per sensor in dBm after the old responsivity curve,
averaged over 32 samples, gimbal at angle 0. The old detector floor shows as -40.6 dBm. No per-node calibration.

- `Wr28_waveguide_...`: WR28 open waveguide in a bent holder, 17.4 dBm in. Broad beam.
- `BBox_CH05-12_...`: BBox phased array, channels 5-12, 6 dBm generator plus 11 dB amplifier. Sharper beam.

Load into the database with `python experiments/import_mat.py measurements/old_dome/*.mat`, then `hub.py sessions` and `hub.py reprocess --cut`.
