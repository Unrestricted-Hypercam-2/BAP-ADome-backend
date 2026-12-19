# Antenna dome backend

## Why this repository exists

The Antenna Dome of TU Delft measures the radiation pattern of an antenna in near real time. Power detectors at fixed
positions on a dome around the antenna read the pattern at once, and the pattern between them is interpolated. Every
detector is wired to the readout, so the number of detectors and their positions cannot be changed.

The bachelor project "Wireless Reconfigurable Antenna Dome" (EE3L1, 2026) builds a new version: sensor nodes are placed
in slots on modular panels and send their readings over a wireless network, so that the nodes can be moved to suit the
antenna under test. Subgroup 1 designs the dome and its panels, subgroup 2 the sensor nodes, and subgroup 3 the
software. This repository is the software of subgroup 3. It does three things:

1. **Collect the readings** of all nodes over Wi-Fi with MQTT (`scripts/hub.py`, `scripts/mqtt_*.py`).
2. **Turn the readings into a radiation pattern**: link every reading to the slot of its node, correct each node with
   one offset, and interpolate the pattern with a radial basis function on the sphere (`backend/`).
3. **Advise how many nodes an antenna needs and in which slots**, based on a simulation study of 16 test antennas
   (`sampling_study/`).

The sensor nodes had not been built when this was written, so everything is tested with simulated nodes and simulated
radiation patterns.

**Status:** the project ended in December 2026 (thesis and grand finale on 18 December). Branch `main` holds the final
code; the old work branches stay on GitHub for reference.

## Results

All results are from simulation, with assumed node errors (gain 2 dB, between channels 0.5 dB, noise 0.3 dB). The
numbers and their derivation are in the subgroup 3 thesis, chapter 5.

- **Interpolation:** a thin-plate spline on the sphere (`backend/interpolation/rbf.py`), chosen because it has no
  setting that depends on the antenna. At 200 nodes on the 8 x 8 array its beamwidth error is 12 %, against 29 % for the
  cubic method of the previous dome and 11 to 35 % for the spherical-harmonics fit, depending on its setting.
- **Spacing rule:** with n nodes within 90 degrees the mean spacing is d = sqrt(2 pi / n). The beamwidth comes within
  10 % for d below 0.70 half-power beamwidths, the first sidelobes within 1.5 dB for d below 0.54 (theory for power
  only: 0.56).
- **Node counts:** a beam of 20 to 25 degrees needs 100 to 150 nodes, one of 13 to 15 degrees 400 to 500 (all targets on
  average). With the nodes in a cone around a known beam, 50 to 100 nodes give the beamwidth.
- **Reconstruction time:** about 0.5 s for 802 nodes on a laptop.

The simulation output is not in git. The input patterns and the per-case tables (`sampling_study/data/*.mat`,
`cases*.csv`) stay in the working copy; the raw cuts (`cuts*/`, `before_*/`, about 4.7 GB) and `out/` were archived
outside the repository. `sampling_study/PIPELINE.md` says how to compute them again.

## Dependencies

This software requires a device capable of providing a network as well as an MQTT broker to function correctly.
Instructions on how to configure the [Ecplise Mosquitto](https://mosquitto.org/) MQTT broker to function correctly with the software are included in the project documentation.

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt    # numpy, scipy, matplotlib, paho-mqtt, pytest, and this repo
python -m pytest -q
```

`ModuleNotFoundError: No module named 'backend'` means the venv is not active. All commands run from the repo root.

## Run

- `python scripts/hub.py <verb> -h`: the hub command line (find-nodes, measure, live, calibrate, sessions, reprocess, export).
  The MQTT broker settings are in `config/mosquitto.conf`, the network set-up in `docs/network_setup.md`.
- `python -m sampling_study.advisor_page`: the advisor in the browser (http://localhost:8050): antenna size and
  frequency in, number of nodes and the slots to fill out.
- `sampling_study/PIPELINE.md`: how the study is run again, file by file.
- `docs/commands.md`: every command of the hub, on one page.

## Where is what

```
backend/          the processing library: storage, slot positions, detector conversion, calibration, interpolation
sampling_study/   the study of how many nodes an antenna needs, and the advisor
scripts/          the hub, the MQTT tools, and the import of slot tables and old-dome measurements
config/           slot tables, active node sets, MQTT broker settings, the advisor's table
data/             real data that was not generated
tests/            the tests (python -m pytest -q)
docs/             commands, network and MQTT set-up, the hub-to-node interface
```

## Slot tables and angles

Angles are `theta_deg` from the top of the dome (0 = top, 90 = the plane of the antenna) and `phi_deg` the azimuth.

- `config/slots_dome_1107.csv`: the final layout of 7 December 2026, 1107 slots on 21 panels; 802 lie above the plane
  of the antenna. Made from subgroup 1's CAD export `data/subgroup1/dome_points_spherical_oversampled.csv` with
  `scripts/import_slots.py`.
- `config/slots_dome.csv`: the earlier layout of 23 November 2026, 747 slots (`data/subgroup1/dome_points_spherical_def.csv`).
- `config/slots_old36.csv`: the 36 positions of the previous dome. Still the default of the hub and of the tests.

`data/old_dome/` holds two measured frames of the previous dome (a WR28 waveguide and a BBox array, 6 November 2026),
which `python scripts/import_mat.py data/old_dome/*.mat` loads into the database.

## Open points

- The slot numbers are the row numbers of the CAD export, and phi = 0 is provisional. Both have to be agreed with
  subgroup 1 before real nodes are placed.
- The conversion from detector counts to dBm in `backend/detector.py` uses placeholder constants until subgroup 2
  supplies the measured curve.
