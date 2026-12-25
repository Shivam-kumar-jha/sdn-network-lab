# SDN Port Scan Blocker

[![CI](https://github.com/Shivam-kumar-jha/sdn-network-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/Shivam-kumar-jha/sdn-network-lab/actions/workflows/ci.yml)

A software-defined network that notices a port scan and disconnects the host doing it. Built with Mininet, Open vSwitch and an OpenFlow 1.3 controller in Python ([os-ken](https://github.com/openstack/os-ken)).

```
h1 ── s1 ── s2 ── s3 ── h3
            │
            h2
```

## What happens

h3 scans 100 ports on h1. It gets 14 answers, and then its switch port is shut.

```
PASS every host reaches every other host
PASS ordinary use is not blocked (h2 opens 10 pages)
     h2 opened pages on 20 servers and got 20 of them
PASS many servers are not a scan either
     h3 scanned 100 ports on h1 and got 14 answers
PASS the scan starts, then is stopped
PASS the controller logged the block
PASS h3 is cut off
PASS h2 still works
PASS h3 is let back in when the block ends
```

## How it works

1. A switch with no rule for a packet asks the controller.
2. The controller installs one rule per TCP connection, so it sees every new connection.
3. It counts how many different ports each host has tried on the same machine in the last 10 seconds.
4. At 15, it drops everything from the switch port that host is plugged into, for 60 seconds.

Blocking the port and not the address means a host cannot get around the block by changing its address.

## Run it

You need Linux and root. On a Mac, use a Linux virtual machine.

```bash
sudo apt install mininet openvswitch-switch ethtool curl python3-venv
/usr/bin/python3 -m venv --system-site-packages .venv
.venv/bin/pip install os-ken==5.0.0
sudo .venv/bin/python lab.py          # run the checks
sudo .venv/bin/python lab.py --cli    # explore it yourself
```

## Known limits

- A scan slower than 15 ports in 10 seconds is not noticed.
- Only TCP is counted, so a UDP scan is not noticed.
- Trying one port on many machines is not noticed. To this controller it looks the same as opening many websites.
- A host that changes its hardware address for every packet is not noticed, because each address is counted on its own.
- One rule per connection costs memory and time. It suits a lab, not a busy network.

## What went wrong in the second version

It counted every new pair of machine and port, no matter which machine. So opening pages on 15 different servers looked like a scan, and an ordinary user was cut off. No test had tried it. Now one does, and ports are counted for each machine separately.

## What went wrong in the first version

The first version joined the three switches in a ring. I ran it again and measured it: every ping failed, and a host that was doing nothing received 12,727 packets in 5 seconds.

A switch sends a broadcast out of every other port. In a ring, that broadcast comes back and is sent again, forever. Real networks use Spanning Tree to turn off the extra link. This version has no ring.
