# Troubleshooting

## Controller port already in use

```
Error: [Errno 98] Address already in use (port 6633)
```

Fix:
```bash
sudo lsof -i :6633       # find PID using the port
sudo kill -9 <PID>
ryu-manager --ofp-tcp-listen-port 6633 simple_controller.py
```

---

## Switch doesn't connect to controller

Symptoms: `pingAll` fails; controller shows no "Switch X connected" messages.

Fix:
```bash
# Verify OVS is running
sudo systemctl status openvswitch-switch
sudo systemctl start  openvswitch-switch

# Check the switches are pointing to the controller
sudo ovs-vsctl show   # look for "is_connected: true"

# If not connected, set manually:
sudo ovs-vsctl set-controller s1 tcp:127.0.0.1:6633
sudo ovs-vsctl set-controller s2 tcp:127.0.0.1:6633
sudo ovs-vsctl set-controller s3 tcp:127.0.0.1:6633
```

---

## Mininet cleanup after crash

If Mininet didn't shut down cleanly:
```bash
sudo mn --clean          # removes all virtual interfaces and bridges
sudo systemctl restart openvswitch-switch
```

---

## h1 ping h2 fails (hosts on same subnet)

H1 (10.0.1.1) and H2 (10.0.1.2) are on the same /24 subnet, so no routing is needed.
If ping fails:

1. Confirm the controller is running and switches are connected (see above)
2. Check `pingAll` output — partial failures show which links are broken
3. Inspect controller logs for FLOW events
4. Try `h1 arping h2` to test ARP separately

---

## h1 ping h3 fails (hosts on different subnets)

H3 is on 10.0.2.0/24. The simple_controller only does L2 switching — it doesn't
route between subnets. This is expected.

To enable L3 routing: extend `simple_controller.py` to handle IP packets and
install L3 forwarding rules (or add a router host).

---

## Ryu import errors

```bash
pip3 install ryu --break-system-packages
# If still failing:
pip3 install ryu==4.34
```

Note: Ryu may have compatibility issues with Python 3.12+. Use Python 3.10 if needed.

---

## Wireshark shows no OpenFlow traffic

- OpenFlow uses port 6633. Add this dissector manually if needed:
  Analyze → Decode As → TCP port 6633 → openflow_v4
- Capture on `lo` (loopback) since controller and Mininet run on the same host.
