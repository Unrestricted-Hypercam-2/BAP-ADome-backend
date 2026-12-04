# Fake Antenna Dome node(s) for testing without hardware: answers the find_nodes ping with its location ID and a
# prepare_measurement request with counts taken from a beam pattern at its own slot position, so the hub shows a
# real-looking dome. One process can run many nodes, e.g.
#   python scripts/mqtt_autoreply.py 1 2 3 4 5 6 16 17 18 19 20 21 22 26 --beam 30 45 20
#   python scripts/mqtt_autoreply.py --positions config/slots_dome.csv --active config/active_dome60.csv --beam 30 45 20   # new dome
# Run from the repo root (it uses backend.synthetic and the slot table). mqtt_autoreply.run(ID) still works for one node.
import argparse
import random
import threading
import time

from paho.mqtt import client as mqtt_client

from backend.geom import sph2cart
from backend.synthetic import beam_db, synthetic_frame
from backend.positions import load_active, load_positions

# TODO: automatic broker detection, network based instead of hostname based
server = 'localhost'  # specify the hub device name
POSITIONS = load_positions("config/slots_old36.csv")
BEAM = (30.0, 45.0, 20.0)  # theta0, phi0, n of the cos^n beam every fake node measures; --beam overrides
XYZ = False  # --xyz: also send the node's position as x, y, z in subgroup 1's CAD frame (y up, mm), as a node reading its panel would
RADIUS_MM = 770  # the slots lie at 762 to 782 mm from the centre; only the direction is used
#username = ''
#password = ''


def connect_mqtt(broker, port, client_id):
	def on_connect(client, userdata, flags, reason_code, properties):
		if reason_code == 0:
			print("Connected to MQTT Broker!")
		else:
			print(f"Failed to connect, return code {reason_code}")

	client = mqtt_client.Client(
		client_id=f'python-mqtt-{client_id}',
		callback_api_version=mqtt_client.CallbackAPIVersion.VERSION2,
	)
	# client.username_pw_set(username, password)
	client.on_connect = on_connect
	client.connect(broker, port)
	return client


# The reply of node ID: ADC counts of the two antennas for the beam at this node's slot, with 0.3 dB noise;
# a node without a slot in the table reads the floor
def message(ID, timestamp):
	pattern = lambda t, p: beam_db(t, p, *BEAM)
	r = synthetic_frame(POSITIONS, active={ID}, pattern=pattern, seed=random.randrange(1 << 30)).get(ID)
	a1, a2, d1, d2 = (r["antenna_1_avg"], r["antenna_2_avg"], r["antenna_1_max_dev"], r["antenna_2_max_dev"]) if r else (0, 0, 0, 0)
	reply = f"T:{timestamp}, N:{ID+1000}, A1:{a1}, A2:{a2}, D1:{d1}, D2:{d2}"
	if XYZ and ID in POSITIONS:
		x, y, z = (float(RADIUS_MM * c) for c in sph2cart(*POSITIONS[ID]))  # our frame, z up
		reply += f", x:{x:.1f}, y:{z:.1f}, z:{-y:.1f}"  # to the CAD frame: its y is up, its z is our -y
	return reply


def publish(client, timestamp, n_samples, ID):
	msg_count = 1
	while True:
		topic = str(ID)
		msg = message(ID, timestamp)
		time.sleep(n_samples*0.001)  # stand-in for taking n_samples readings, one millisecond each
		result = client.publish(topic, msg, qos=1)
		# result: [0, 1]
		status = result[0]
		if status == 0:
			print(f"Sent `{msg}` to topic `{topic}`")
			break
		else:
			print(f"Failed to send message to topic {topic}")
		msg_count += 1
		time.sleep(0.1)
		if msg_count > 5:
			print("Failed to send message to topic too many times!")
			break

def subscribe(client: mqtt_client, ID):
	def on_message(client, userdata, msg):
		data = msg.payload.decode()
		print(f"Received `{data}` from topic `{msg.topic}`")
		if msg.topic == 'F':  # the hub asks who is there: answer with the location ID
			client.publish('A', str(ID), qos=1)
			print(f"Sent `{ID}` to topic `A`")
			return
		contents = [content.replace('"', '').strip().split(":") for content in data.split(',')]
		timestamp = contents[0][1]
		n_samples = int(contents[1][1])
		publish(client, timestamp, n_samples, ID)

	client.subscribe([('P', 1), ('F', 1)])
	client.on_message = on_message


def run(ID, broker=server):
	client = connect_mqtt(broker, 1883, ID)
	subscribe(client, ID)
	client.loop_forever()


# Read the command line: sets the slot table and the beam, returns the location IDs of the fake nodes
def setup(argv=None):
	global POSITIONS, BEAM, XYZ
	p = argparse.ArgumentParser()
	p.add_argument("ids", type=int, nargs="*", help="location IDs of the fake nodes, one thread each")
	p.add_argument("--broker", default=server)
	p.add_argument("--beam", type=float, nargs=3, metavar=("THETA0", "PHI0", "N"), help="cos^n beam the nodes see")
	p.add_argument("--positions", help="slot table CSV, the same one the hub gets; the old dome's 36 positions by default")
	p.add_argument("--active", help="CSV of pogo IDs to run as fake nodes, instead of typing the IDs")
	p.add_argument("--xyz", action="store_true", help="also send each node's x, y, z (CAD frame, y up, mm)")
	args = p.parse_args(argv)
	XYZ = args.xyz
	if args.positions:
		POSITIONS = load_positions(args.positions)
	if args.beam:
		BEAM = tuple(args.beam)
	ids = sorted(set(args.ids) | (load_active(args.active, POSITIONS) if args.active else set()))
	if not ids:
		p.error("give location IDs or --active")
	unknown = [i for i in ids if i not in POSITIONS]
	if unknown:  # these would send zeros, which looks like a dark dome
		print(f"warning: IDs {unknown} have no slot in the position table and will read the floor; pass --positions")
	return ids, args.broker


if __name__ == '__main__':
	ids, broker = setup()
	for ID in ids:
		threading.Thread(target=run, args=(ID, broker), daemon=True).start()
	print(f"{len(ids)} fake nodes up, beam theta0 {BEAM[0]:g} phi0 {BEAM[1]:g} n {BEAM[2]:g}; Ctrl-C to stop")
	while True:
		time.sleep(1)
