from network import WLAN
import time
from led import Led


class Wifi:
    def __init__(self, ssid, password, wifi_config):
        self.ssid = ssid
        self.password = password
        self.wifi_config = wifi_config
        self.wlan = None

    def connect(self):
        Led.set(Led.RED)
        self.wlan = self.connect_wifi()
        Led.set(Led.GREEN)
        return self.wlan

    def ensure_connected(self):
        if self.wlan is None or not self.wlan.isconnected():
            print("WiFi disconnected, reconnecting...")
            return self.connect()
        return self.wlan

    def connect_wifi(self):
        while True:
            ssid = self.ssid
            password = self.password
            config = self.wifi_config
            timeout_s = 10

            wlan = WLAN(mode=WLAN.STA)

            try:
                wlan.disconnect()
            except:
                pass

            time.sleep(0.5)

            try:
                nets = wlan.scan()
                seen = False
                for net in nets:
                    name = net.ssid.decode() if isinstance(net.ssid, bytes) else net.ssid
                    if name == ssid:
                        seen = True
                        break
                print("SSID visible:", seen)
            except Exception as e:
                print("scan failed:", e)

            wlan.ifconfig(config=config)
            time.sleep(0.2)
            wlan.connect(ssid, auth=(WLAN.WPA2, password))

            t0 = time.time()
            while time.time() - t0 < timeout_s:
                if wlan.isconnected():
                    print("WiFi connected:", wlan.ifconfig())
                    return wlan
                time.sleep(0.2)

            try:
                wlan.disconnect()
            except:
                pass
            try:
                wlan.deinit()
            except:
                pass

            time.sleep(1)
