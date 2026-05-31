# SDN Network Lab

## Overview
Hands-on Software-Defined Networking lab using **Mininet** + **Ryu**.
Builds a 3-switch mesh topology controlled by a Python Ryu application that
implements MAC learning and OpenFlow-based packet forwarding.

**Stack:** Mininet · Open vSwitch (OVS) · Ryu SDN Controller · OpenFlow 1.3

---

## Quick Start

**Terminal 1 — Start Ryu controller:**
```bash
ryu-manager --ofp-tcp-listen-port 6633 simple_controller.py
```

Expected output:
```
loading app simple_controller.py of SimpleSwitch
[+] Switch 1 connected
[+] Switch 2 connected
[+] Switch 3 connected
```

**Terminal 2 — Start Mininet topology:**
```bash
sudo python3 mininet_topo.py
```

Expected output:
```
[+] Starting Mininet network...
[+] Network topology:
h1-eth0 <-> s1-eth1
h2-eth0 <-> s2-eth1
h3-eth0 <-> s3-eth1
s1-eth2 <-> s2-eth2
s2-eth3 <-> s3-eth3
s3-eth4 <-> s1-eth4
mininet>
```

**In Mininet CLI — Test connectivity:**
```bash
mininet> h1 ping -c 3 h2
mininet> pingall
```

---

## Network Topology

```
H1 (10.0.1.1)
|
S1 ─────── S2 ─────── H2 (10.0.1.2)
 \         /
  \       /
   S3
   |
H3 (10.0.2.1)
```

Each switch (S1, S2, S3) connects to the Ryu controller on TCP port 6633.
Hosts H1 and H2 share subnet 10.0.1.0/24; H3 is on 10.0.2.0/24.

---

## How It Works

### Ryu Controller Logic (simple_controller.py)

```
1. Switch connects   → Controller installs "table-miss" flow:
                        unknown packets → send to controller

2. H1 sends packet   → S1 has no matching flow → PACKET_IN to controller

3. Controller learns → "H1's MAC (aa:bb:cc:01) is on S1 port 1"

4. Controller decides → dst MAC known? → forward to specific port
                        dst MAC unknown? → flood all ports

5. Controller installs flow rule on switch:
   "eth_src=H1, eth_dst=H2 → output port 2"
   Future H1→H2 packets bypass the controller entirely.
```

### First Packet Walk-Through (ARP)

```
H1 sends ARP: "Who has 10.0.1.2?"

S1 has no rule → PACKET_IN to controller
Controller: learn H1's MAC on S1:port1, dst=broadcast → flood
S1 floods to S2 and S3

H2 receives ARP → replies with its MAC
S2 has no rule → PACKET_IN to controller
Controller: learn H2's MAC on S2:port1, src=H1 on S2:port2

Next H1→H2 packet:
S1 already has a flow rule → forwards directly, no controller involved
```

---

## Exercises

### Exercise 1: Watch MAC learning in real time
```bash
# Terminal 1: run controller
# Terminal 2: run mininet
mininet> h1 ping -c 1 h2

# Observe controller output:
# [FLOW] aa:bb:cc:01 -> aa:bb:cc:02 via port 2  (on switch 1)
```

### Exercise 2: Capture OpenFlow messages in Wireshark
```bash
# In a third terminal
sudo wireshark &
# Capture on the loopback (lo) interface
# Filter: openflow_v4
# You'll see PACKET_IN and FLOW_MOD messages in real time
```

See [examples/traffic_capture.md](examples/traffic_capture.md) for a full walkthrough.

### Exercise 3: Block a specific host (modify the controller)
```python
# In simple_controller.py, inside packet_in_handler, add:
BLOCKED_MACS = {'aa:bb:cc:dd:ee:99'}   # replace with actual MAC
if src in BLOCKED_MACS or dst in BLOCKED_MACS:
    return   # drop silently
```
This teaches how SDN enables programmatic, policy-based forwarding.

---

## Key Concepts

| Term | Meaning |
|------|---------|
| **OpenFlow** | Protocol between switches (data plane) and controller (control plane) |
| **PACKET_IN** | Switch message: "I received a packet I don't have a rule for" |
| **FLOW_MOD** | Controller message: "Add/delete this forwarding rule to your table" |
| **Flow rule** | Match fields (src MAC, dst MAC, port...) + action (output port, drop, flood) |
| **Table-miss** | Lowest-priority flow: handles any packet not matched by a specific rule |
| **MAC learning** | Controller builds a {MAC → port} table per switch by observing traffic |

---

## Next Steps (Advanced)

- **QoS / rate limiting** — add meter tables to limit bandwidth per flow
- **DDoS detection** — request flow stats (`OFPFlowStatsRequest`) and alert on anomalies
- **Load balancing** — split flows across parallel paths (ECMP)
- **Network monitoring** — poll per-port byte/packet counters for traffic analysis
- **Flow-based anomaly detection** — the direct extension into Guleria's research area

---

## File Structure

```
sdn-network-lab/
├── README.md
├── mininet_topo.py          <- Mininet 3-switch mesh topology
├── simple_controller.py     <- Ryu L2 learning switch controller
├── setup.sh                 <- Install Mininet + Ryu + Wireshark
├── docs/
│   ├── OPENFLOW_BASICS.md   <- OpenFlow protocol primer
│   └── TROUBLESHOOTING.md   <- Common errors and fixes
└── examples/
    ├── traffic_capture.md   <- Wireshark walkthrough
    └── controller_logs.txt  <- Sample controller output
```

---

## Why This Matters for the Internship

The SDN / flow analysis domain is central to Guleria's research. This lab:

- Shows you understand the **network layer** (not just host-based detection)
- Demonstrates practical **SDN implementation** — the same stack used in research
- Proves you can **learn new tools quickly** (built in one week)
- Creates a working **GitHub artifact** you can walk through in the first meeting

> "Sir, I set up a basic Mininet topology this week with a Ryu controller to
> understand SDN concepts before the internship. I'd like to extend it toward
> flow-based anomaly detection — which is exactly what your research covers."

---

**Status:** Working SDN lab, ready for Guleria meeting.
