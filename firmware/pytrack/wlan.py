from network import WLAN
import time

def connect_wifi(ssid, password, config, retries=5, timeout_s=10):
    for attempt in range(retries):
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

        print("attempt", attempt + 1, "failed")

        try:
            wlan.disconnect()
        except:
            pass
        try:
            wlan.deinit()
        except:
            pass

        time.sleep(1)

    raise RuntimeError("WiFi connection failed")
