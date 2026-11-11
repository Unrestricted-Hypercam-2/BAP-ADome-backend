# hub

What runs on the hub computer. Run from the repo root.

| File | Does |
|---|---|
| `advise.py` | The advisor: antenna size (cm and GHz, wavelengths, or beamwidth) and acceptable error in, number of evenly spread nodes out, from the sampling study's curves |
| `hub.py` | The command line: `find-nodes`, `measure`, `live`, `calibrate`, `sessions`, `reprocess`, `export`. `python hub/hub.py <verb> -h` |
| `mqtt_find_nodes.py` | Pings the network, returns the location IDs that answer (Tytus) |
| `mqtt_measure.py` | Requests one frame from the nodes over MQTT, returns the readings dict (Tytus) |
| `mqtt_autoreply.py` | Fake nodes for testing without hardware; answer the ping and reply with counts from a beam at their slot |

The message format between hub and nodes is in `docs/interface.md`.

Quick test without hardware, three terminals: `mosquitto -p 1883`, `python hub/mqtt_autoreply.py 1 2 3 4 5 6`, `python hub/hub.py measure --show`.
