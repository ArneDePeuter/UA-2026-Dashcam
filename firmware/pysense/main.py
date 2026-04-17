import time
import json
import pycom

from pycoproc_2 import Pycoproc
from LIS2HH12 import LIS2HH12
from mqtt import MQTTClient
from wifi import Wifi
from clock import Clock


class Config:
    SSID = 'DashcamAP'
    PASSWORD = 'ChangeThisPass123'
    WIFI_CONFIG = 'dhcp'

    HOST_IP = '10.42.0.1'
    NTP_SERVER = 'pool.ntp.org'

    MQTT_BROKER = HOST_IP
    MQTT_PORT = 1883
    MQTT_TOPIC_SAMPLE = b'sample/acceleration'

    SENSOR_ID = 'pysense'
    SENSOR_DELAY_S = 0.2

    MQTT_RECONNECT_DELAY_S = 2


class SensorNode:
    def __init__(self, config):
        self.config = config

        self.wifi = Wifi(config.SSID, config.PASSWORD, config.WIFI_CONFIG)
        self.clock = Clock(config.NTP_SERVER)

        self.client = None
        self.py = None
        self.acc = None

    def setup(self):
        pycom.heartbeat(False)

        self.wifi.connect()
        self.clock.sync_time()

        self.py = Pycoproc()
        self.acc = LIS2HH12(self.py)

        self.connect_mqtt()

    def connect_mqtt(self):
        self.client = MQTTClient(
            self.config.SENSOR_ID + "-pub",
            self.config.MQTT_BROKER,
            port=self.config.MQTT_PORT,
            keepalive=60
        )
        self.client.connect()

    def disconnect_mqtt(self):
        if self.client is not None:
            try:
                self.client.disconnect()
            except Exception:
                pass
        self.client = None

    def ensure_mqtt_connected(self):
        if self.client is None:
            self.connect_mqtt()

    def publish_sample(self):
        ax, ay, az = self.acc.acceleration()

        sample = {
            'timestamp': self.clock.now(),
            'ax': ax,
            'ay': ay,
            'az': az
        }

        payload = json.dumps(sample)

        try:
            self.ensure_mqtt_connected()
            self.client.publish(self.config.MQTT_TOPIC_SAMPLE, payload)

        except Exception as e:
            print("MQTT publish failed:", e)
            self.disconnect_mqtt()
            time.sleep(self.config.MQTT_RECONNECT_DELAY_S)

            try:
                self.ensure_mqtt_connected()
                self.client.publish(self.config.MQTT_TOPIC_SAMPLE, payload)

            except Exception as e2:
                print("MQTT retry failed:", e2)
                self.disconnect_mqtt()

    def sampling_loop(self):
        while True:
            self.wifi.ensure_connected()
            self.publish_sample()
            time.sleep(self.config.SENSOR_DELAY_S)

    def run(self):
        self.setup()
        self.sampling_loop()


def main():
    node = SensorNode(Config)
    node.run()


main()