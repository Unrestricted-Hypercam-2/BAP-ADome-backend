# basic measurement request and read functionality for the ADome hub

from paho.mqtt import client as mqtt_client
import random
import time
import threading

# TODO: automatic broker detection, network based instead of hostname based
server = 'localhost'  # specify the hub device name, 'localhost' should always work here unless an external device is being used as the broker
msg_timeout = 10  # how long to wait on replies from nodes upon sending a measurement request


def connect_mqtt(broker, port, client_id):
	def on_connect(client, userdata, flags, reason_code, properties):
		if reason_code == 0:
			print("Connected to MQTT Broker!")
		else:
			print(f"Failed to connect, return code {reason_code}")

	client = mqtt_client.Client(
		client_id=client_id,
		callback_api_version=mqtt_client.CallbackAPIVersion.VERSION2,
	)
	# client.username_pw_set(username, password)
	client.on_connect = on_connect
	client.connect(broker, port)
	return client


def prepare_measurement(client, samples, timestamp):
	# Start signal, sends a message with the relevant topic to prime all nodes to activate
	msg_count = 1
	print("Preparing measurement:")
	while True:
		msg = "T: " + str(timestamp) + ", S: " + str(samples)
		result = client.publish('P', msg, qos=1)
		# result: [0, 1]
		status = result[0]
		if status == 0:
			print(f"Sent `{msg}` into network with topic `P`")
			break
		else:
			print(f"Failed to send message to topic `P`")
		msg_count += 1
		if msg_count > 5:
			# break the loop after some time
			print("Failed to send message to topic too many times!")
			break


def start_measurement(client):
	# Start signal, sends a message with the relevant topic to get all nodes to activate
	msg_count = 1
	print("Starting measurement:")
	while True:
		msg = '1'
		result = client.publish(f'S', msg, qos=1)
		# result: [0, 1]
		status = result[0]
		if status == 0:
			print(f"Sent start signal `S` into network, awaiting responses.")
			break
		else:
			print(f"Failed to send message to topic `S`")
		msg_count += 1
		if msg_count > 5:
			# break the loop after some time
			print("Failed to send message to topic too many times!")
			break


def subscribe(client: mqtt_client, topic, reference_time, expected_IDs, dataset, messages_received_event):
	def on_message(client, userdata, msg):
		data = msg.payload.decode()
		print(f"Received `{data}` from node with location ID `{msg.topic}`")
		current_time = time.time_ns()

		# split the data into useful values, see the names in the 'dataset' dict for info on what these are.
		# a malformed reply is reported and dropped; an exception here would kill paho's network thread and the whole frame
		try:
			topic = int(msg.topic)  # retrieve the specific node's location_ID
			contents = [content.replace('"', '').strip().split(":") for content in data.split(',')]
			named = {c[0]: c[1] for c in contents[4:]}  # after the four fixed fields: D1, D2 and x, y, z, each optional
			reading = {
				"pogo_ID": topic,
				"node_ID": int(contents[1][1]),
				"antenna_1_avg": float(contents[2][1]),
				"antenna_2_avg": float(contents[3][1]),
				"antenna_1_max_dev": float(named.get("D1", 0)),  # a node may leave out the two max deviations: they count as 0
				"antenna_2_max_dev": float(named.get("D2", 0))
			}
			if all(k in named for k in "xyz"):  # the node's own position, read from the panel; all three or none
				reading.update({k: float(named[k]) for k in "xyz"})
			stamp = int(contents[0][1])
		except (ValueError, IndexError) as e:
			print(f"Ignored malformed reply on '{msg.topic}': {e}")
			return
		if stamp == reference_time:  # only add data to dataset if it shares the timestamp with the related prepare_measurement signal
			dataset[topic] = reading
		else:
			print("message transfer time:", current_time - stamp)
		if set(dataset) == expected_IDs:  # disconnect once all expected nodes have been received
			messages_received_event.set()

	client.subscribe(topic)
	client.on_message = on_message


def run(location_IDs, n_samples, broker=server):
	# location_IDs: set of locaiton IDs from which a readout is expected (the active set)
	# arrange the location IDs into a list of (location ID, quality of service) tuples to fit the structure required for client.subscribe
	topics = [(str(location_ID), 1) for location_ID in location_IDs]

	# prepare a client for paho-mqtt
	client = connect_mqtt(broker, 1883, f'ADome_hub-{random.randint(0, 1000)}')

	# define a timestamp for the sent message, serving as an ID for the measurement instance
	timestamp = time.time_ns()

	dataset = dict()  # one result dict per measurement, so a later run can never return an earlier run's readings
	messages_received_event = threading.Event()  # set by on_message once every expected node has answered

	# subscribe to topics that fit any of the provided pogo_IDs
	# process the output into the 'dataset' dict
	# the format of dataset is determined in subscribe()
	subscribe(client, topics, timestamp, location_IDs, dataset, messages_received_event)

	# publish the prepare measurement signal, using the timestamp as the identifier of the specific measurement
	prepare_measurement(client, n_samples, timestamp)

	# publish the start measurement signal to a single node, which will serve as the master node
	# which node is selected to act as the master is unimportant, as all nodes should be able to fill this role
	# in case you need a specific node to work as master, change 'topics[0]' to '([node identifier], 1)'
	start_measurement(client)
	client.loop_start()

	# stop waiting on the measurement data if not all responses have arrived past a certain time
	messages_received_event.wait(timeout=msg_timeout)

	# disconnect on timeout, so nothing leaks or writes into dataset after return;
	# disconnect first so the loop thread exits at once instead of after paho's 1 s tick
	client.disconnect()
	client.loop_stop()

	# once done, output to a file for verification, testing only, actual output is in the dataset variable
	# print("exporting test file!")
	# with open("test_result.txt", "w") as f:
	# 	f.write("pogo ID, node ID, antenna 1 average, antenna 2 average, antenna 1 max deviation, antenna 2 max deviation\n")
	# 	for key in sorted(list(dataset)):
	# 		f.write(str(dataset[key]))
	# 		f.write("\n")

	return (dataset, timestamp)


if __name__ == '__main__':
	result = run({10, 11}, 32)  # dummy IDs, mqtt_autoreply answers as node 10
	print(result)




