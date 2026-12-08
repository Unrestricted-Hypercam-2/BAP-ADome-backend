# Checks how the hub reads what the nodes send, without a broker: a stub client and stub messages go through the message handlers.
import sys
import threading

import pytest

sys.path.insert(0, "scripts")
import mqtt_autoreply
import mqtt_find_nodes
import mqtt_measure


class Client:  # just enough of paho for subscribe() and publish()
    def __init__(self):
        self.published = []
    def subscribe(self, topic):
        pass
    def publish(self, topic, msg, qos=0):
        self.published.append((topic, msg)); return (0, 1)


class Msg:
    def __init__(self, topic, payload):
        self.topic, self.payload = topic, payload.encode()


# A good reply lands in the dataset, also one that leaves out the two standard deviations (they are then 0); a short, a
# non-numeric and a wrong-topic reply are dropped without raising, because an exception would stop the whole frame
def test_measure_parser_survives_garbage():
    c, dataset, done = Client(), {}, threading.Event()
    mqtt_measure.subscribe(c, [("10", 1)], 123, {10, 14}, dataset, done)
    c.on_message(c, None, Msg("10", "T:123, N:1010, A1:2500, A2:2400, D1:3, D2:3"))
    assert dataset[10]["antenna_1_avg"] == 2500 and dataset[10]["antenna_1_std_dev"] == 3 and not done.is_set()
    for bad in [Msg("11", "T:123"), Msg("11", "T:123, N:1011, A1:2500"), Msg("11", "T:abc, N:x, A1:?, A2:?, D1:?, D2:?"), Msg("node-eleven", "")]:
        c.on_message(c, None, bad)
    assert set(dataset) == {10}
    c.on_message(c, None, Msg("12", "T:999, N:1012, A1:1, A2:1, D1:0, D2:0"))
    assert 12 not in dataset  # stale timestamp
    c.on_message(c, None, Msg("14", "T:123, N:1014, A1:2100, A2:2000"))
    assert dataset[14]["antenna_2_avg"] == 2000 and dataset[14]["antenna_1_std_dev"] == 0 and dataset[14]["antenna_2_std_dev"] == 0 and done.is_set()
    assert "x" not in dataset[14]


# A reply may carry the node's own position as x, y, z, with or without the two standard deviations; all three or none
def test_measure_parser_reads_position():
    c, dataset, done = Client(), {}, threading.Event()
    mqtt_measure.subscribe(c, [("10", 1)], 123, {10, 14, 15}, dataset, done)
    c.on_message(c, None, Msg("10", "T:123, N:1010, A1:2500, A2:2400, D1:3, D2:4, x:1.5, y:770, z:-2"))
    assert (dataset[10]["x"], dataset[10]["y"], dataset[10]["z"]) == (1.5, 770.0, -2.0) and dataset[10]["antenna_2_std_dev"] == 4
    c.on_message(c, None, Msg("14", "T:123, N:1014, A1:2100, A2:2000, x:0, y:770, z:0"))
    assert dataset[14]["y"] == 770.0 and dataset[14]["antenna_1_std_dev"] == 0
    c.on_message(c, None, Msg("15", "T:123, N:1015, A1:2100, A2:2000, x:0, y:770"))
    assert "x" not in dataset[15] and "y" not in dataset[15]  # an incomplete position counts as none


# find_nodes stores ids as ints so they match the slot table, and ignores a non-numeric reply
def test_find_nodes_ids_are_ints():
    c, nodes, done = Client(), set(), threading.Event()
    mqtt_find_nodes.subscribe(c, "active_location_IDs", nodes, done, {3, 17})
    c.on_message(c, None, Msg("active_location_IDs", "3"))
    c.on_message(c, None, Msg("active_location_IDs", "hello"))
    c.on_message(c, None, Msg("active_location_IDs", "17"))
    assert nodes == {3, 17} and done.is_set()


# The fake node answers the ping with its id and sends pattern-based counts: a node on the beam reads far more than one off it
def test_fake_node():
    c = Client()
    mqtt_autoreply.subscribe(c, 26)
    c.on_message(c, None, Msg("F", "1"))
    assert c.published == [("A", "26")]
    mqtt_autoreply.BEAM = (0.0, 0.0, 20.0)  # beam straight up: pogo 26 is at theta 0, pogo 1 at theta 58.6
    on = dict(f.split(":") for f in mqtt_autoreply.message(26, 5).split(", "))
    off = dict(f.split(":") for f in mqtt_autoreply.message(1, 5).split(", "))
    assert on["T"] == "5" and on["N"] == "1026" and set(on) == {"T", "N", "A1", "A2", "D1", "D2"}
    assert float(on["A1"]) > float(off["A1"]) + 500  # counts, 0.029 V/dB on a 12-bit ADC
    mqtt_autoreply.XYZ = True  # --xyz: the node also sends its position in the CAD frame, y up, mm
    try:
        top = dict(f.split(":") for f in mqtt_autoreply.message(26, 5).split(", "))
    finally:
        mqtt_autoreply.XYZ = False
    assert float(top["y"]) == pytest.approx(770) and abs(float(top["x"])) < 0.01 and abs(float(top["z"])) < 0.01


# The fake nodes on the new dome: IDs from the active list, beam read at the new slots (slot 118 has no old position)
def test_autoreply_on_the_new_dome():
    saved = mqtt_autoreply.POSITIONS, mqtt_autoreply.BEAM
    try:
        ids, _ = mqtt_autoreply.setup(["--positions", "config/slots_dome.csv", "--active", "config/active_dome60.csv", "--beam", "74.8", "159.5", "20"])
        assert len(ids) == 60 and 118 in ids
        reply = dict(f.split(":") for f in mqtt_autoreply.message(118, 5).split(", "))
        assert int(reply["A1"]) > 0  # slot 118 sits in the beam, so it does not read the floor
    finally:
        mqtt_autoreply.POSITIONS, mqtt_autoreply.BEAM = saved
