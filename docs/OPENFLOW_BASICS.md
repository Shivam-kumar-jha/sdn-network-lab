# OpenFlow Protocol Basics

## What is OpenFlow?

OpenFlow separates the **control plane** (decisions: where does traffic go?) from the
**data plane** (execution: physically forward the packet). Switches become "dumb"
forwarding devices; a remote controller holds all the intelligence.

```
┌──────────────────────┐      OpenFlow (TCP 6633)      ┌───────────────────┐
│   Ryu Controller     │ ─────────────────────────────> │  OVS Switch       │
│  (Control Plane)     │ <───────────────────────────── │  (Data Plane)     │
│  simple_controller.py│      PACKET_IN / FLOW_MOD      │  Flow Table       │
└──────────────────────┘                                └───────────────────┘
```

---

## Core Message Types

### PACKET_IN  (Switch → Controller)
Sent when a packet arrives at a switch and **no flow rule matches**.

Key fields:
- `datapath` — which switch sent it
- `in_port` — which port the packet arrived on
- `data` — the raw packet bytes

### FLOW_MOD  (Controller → Switch)
Instructs the switch to **add, modify, or delete** a flow rule.

Key fields:
- `match` — which packets this rule applies to (src MAC, dst MAC, in_port, ...)
- `actions` — what to do (output to port, flood, drop)
- `priority` — higher wins when multiple rules match
- `idle_timeout` — delete rule after N seconds of inactivity (0 = permanent)

### PACKET_OUT  (Controller → Switch)
Tells the switch to **send a specific packet out a port** immediately (bypassing the
flow table). Used to forward the packet that triggered PACKET_IN.

---

## Flow Table

A switch's flow table is a list of (match, action, priority) triples:

| Priority | Match | Action |
|----------|-------|--------|
| 1 | eth_src=H1, eth_dst=H2 | output port 2 |
| 1 | eth_src=H2, eth_dst=H1 | output port 1 |
| 0 | *(table-miss)* | send to controller |

Rules are checked **highest priority first**. The table-miss rule (priority 0) catches
everything that doesn't match a specific rule.

---

## OpenFlow Versions

| Version | Notes |
|---------|-------|
| 1.0 | Original; single flow table |
| 1.3 | Most widely used; multiple tables, meters, groups |
| 1.5 | Latest standard; egress tables |

This lab uses **OpenFlow 1.3** (`protocols='OpenFlow13'` in the topology script).

---

## Why SDN Matters for Security Research

- **Programmatic visibility** — query any switch for real-time flow statistics
- **Dynamic policy** — block / reroute suspicious flows in milliseconds
- **Centralised control** — anomaly detection logic lives in one Python process
- **Research platform** — Guleria's flow-based IDS work relies on this stack
