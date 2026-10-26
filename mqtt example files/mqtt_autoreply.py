# Code meant to simulate a simplified Antenna Dome Node response

import random
import time
from paho.mqtt import client as mqtt_client


broker = ''  # hub device name
port = 1883  # you may need to alter your firewall settings to allow this port to connect
# global_topic = 'test'  # global topic, real implementation should change this on a case-by-case basis
client_id = f'python-mqtt-{random.randint(0, 1000)}'
ID = 10  # simple ID for testing
#username = ''
#password = ''

def connect_mqtt() -> mqtt_client:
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


def publish(client, timestamp):
    msg_count = 1
    while True:
        topic = str(ID)
        Val = random.randint(0, 9)
        msg = f"Timestamp:{timestamp}, Val:{Val}"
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


def subscribe(client: mqtt_client):
    def on_message(client, userdata, msg):
        timestamp = msg.payload.decode()
        print(f"Received `{timestamp}` from `{msg.topic}` topic")
        publish(client, timestamp)

    client.subscribe('prepare_measurement')
    client.on_message = on_message


def run():
    client = connect_mqtt()
    subscribe(client)
    client.loop_forever()


if __name__ == '__main__':
    run()