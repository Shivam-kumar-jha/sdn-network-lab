#!/bin/bash
# ─────────────────────────────────────────────────────────────────────────────
# setup.sh — Install Mininet + Ryu + Wireshark
# Run once on a fresh Kali / Ubuntu / Debian machine.
# ─────────────────────────────────────────────────────────────────────────────

set -euo pipefail

echo "[*] Updating package lists..."
sudo apt-get update -qq

echo "[*] Installing Mininet + Open vSwitch..."
sudo apt-get install -y mininet openvswitch-switch openvswitch-common

echo "[*] Installing Ryu SDN framework..."
pip3 install ryu --break-system-packages 2>/dev/null \
    || pip3 install ryu

echo "[*] Installing Wireshark + tshark (for traffic capture)..."
sudo apt-get install -y wireshark tshark
# Allow non-root capture (optional):
# sudo dpkg-reconfigure wireshark-common   # choose "Yes"
# sudo usermod -aG wireshark "$USER"

echo "[*] Verifying Open vSwitch..."
sudo systemctl start openvswitch-switch
sudo ovs-vsctl show

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "[+] Installation complete."
echo ""
echo "  To run the lab:"
echo ""
echo "  Terminal 1 — start Ryu controller:"
echo "    ryu-manager --ofp-tcp-listen-port 6633 simple_controller.py"
echo ""
echo "  Terminal 2 — start Mininet topology:"
echo "    sudo python3 mininet_topo.py"
echo ""
echo "  In Mininet CLI:"
echo "    mininet> h1 ping h2"
echo "    mininet> pingall"
echo "    mininet> exit"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
