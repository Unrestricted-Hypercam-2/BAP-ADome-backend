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

| step | topic | direction | payload | QoS | explanation |
|---|---|---|---|---|
| ping | `F` | hub to all | `1` | 1 | Blindly broadcast a ping to all active nodes |
| ping reply | `A` | node to hub | `<location ID>` | 1 | Active nodes reply with their location ID |
| prepare | `P` | hub to all | `T: <timestamp>, S: <n_samples>` | 1 | Prime all found nodes to measure |
| start | `S_<location ID>` | hub to the master node | `1` | 1 | Ping a master node to start measuring |
| reply | `<location ID>` | node to hub | see below | 1 | Active nodes transmit the measurement data |

Reply payload, one line, six `name:value` pairs separated by `, `:

```
T:<echoed>, N:<int>, A1:<counts>, A2:<counts>, D1:<counts>, D2:<counts>
```

- `T`: Timestamp as transmitted by the hub.
- `N`: Node identifier, separate from the location ID, unique for each node.
- `A1`, `A2`: mean ADC reading of each detector channel over the sampling window, in raw
  12-bit counts (0 to 4095). Not dBm: the hub converts.
- `D1`, `D2`: largest deviation from that mean within the window, same units.
- A reply whose timestamp does not match the current frame is ignored. A reply that does not parse is ignored and logged.

## Sequence of one frame

1. Hub subscribes to the topic of every location ID in the active set.
2. Hub publishes `P` with a fresh timestamp and the number of samples each node must average
   (`hub.py measure --samples N`, default 10); nodes arm.
3. Hub publishes `S_<id>` to one node, the master, chosen as the first ID in the active set. The master pulls
   the shared SYNC line high so all nodes sample at the same moment.
4. Each node publishes its reply on its own topic.
5. The hub returns as soon as every active ID has replied, or after the timeout (5 s, `msg_timeout`), whichever
   comes first. Nodes that did not reply are reported as missing by the backend.

Discovery (`F` and `A`) runs the same way with its own 5 s timeout and no master.

## What the backend receives

A dict per frame, `{location_id: {"pogo_ID", "node_ID", "antenna_1_avg", "antenna_2_avg", "antenna_1_std_dev",
"antenna_2_std_dev"}}`, plus the timestamp as frame id. `process_frame` stores it raw, checks it against the active
set, converts counts to dBm (placeholder constants in `backend/synthetic.py` until subgroup 2 supplies the real curve),
subtracts the per-node calibration offsets of the session, and reconstructs the pattern.

## Agreed, partly implemented

- **Position from the panel.** Each panel keeps the position of its slots in an EEPROM and the node reads it (told by
  Tytus on 4 Dec 2026). Assumed until subgroup 2 confirms: three extra pairs at the end of the reply,
  `x:<mm>, y:<mm>, z:<mm>`, in the frame of subgroup 1's CAD file (y up, origin at the centre of the sphere). Only the
  direction is used, so the unit does not matter. Implemented on our side:
  - the hub parser reads the three when all are present (`scripts/mqtt_measure.py`); with one missing they are ignored;
  - the backend uses them for the node's angle and falls back to the slot table for a reply without them (`locate` in
    `backend/positions.py`); a reply with neither is listed as `unknown`;
  - a reported position more than 3 degrees from every slot of the table is kept, listed as `off_slot`, and the hub
    prints a warning. 3 degrees is our own choice, about half the 5.9 degrees between neighbouring slots;
  - the fake nodes send their position with `--xyz`.
  Proposed, not agreed: a node that cannot read the EEPROM sends its reply without x, y, z, never zeros or an old position.
  Not changed: the topic of a reply is still the integer location ID.
- **Node orientation** via the three signal pins: nice to have, no field reserved yet.

## Open questions for subgroup 2

- The detector curve: counts to dBm, slope and offset as built, ADC reference, and where the chain stops being linear.
- The sampling: the hub sets how many samples go into `_avg`; open is how fast the node samples, and whether
  `_std_dev` is per sample or per burst.
- Whether a node can answer `find_nodes` while armed, and how long after power-up it is on the network.
