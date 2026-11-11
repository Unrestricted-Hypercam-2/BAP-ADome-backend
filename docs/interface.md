# Hub to node interface

What goes over MQTT between the hub and the nodes, and what the hub hands to the backend. This is the contract
subgroup 2's firmware and subgroup 3's code are written against. Change it here first, then in the code.
Current implementation: `scripts/mqtt_find_nodes.py`, `scripts/mqtt_measure.py`, fake node `scripts/mqtt_autoreply.py`.

## Names

- **location ID**: the slot a node sits in, an integer, the same number as `pogo_id` in the slot table
  (`config/slots_old36.csv`: `pogo_id, theta_deg, phi_deg`). The hub addresses nodes by it. Everything in the
  backend is keyed by it.
- **node ID**: the hardware identity of the board, an integer, carried in the reply for bookkeeping only.
- **active set**: the location IDs that currently hold a node, found with the ping below or given as a CSV.
- **frame**: one measurement of all active nodes, identified by the hub's timestamp.
- **broker**: Mosquitto on the hub, port 1883, `localhost` from the hub's point of view.

## Topics and messages

All payloads are plain text. Timestamps are the hub's `time.time_ns()`, an integer, and must be echoed back exactly.

| step | topic | direction | payload | QoS |
|---|---|---|---|---|
| ping | `find_nodes` | hub to all | `T: <timestamp>` | 1 |
| ping reply | `active_location_IDs` | node to hub | `<location ID>` | 1 |
| prepare | `prepare_measurement` | hub to all | `T: <timestamp>, S: <n_samples>` | 1 |
| start | `start-<location ID>` | hub to the master node | `1` | 1 |
| reply | `<location ID>` | node to hub | see below | 1 |

Reply payload, one line, six `name:value` pairs separated by `, `:

```
timestamp:<echoed>, node_ID:<int>, antenna_1_avg:<counts>, antenna_2_avg:<counts>, antenna_1_max_dev:<counts>, antenna_2_max_dev:<counts>
```

- `antenna_1_avg`, `antenna_2_avg`: mean ADC reading of each detector channel over the sampling window, in raw
  12-bit counts (0 to 4095). Not dBm: the hub converts.
- `antenna_1_max_dev`, `antenna_2_max_dev`: largest deviation from that mean within the window, same units.
- A reply whose timestamp does not match the current frame is ignored. A reply that does not parse is ignored and logged.

## Sequence of one frame

1. Hub subscribes to the topic of every location ID in the active set.
2. Hub publishes `prepare_measurement` with a fresh timestamp and the number of samples each node must average
   (`hub.py measure --samples N`, default 10); nodes arm.
3. Hub publishes `start-<id>` to one node, the master, chosen as the first ID in the active set. The master pulls
   the shared SYNC line high so all nodes sample at the same moment.
4. Each node publishes its reply on its own topic.
5. The hub returns as soon as every active ID has replied, or after the timeout (5 s, `msg_timeout`), whichever
   comes first. Nodes that did not reply are reported as missing by the backend.

Discovery (`find_nodes` and `active_location_IDs`) runs the same way with its own 5 s timeout and no master.

## What the backend receives

A dict per frame, `{location_id: {"pogo_ID", "node_ID", "antenna_1_avg", "antenna_2_avg", "antenna_1_max_dev",
"antenna_2_max_dev"}}`, plus the timestamp as frame id. `process_frame` stores it raw, checks it against the active
set, converts counts to dBm (placeholder constants in `backend/synthetic.py` until subgroup 2 supplies the real curve),
subtracts the per-node calibration offsets of the session, and reconstructs the pattern.

## Agreed but not implemented

- **Position from the panel.** Panels store their xyz and pass it to the node over UART (meeting 28 Oct). Proposed:
  three extra pairs in the reply, `x:<m>, y:<m>, z:<m>` in the dome frame (z up, any length unit). The backend
  already uses them when a reading carries all three and falls back to the slot table otherwise (`locate` in
  `backend/positions.py`); the hub parser does not read them yet. Field names to be confirmed before that is added.
- **Node orientation** via the three signal pins: nice to have, no field reserved yet.

## Open questions for subgroup 2

- The detector curve: counts to dBm, slope and offset as built, ADC reference, and where the chain stops being linear.
- The sampling: the hub sets how many samples go into `_avg`; open is how fast the node samples, and whether
  `_max_dev` is per sample or per burst.
- Whether a node can answer `find_nodes` while armed, and how long after power-up it is on the network.
