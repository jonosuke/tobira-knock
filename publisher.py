import json
import os
import time

import paho.mqtt.client as mqtt
from dotenv import load_dotenv

load_dotenv()

ENDPOINT = os.environ["AWS_IOT_ENDPOINT"]
TOPIC = "knock/data"
CLIENT_ID = "knock-publisher"
SENDER_ID = 1  # 送信元を表す
TIME_MS = 1000

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=CLIENT_ID)
client.tls_set(
    ca_certs="certs/AmazonRootCA1.pem",
    certfile="certs/publisher.cert.pem",
    keyfile="certs/publisher.private.key",
)
client.connect(ENDPOINT, 8883)
client.loop_start()

payload = json.dumps({"id": SENDER_ID, "time": TIME_MS})
while True:
    client.publish(TOPIC, payload, qos=1)
    print("sent", payload)
    time.sleep(1)
