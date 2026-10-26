# basic measurement request and read functionality for the ADome hub

from paho.mqtt import client as mqtt_client
import random
import time

# TODO: automatic broker detection
broker = ''  # hub device name, use 'localhost' for testing on one device
port = 1883  # you may need to alter your firewall settings to allow this port to connect
client_id = f'python-mqtt-{random.randint(0, 1000)}'
#username = ''
#password = ''


def connect_mqtt():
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


def publish(client, topic):
	# Prototype start signal, sends a message with the relevant topic to get all nodes to activate
	msg_count = 1
	timestamp = time.time()  # define a timestamp for the sent message, serving as an ID for the measurement instance
	while True:
		result = client.publish(topic, timestamp)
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
	return timestamp


def subscribe(client: mqtt_client, topic, reference_time, dataset, expected_IDs):
	def on_message(client, userdata, msg):
		data = msg.payload.decode()
		topic = int(msg.topic)  # retrieve the specific node's pogo_ID
		print(f"Received '{data}' from pogo ID '{topic}'")

		# split the data into useful values, currently: content[0] = timestamp, content[1] = 'value' (dummy variable)
		contents = [content.replace('"', '').strip().split(":") for content in data.split(',')]
		if float(contents[0][1]) == reference_time:  # only add data to dataset if it shares the timestamp with the related prepare_measurement signal
			dataset[topic] = float(contents[1][1])
			# print(dataset)
		if set(dataset) == expected_IDs:  # disconnect once all expected nodes have been received
			client.disconnect()

	client.subscribe(topic)
	client.on_message = on_message
	return dataset


def run():
	# dict that should contain all measurements on export
	dataset = dict()

	# hardcoded set of dummy node IDs, should get read from a file for a real implementation
	fake_set_of_IDs = {10}
	# set of pogo_IDs from which a readout is expected
	pogo_IDs = fake_set_of_IDs
	# arrange the pogo IDs into a list of (pogo ID, quality of service) tuples to fit the structure required for client.subscribe
	topics = [(str(pogo_ID), 1) for pogo_ID in pogo_IDs]

	# prepare a client for paho-mqtt
	client = connect_mqtt()

	# publish the prepare measurement signal, and save the timestamp for purposes of verifying received signals in future steps
	reference_time = publish(client, 'prepare_measurement')

	# TODO: publish the start measurement signal to the master panel, currently using simulated nodes that don't use it

	# subscribe to topics that fit any of the provided pogo_IDs, process the output into a dict with the desired shape, specified in subscribe()
	# TODO: add a method to specify a timeout, providing an incomplete dataset and notifying of that fact if the time limit is exceeded.
	dataset = subscribe(client, topics, reference_time, dataset, pogo_IDs)
	client.loop_forever()

	# once done, output to a file for verification, testing only, actual output is in the dataset variable
	print("exporting test file!")
	with open("test_result.txt", "w") as f:
		f.write("pogo ID, Value\n")
		for key in sorted(list(dataset)):
			f.write(str(key))
			f.write(", ")
			f.write(str(dataset[key]))
			f.write("\n")
	return dataset


if __name__ == '__main__':
	result = run()
	print(result)




