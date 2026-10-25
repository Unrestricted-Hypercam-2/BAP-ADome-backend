from paho.mqtt import client as mqtt_client
import random
import time

broker = '' # hub device name
port = 1883 # you may need to alter your firewall settings to allow this port to connect
topic = 'test' # global topic, real implementation should change this on a case-by-case basis
#client_id = f'python-mqtt-{random.randint(0, 1000)}'
#username = ''
#password = ''

# globally defined measurement results dict, should be made local for a real implementation
dataset = dict()

# hardcoded set of dummy node IDs, should get read from a file for a real implementation
fake_set_of_IDs = {'10', '11', '12', '13', '14', '15', '16', '17', '18', '19'}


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


def subscribe(client: mqtt_client):
    def on_message(client, userdata, msg):
        data = msg.payload.decode()
        sender = msg.topic
        print(f"Received '{data}' from '{sender}' topic")

        # split the data into useful values
        contents = [content.replace('"', '').strip().split(":") for content in data.split(',')]
        dataset[contents[0][1]] = contents[1][1]
        print(dataset)

        # once done, process the received data into a stucture that roughly fits the desired output for now
        if set(dataset) == fake_set_of_IDs:
            print("exporting!")
            with open("results.txt", "w") as f:
                f.write("Node ID, Value\n")
                for key in sorted(list(dataset)):
                    f.write(str(key))
                    f.write(", ")
                    f.write(dataset[key])
                    f.write("\n")

    client.subscribe(topic)
    client.on_message = on_message


def run():
    client = connect_mqtt()
    subscribe(client)
    client.loop_forever()


if __name__ == '__main__':
    run()