import time
import pycom
from wlan import connect_wifi
from data_handler import SocketDataHandler
from pycoproc_2 import Pycoproc
from LIS2HH12 import LIS2HH12
from machine import RTC

pycom.heartbeat(False)

SSID = 'coral-ap'
PASSWORD = 'strongpass123'
CONFIG = ('192.168.4.2', '255.255.255.0', '192.168.4.1', '192.168.4.1')
CORAL_IP = '192.168.4.1'
PORT = 9000
SENSOR_DELAY = 0.2

def connect_wifi_with_indicator(ssid, password, config):
    # set color to red to indicate that we're not connected to Wi-Fi yet
    pycom.rgbled(0xff0000)
    wlan = connect_wifi(ssid, password, config)
    # set color to green to indicate that we're connected to Wi-Fi
    pycom.rgbled(0x00ff00)
    return wlan

def sync_time():
    print("Synchronizing time with NTP server...")
    # put blue to indicate that we're synchronizing time
    pycom.rgbled(0x0000ff)
    rtc = RTC()
    rtc.ntp_sync(CORAL_IP)
    while not rtc.synced():
        time.sleep(1)
    # set back to green to indicate that we're connected to Wi-Fi and time is synchronized
    pycom.rgbled(0x00ff00)
    print("Time synchronized:", rtc.now())
    return rtc

def utc_iso(rtc):
    t = rtc.now()
    ms = t[6] // 1000
    return "%04d-%02d-%02dT%02d:%02d:%02d.%03dZ" % (
        t[0], t[1], t[2],
        t[3], t[4], t[5],
        ms
    )

wlan = connect_wifi_with_indicator(SSID, PASSWORD, CONFIG)

rtc = sync_time()

py = Pycoproc()
acc = LIS2HH12(py)

data_handler = SocketDataHandler(CORAL_IP, PORT)
socket_connected = True

while True:
    now = utc_iso(rtc)
    ax, ay, az = acc.acceleration()
    sent = data_handler.handle({
        'ts': now,
        'type': 'acceleration',
        'data': {'ax': ax, 'ay': ay, 'az': az}
    })

    if not sent:
        if not wlan.isconnected():
            wlan = connect_wifi_with_indicator(SSID, PASSWORD, CONFIG)
        elif socket_connected:
            socket_connected = False
            pycom.rgbled(0xffa500)
            print("socket failure")
    elif not socket_connected:
        socket_connected = True
        print("socket reconnected")
        pycom.rgbled(0x00ff00)

    time.sleep(SENSOR_DELAY)
