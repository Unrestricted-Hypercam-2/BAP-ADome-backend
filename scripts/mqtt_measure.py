# basic measurement request and read functionality for the ADome hub

from paho.mqtt import client as mqtt_client
import random
import time
import threading

# TODO: automatic broker detection, network based instead of hostname based
server = ''  # specify the hub device name
msg_timeout = 5  # how long to wait on replies from nodes upon sending a measurement request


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


def publish(client, topic, sample_time_ms, timestamp):
	# Prototype start signal, sends a message with the relevant topic to get all nodes to activate
	msg_count = 1
	while True:
		msg = "T: " + str(timestamp) + ", S: " + str(sample_time_ms)
		result = client.publish(topic, msg)
		# result: [0, 1]
		status = result[0]
		if status == 0:
			print(f"Sent '{timestamp}' to topic '{topic}'")
			break
		else:
			print(f"Failed to send message to topic '{topic}'")
		msg_count += 1
		if msg_count > 5:
			# break the loop after some time
			print("Failed to send message to topic too many times!")
			break


def subscribe(client: mqtt_client, topic, reference_time, expected_IDs, dataset, messages_received_event):
	def on_message(client, userdata, msg):
		data = msg.payload.decode()
		topic = int(msg.topic)  # retrieve the specific node's pogo_ID
		print(f"Received '{data}' from pogo ID '{topic}'")

		# split the data into useful values, see the names in the 'dataset' dict for info on what these are.
		contents = [content.replace('"', '').strip().split(":") for content in data.split(',')]
		if float(contents[0][1]) == reference_time:  # only add data to dataset if it shares the timestamp with the related prepare_measurement signal
			dataset[topic] = {
				"pogo_ID": topic,
				"node_ID": int(contents[1][1]),
				"antenna_1_avg": float(contents[2][1]),
				"antenna_2_avg": float(contents[3][1]),
				"antenna_1_max_dev": float(contents[4][1]),
				"antenna_2_max_dev": float(contents[5][1])
			}
			# print(dataset)
		if set(dataset) == expected_IDs:  # disconnect once all expected nodes have been received
			messages_received_event.set()

	client.subscribe(topic)
	client.on_message = on_message


def run():
	# hardcoded set of dummy node IDs, should get read from a file for a real implementation
	fake_set_of_IDs = {10, 11}
	# set of pogo_IDs from which a readout is expected
	pogo_IDs = fake_set_of_IDs
	# arrange the pogo IDs into a list of (pogo ID, quality of service) tuples to fit the structure required for client.subscribe
	topics = [(str(pogo_ID), 1) for pogo_ID in pogo_IDs]

	# prepare a client for paho-mqtt
	client = connect_mqtt(server, 1883, f'ADome_hub-{random.randint(0, 1000)}')

	# define a timestamp for the sent message, serving as an ID for the measurement instance
	timestamp = time.time()

	dataset = dict()  # one result dict per measurement, so a later run can never return an earlier run's readings
	messages_received_event = threading.Event()  # set by on_message once every expected node has answered

	# subscribe to topics that fit any of the provided pogo_IDs
	# process the output into this run's 'dataset' dict
	# the format of dataset is determined in on_message()
	subscribe(client, topics, timestamp, pogo_IDs, dataset, messages_received_event)

	# publish the prepare measurement signal, using the timestamp as the identifier of the specific measurement
	publish(client, 'prepare_measurement', 10, timestamp)

	# TODO: publish the start measurement signal to the master panel, currently using simulated nodes that don't use it

	client.loop_start()

	# stop waiting on the measurement data if not all responses have arrived past a certain time
	messages_received_event.wait(timeout=msg_timeout)
	client.disconnect()  # also on timeout, so nothing leaks or writes into dataset after return; disconnect first so the loop thread exits at once instead of after paho's 1 s tick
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
	result = run()
	print(result)




