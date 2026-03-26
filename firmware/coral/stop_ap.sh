#!/bin/bash
set -e

IFACE="wlan0"

echo "[1] Stopping AP services..."
sudo systemctl stop hostapd
sudo systemctl stop dnsmasq

echo "[2] Releasing interface..."
sudo ip addr flush dev $IFACE
sudo ip link set $IFACE down
sudo ip link set $IFACE up

echo "[3] Restarting NetworkManager..."
sudo systemctl start NetworkManager
sudo systemctl start wpa_supplicant

echo "[4] Letting NM manage interface..."
sudo nmcli device set $IFACE managed yes

echo "[DONE] Interface should be back under NetworkManager control"