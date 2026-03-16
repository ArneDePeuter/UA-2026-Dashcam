# UAntwerpen Wi‑Fi Setup (wpa_supplicant)

## 1. Create the configuration file

Run:

```bash
sudo nano /etc/wpa_supplicant/uantwerpen.conf
```

Paste:

```conf
ctrl_interface=/run/wpa_supplicant
update_config=1

network={
    ssid="UAntwerpen"
    key_mgmt=WPA-EAP
    eap=PEAP
    identity="s0212849"
    anonymous_identity="ad\s0212849"
    password="YOUR_PASSWORD"
    phase2="auth=MSCHAPV2"
    ca_cert="/etc/ssl/certs/ca-certificates.crt"
    domain_suffix_match="uantwerpen.be"
    ieee80211w=0
}
```

Replace `YOUR_PASSWORD` with your real password.
Replace the `s...` stuff with your student number.

---

## 2. Start Wi‑Fi

```bash
sudo ip link set wlan0 up
sudo wpa_supplicant -B -i wlan0 -c /etc/wpa_supplicant/uantwerpen.conf
```

---

## 3. Check connection

```bash
sudo wpa_cli -i wlan0 status
```

Expected output:

```
wpa_state=COMPLETED
ssid=UAntwerpen
```

---

## 4. Obtain an IP address

```bash
sudo dhclient wlan0
```

---

## Quick start (after config already exists)

```bash
sudo ip link set wlan0 up
sudo wpa_supplicant -B -i wlan0 -c /etc/wpa_supplicant/uantwerpen.conf
sudo dhclient wlan0
```

---

## Reset Wi‑Fi if something gets stuck

```bash
sudo killall wpa_supplicant
sudo rm -f /run/wpa_supplicant/wlan0
```
