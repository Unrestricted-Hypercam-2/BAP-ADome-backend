# Tests for the MQTT parsers without a broker: a stub client and stub messages go through the on_message closures.
import sys
import threading

import pytest

sys.path.insert(0, "experiments" if "import_mat" in __file__ else "hub")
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


# A good reply lands in the dataset; a short, a non-numeric and a wrong-topic reply are dropped without raising
def test_measure_parser_survives_garbage():
    c, dataset, done = Client(), {}, threading.Event()
    mqtt_measure.subscribe(c, [("10", 1)], 123, {10}, dataset, done)
    c.on_message(c, None, Msg("10", "timestamp:123, node_ID:1010, antenna_1_avg:2500, antenna_2_avg:2400, antenna_1_max_dev:3, antenna_2_max_dev:3"))
    assert dataset[10]["antenna_1_avg"] == 2500 and done.is_set()
    for bad in [Msg("11", "timestamp:123"), Msg("11", "timestamp:abc, node_ID:x, antenna_1_avg:?, antenna_2_avg:?, antenna_1_max_dev:?, antenna_2_max_dev:?"), Msg("node-eleven", "")]:
        c.on_message(c, None, bad)
    assert set(dataset) == {10}
    c.on_message(c, None, Msg("12", "timestamp:999, node_ID:1012, antenna_1_avg:1, antenna_2_avg:1, antenna_1_max_dev:0, antenna_2_max_dev:0"))
    assert 12 not in dataset  # stale timestamp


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
    c.on_message(c, None, Msg("find_nodes", "T: 1"))
    assert c.published == [("active_location_IDs", "26")]
    mqtt_autoreply.BEAM = (0.0, 0.0, 20.0)  # beam straight up: pogo 26 is at theta 0, pogo 1 at theta 58.6
    on = dict(f.split(":") for f in mqtt_autoreply.message(26, 5).split(", "))
    off = dict(f.split(":") for f in mqtt_autoreply.message(1, 5).split(", "))
    assert on["timestamp"] == "5" and on["node_ID"] == "1026"
    assert float(on["antenna_1_avg"]) > float(off["antenna_1_avg"]) + 500  # counts, 0.029 V/dB on a 12-bit ADC
