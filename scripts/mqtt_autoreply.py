# Code meant to simulate a simplified Antenna Dome Node response

import random
import time
from paho.mqtt import client as mqtt_client
import numpy as np


# TODO: automatic broker detection, network based instead of hostname based
server = 'localhost'  # specify the hub device name
# ID = 10  # simple ID for testing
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


def publish(client, timestamp, sample_time, ID):
	msg_count = 1
	while True:
		topic = str(ID)
		val1 = np.average([random.randint(0, 9) for sample in range(sample_time)])
		val2 = np.average([random.randint(0, 9) for sample in range(sample_time)])
		val3 = random.random() * 10
		val4 = random.random() * 10
		msg = f"timestamp:{timestamp}, node_ID:{ID+1000}, antenna_1_avg:{val1}, antenna_2_avg:{val2}, antenna_1_max_dev:{val3}, antenna_2_max_dev:{val4}"
		time.sleep(sample_time*0.001)  # simulating sampling time
		result = client.publish(topic, msg)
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
		print(f"Received `{data}` from `{msg.topic}` topic")
		contents = [content.replace('"', '').strip().split(":") for content in data.split(',')]
		timestamp = contents[0][1]
		sample_time = int(contents[1][1])
		publish(client, timestamp, sample_time, ID)

	client.subscribe('prepare_measurement')
	client.on_message = on_message


def run(ID, broker=server):
	client = connect_mqtt(broker, 1883, ID)
	subscribe(client, ID)
	client.loop_forever()


if __name__ == '__main__':
	run()