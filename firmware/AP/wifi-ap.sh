#!/bin/bash
set -e

AP_IF="wlx14ebb685d14f"
UP_IF="wlo1"
AP_IP="10.42.0.1/24"
BASE_DIR="$(cd "$(dirname "$0")" && pwd)"
HOSTAPD_CONF="$BASE_DIR/hostapd.conf"
DNSMASQ_CONF="$BASE_DIR/dnsmasq.conf"
HOSTAPD_PID="/tmp/hostapd.pid"
DNSMASQ_PID="/tmp/dnsmasq.pid"

start_ap() {
    echo "[+] Starting AP..."

    if [[ ! -f "$HOSTAPD_CONF" ]]; then
        echo "[!] Missing $HOSTAPD_CONF"
        exit 1
    fi

    if [[ ! -f "$DNSMASQ_CONF" ]]; then
        echo "[!] Missing $DNSMASQ_CONF"
        exit 1
    fi

    # Stop any system dnsmasq to avoid port conflicts
    systemctl stop dnsmasq 2>/dev/null || true

    # Kill any leftover hostapd/dnsmasq from a previous run
    [[ -f "$HOSTAPD_PID" ]] && kill "$(cat "$HOSTAPD_PID")" 2>/dev/null || killall hostapd 2>/dev/null || true
    [[ -f "$DNSMASQ_PID" ]] && kill "$(cat "$DNSMASQ_PID")" 2>/dev/null || killall dnsmasq 2>/dev/null || true
    rm -f "$HOSTAPD_PID" "$DNSMASQ_PID"

    # Stop NetworkManager control of AP interface and let it settle
    nmcli device set "$AP_IF" managed no 2>/dev/null || true
    sleep 1

    # Bring interface DOWN so hostapd can configure nl80211 driver mode
    ip link set "$AP_IF" down
    ip addr flush dev "$AP_IF"

    # Enable IPv4 forwarding
    sysctl -w net.ipv4.ip_forward=1

    # Add NAT rules only if missing
    iptables -t nat -C POSTROUTING -o "$UP_IF" -j MASQUERADE 2>/dev/null || \
        iptables -t nat -A POSTROUTING -o "$UP_IF" -j MASQUERADE

    iptables -C FORWARD -i "$AP_IF" -o "$UP_IF" -j ACCEPT 2>/dev/null || \
        iptables -A FORWARD -i "$AP_IF" -o "$UP_IF" -j ACCEPT

    iptables -C FORWARD -i "$UP_IF" -o "$AP_IF" -m state --state RELATED,ESTABLISHED -j ACCEPT 2>/dev/null || \
        iptables -A FORWARD -i "$UP_IF" -o "$AP_IF" -m state --state RELATED,ESTABLISHED -j ACCEPT

    # Start hostapd first — it configures AP mode and brings the interface up
    hostapd "$HOSTAPD_CONF" >/tmp/hostapd.log 2>&1 &
    echo $! > "$HOSTAPD_PID"

    # Wait for hostapd to bring the interface up, then assign IP
    for i in $(seq 1 10); do
        sleep 1
        if ip link show "$AP_IF" | grep -q "UP"; then
            break
        fi
        if [[ $i -eq 10 ]]; then
            echo "[!] hostapd failed to bring up $AP_IF — check /tmp/hostapd.log"
            exit 1
        fi
    done
    ip addr add "$AP_IP" dev "$AP_IF" 2>/dev/null || true

    # Start dnsmasq after IP is assigned
    dnsmasq -C "$DNSMASQ_CONF" >/tmp/dnsmasq.log 2>&1 &
    echo $! > "$DNSMASQ_PID"

    echo "[+] AP started"
    echo "    SSID via $AP_IF"
    echo "    Gateway/DHCP: ${AP_IP%/*}"
}

stop_ap() {
    echo "[-] Stopping AP..."

    # Stop hostapd
    if [[ -f "$HOSTAPD_PID" ]]; then
        kill "$(cat "$HOSTAPD_PID")" 2>/dev/null || true
        rm -f "$HOSTAPD_PID"
    else
        killall hostapd 2>/dev/null || true
    fi

    # Stop dnsmasq
    if [[ -f "$DNSMASQ_PID" ]]; then
        kill "$(cat "$DNSMASQ_PID")" 2>/dev/null || true
        rm -f "$DNSMASQ_PID"
    else
        killall dnsmasq 2>/dev/null || true
    fi

    # Remove NAT rules
    iptables -t nat -D POSTROUTING -o "$UP_IF" -j MASQUERADE 2>/dev/null || true
    iptables -D FORWARD -i "$AP_IF" -o "$UP_IF" -j ACCEPT 2>/dev/null || true
    iptables -D FORWARD -i "$UP_IF" -o "$AP_IF" -m state --state RELATED,ESTABLISHED -j ACCEPT 2>/dev/null || true

    # Disable forwarding
    sysctl -w net.ipv4.ip_forward=0

    # Reset AP interface
    ip addr flush dev "$AP_IF"
    ip link set "$AP_IF" down

    # Give control back to NetworkManager
    nmcli device set "$AP_IF" managed yes 2>/dev/null || true

    echo "[-] AP stopped"
}

status_ap() {
    echo "[*] Interface:"
    ip -br addr show "$AP_IF" || true
    echo

    echo "[*] hostapd:"
    if [[ -f "$HOSTAPD_PID" ]] && kill -0 "$(cat "$HOSTAPD_PID")" 2>/dev/null; then
        echo "running (pid $(cat "$HOSTAPD_PID"))"
    else
        echo "not running"
    fi

    echo "[*] dnsmasq:"
    if [[ -f "$DNSMASQ_PID" ]] && kill -0 "$(cat "$DNSMASQ_PID")" 2>/dev/null; then
        echo "running (pid $(cat "$DNSMASQ_PID"))"
    else
        echo "not running"
    fi
}

case "${1:-}" in
    start)
        start_ap
        ;;
    stop)
        stop_ap
        ;;
    restart)
        stop_ap
        sleep 1
        start_ap
        ;;
    status)
        status_ap
        ;;
    *)
        echo "Usage: $0 {start|stop|restart|status}"
        exit 1
        ;;
esac