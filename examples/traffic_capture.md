# Capturing OpenFlow Traffic with Wireshark

## Setup

1. Start the lab (controller in Terminal 1, Mininet in Terminal 2)
2. Open Wireshark: `sudo wireshark &`
3. Select capture interface: **lo** (loopback — controller and Mininet on same host)
4. Apply display filter: `openflow_v4`

---

## What You'll See

### PACKET_IN (Switch → Controller)
When `h1 ping -c 1 h2` is run, the first packet generates a PACKET_IN:

```
Frame: OpenFlow 1.3 PACKET_IN
  Type: OFPT_PACKET_IN (10)
  Buffer ID: 0x00000001
  In Port: 1
  Reason: No matching flow (0)
  Data: [raw Ethernet frame — ARP or ICMP]
```

### FLOW_MOD (Controller → Switch)
The controller responds with a FLOW_MOD to install a forwarding rule:

```
Frame: OpenFlow 1.3 FLOW_MOD
  Type: OFPT_FLOW_MOD (14)
  Command: OFPFC_ADD (0)
  Priority: 1
  Match: eth_src=aa:bb:cc:01, eth_dst=aa:bb:cc:02, in_port=1
  Instructions:
    Apply Actions: Output port 2
  Idle Timeout: 60
```

### PACKET_OUT (Controller → Switch)
The controller also sends the buffered packet out immediately:

```
Frame: OpenFlow 1.3 PACKET_OUT
  Type: OFPT_PACKET_OUT (13)
  Buffer ID: 0x00000001
  In Port: 1
  Actions: Output port 2
```

---

## After the First Ping

Subsequent pings between H1 and H2 will NOT generate PACKET_IN messages.
The switch now has a flow rule and handles the traffic without consulting the controller.
This demonstrates the efficiency of the SDN flow-rule model.

---

## Key Insight for Internship

The flow statistics available from these rules are exactly what Guleria's research
uses for anomaly detection. Each flow rule accumulates byte/packet counters that can
be polled to detect:
- Unusual traffic volumes (DDoS indicators)
- Unexpected flow patterns (lateral movement)
- Novel flow features (entropy-based detection — PUF paper)
