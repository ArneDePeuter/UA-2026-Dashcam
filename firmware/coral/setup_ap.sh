#!/bin/bash

set -e

IFACE="wlan0"
IP="192.168.4.1/24"

echo "[1] Stopping conflicting services..."
sudo systemctl stop wpa_supplicant || true
sudo systemctl stop NetworkManager || true

echo "[2] Resetting interface..."
sudo ip link set $IFACE down
sudo ip addr flush dev $IFACE
sudo ip link set $IFACE up

echo "[3] Assigning static IP..."
sudo ip addr add $IP dev $IFACE

echo "[4] Restarting services..."
sudo systemctl restart hostapd
sudo systemctl restart dnsmasq

echo "[5] Status:"
ip addr show $IFACE
sudo systemctl status hostapd --no-pager -l | grep -E "AP-ENABLED|ssid" || true

echo "[DONE] AP should be up (SSID: coral-ap)"
