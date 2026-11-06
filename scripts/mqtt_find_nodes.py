# basic node locating functionality for the ADome hub

from paho.mqtt import client as mqtt_client
import random
import time
import threading

# TODO: automatic broker detection, network based instead of hostname based
server = 'localhost'  # specify the hub device name, 'localhost' should always work here unless an external device is being used as the broker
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


def ping_active_nodes(client, timestamp):
	# Prototype ping signal, sends a message with the relevant topic so that the nodes will respond
	msg_count = 1
	while True:
		msg = "T: " + str(timestamp)
		result = client.publish('find_nodes', msg, qos=1)
		# result: [0, 1]
		status = result[0]
		if status == 0:
			print(f"Sent '{timestamp}' to topic 'find_nodes'")
			break
		else:
			print(f"Failed to send message to topic 'find_nodes'")
		msg_count += 1
		if msg_count > 5:
			# break the loop after some time
			print("Failed to send message to topic too many times!")
			break


def subscribe(client: mqtt_client, topic, nodes, messages_received_event, expected_IDs=None):
	def on_message(client, userdata, msg):
		data = msg.payload.decode()  # expected data: a node's location_ID
		topic = msg.topic
		print(f"Received node location ID '{data}' from '{topic}'")

		# add received ID to nodes set; ids are ints like the slot table, anything else is ignored
		try:
			nodes.add(int(data))
		except ValueError:
			print(f"Ignored '{data}' on '{topic}': not a location ID")
			return

		if nodes == expected_IDs and expected_IDs is not None:  # disconnect once all expected nodes have been received
			messages_received_event.set()

	client.subscribe(topic)
	client.on_message = on_message


def run(expected_IDs=None, broker=server):
	# prepare a client for paho-mqtt
	client = connect_mqtt(broker, 1883, f'ADome_hub-{random.randint(0, 1000)}')

	# define a timestamp for the sent message, currently entirely superfluous
	timestamp = time.time_ns()

	nodes = set()  # result variable, calling this function again for any reason overwrites it again
	messages_received_event = threading.Event()  # set by on_message once every expected node has answered

	# subscribe to the active location IDs topic
	# listens to responses to the ping it will send out and adds the IDs to the 'nodes' set
	subscribe(client, 'active_location_IDs', nodes, messages_received_event, expected_IDs)

	# publish a ping to all nodes in the network in order to determine which are active
	# timestamp is currently sent as the message payload but it does not do anything
	ping_active_nodes(client, timestamp)

	client.loop_start()

	# stop waiting on the measurement data if not all responses have arrived past a certain time
	messages_received_event.wait(timeout=msg_timeout)

	# disconnect on timeout, so nothing leaks or writes into dataset after return;
	# disconnect first so the loop thread exits at once instead of after paho's 1 s tick
	client.disconnect()
	client.loop_stop()

	# once done, output to a file for verification, testing only, actual output is in the nodes variable
	# print("exporting test file!")
	# with open("test_nodes.txt", "w") as f:
	# 	f.write("location ID:\n")
	# 	for node in sorted(nodes):
	# 		f.write(str(node))
	# 		f.write("\n")

	return nodes


if __name__ == '__main__':
	result = run()
	print(result)




