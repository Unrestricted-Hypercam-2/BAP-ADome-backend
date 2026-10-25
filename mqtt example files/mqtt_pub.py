from paho.mqtt import client as mqtt_client
import random
import time


broker = '' # hub device name
port = 1883 # you may need to alter your firewall settings to allow this port to connect
topic = 'test' # global topic, real implementation should change this on a case-by-case basis
#client_id = f'python-mqtt-{random.randint(0, 1000)}'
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


def publish(client):
    msg_count = 1
    # hardcoded set of dummy node IDs, stand-in for multiple nodes transmitting, kinda
    fake_set_of_IDs = {10, 11, 12, 13, 14, 15, 16, 17, 18, 19}
    simulated_IDs = set()
    while True:
        time.sleep(1)
        print("Enter a dummy ID (from 10 to 19):")
        ID = input()
        print("Enter a dummy value (from 0 to 9):")
        Val = input()
        # Alternate option to randomly select these values:
        #ID = random.randint(10, 19)
        #Val = random.randint(0, 9)
        msg = f"ID:{ID}, Val:{Val}"
        result = client.publish(topic, msg)
        # result: [0, 1]
        status = result[0]
        if status == 0:
            print(f"Sent `{msg}` to topic `{topic}`")
            simulated_IDs.add(ID)
        else:
            print(f"Failed to send message to topic {topic}")
        msg_count += 1
        if msg_count > 20:
            # break the loop after some time
            print("Exceeded message limit!")
            break
        if fake_set_of_IDs == simulated_IDs:
            # break the loop after all IDs have sent a value
            print("All IDs sent!")
            break


def run():
    client = connect_mqtt()
    client.loop_start()
    publish(client)
    client.loop_stop()
    client.disconnect()


if __name__ == '__main__':
    run()




