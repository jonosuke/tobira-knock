import json
import os

import paho.mqtt.client as mqtt
from dotenv import load_dotenv

load_dotenv()

ENDPOINT = os.environ["AWS_IOT_ENDPOINT"]
TOPIC = "knock/data"
CLIENT_ID = "knock-subscriber"


def on_connect(client, userdata, flags, reason_code, properties):
    # 再接続のたびに購読し直す
    client.subscribe(TOPIC, qos=1)


def on_message(client, userdata, msg):
    data = json.loads(msg.payload)
    print("received", data["id"], data["time"])


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=CLIENT_ID)
client.on_connect = on_connect
client.on_message = on_message
client.tls_set(
    ca_certs="certs/AmazonRootCA1.pem",
    certfile="certs/subscriber.cert.pem",
    keyfile="certs/subscriber.private.key",
)
client.connect(ENDPOINT, 8883)
client.loop_forever()
