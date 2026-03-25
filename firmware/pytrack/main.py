import time
import pycom
from wlan import connect_wifi
from data_handler import SocketDataHandler
from pycoproc_2 import Pycoproc
from L76GNSS import L76GNSS

pycom.heartbeat(False)

SSID = 'coral-ap'
PASSWORD = 'strongpass123'
CONFIG = ('192.168.4.3', '255.255.255.0', '192.168.4.1', '192.168.4.1')
CORAL_IP = '192.168.4.1'
PORT = 9000
SENSOR_DELAY = 1


def connect_wifi_with_indicator(ssid, password, config):
    # set color to red to indicate that we're not connected to Wi-Fi yet
    pycom.rgbled(0xff0000)
    wlan = connect_wifi(ssid, password, config)
    # set color to green to indicate that we're connected to Wi-Fi
    pycom.rgbled(0x00ff00)
    return wlan

wlan = connect_wifi_with_indicator(SSID, PASSWORD, CONFIG)

py = Pycoproc()
gps = L76GNSS(py, timeout=None)

data_handler = SocketDataHandler(CORAL_IP, PORT)

while True:
    now = time.time()
    lon, lat = gps.coordinates()
    sent = data_handler.handle({
        'ts': now,
        'gps': {'lon': lon, 'lat': lat}
    })

    if not sent:
        if not wlan.isconnected():
            wlan = connect_wifi_with_indicator(SSID, PASSWORD, CONFIG)
        else:
            print("socket failure")
            # put orange to indicate socket error but still connected to Wi-Fi
            pycom.rgbled(0xffa500)
            time.sleep(SENSOR_DELAY)
            # set back to green to indicate that we're still connected to Wi-Fi
            pycom.rgbled(0x00ff00)
    else:
        time.sleep(SENSOR_DELAY)
