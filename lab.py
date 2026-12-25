"""
Build the network, attack it, and check what the controller does. Needs root.

    sudo .venv/bin/python lab.py           run the checks
    sudo .venv/bin/python lab.py --cli     open a Mininet prompt instead

    h1 -- s1 -- s2 -- s3 -- h3
                |
                h2
"""

import os
import re
import subprocess
import sys
import time
from pathlib import Path

from mininet.cli import CLI
from mininet.net import Mininet
from mininet.node import OVSSwitch, RemoteController
from mininet.topo import Topo

HERE = Path(__file__).resolve().parent
LOG = HERE / "controller.log"
BLOCK_SECONDS = 8   # short, so the test can also check that the block ends

# Tries TCP ports 1-100 and prints how many of them answered, open or closed.
SCAN = ("import socket,sys\nn=0\nfor port in range(1,101):\n s=socket.socket(); s.settimeout(0.05)\n"
        " try: s.connect((sys.argv[1],port)); n+=1\n except ConnectionRefusedError: n+=1\n except OSError: pass\n"
        " s.close()\nprint(n)")


class Line(Topo):
    def build(self):
        switches = [self.addSwitch(f"s{i}") for i in (1, 2, 3)]
        for i, s in enumerate(switches, 1):
            self.addLink(self.addHost(f"h{i}", ip=f"10.0.0.{i}/24"), s)
        self.addLink(switches[0], switches[1])
        self.addLink(switches[1], switches[2])


class Switch(OVSSwitch):
    """Open vSwitch in user space, so the lab does not need a kernel module."""

    def __init__(self, name, **kw):
        super().__init__(name, datapath="user", protocols="OpenFlow13", **kw)


def reaches(host, target):
    return " 0% packet loss" in host.cmd(f"ping -c2 -i0.3 -W1 {target.IP()}")


def page(host, address):
    return host.cmd(f"curl -s --noproxy '*' -o /dev/null -m 3 -w '%{{http_code}}' http://{address}:8000/").strip()


def scan(host, target):
    return int(re.findall(r"\d+", host.cmd(f"python3 -c '{SCAN}' {target.IP()}"))[-1])


def checks(net):
    h1, h2, h3 = net["h1"], net["h2"], net["h3"]
    for h in net.hosts:
        # Linux leaves TCP checksums for the network card to fill in. There is no real
        # card here, so without this the packets arrive with bad checksums and are dropped.
        h.cmd(f"ethtool -K {h.name}-eth0 tx off")
    h1.cmd("cd /tmp && python3 -m http.server 8000 >/dev/null 2>&1 &")
    time.sleep(1)

    yield "every host reaches every other host", net.pingAll(timeout=2) == 0
    yield "ordinary use is not blocked (h2 opens 10 pages)", [page(h2, h1.IP()) for _ in range(10)] == ["200"] * 10

    servers = [f"10.0.0.{n}" for n in range(101, 121)]
    h1.cmd("; ".join(f"ip address add {address}/24 dev h1-eth0" for address in servers))
    opened = [page(h2, address) for address in servers].count("200")
    print(f"     h2 opened pages on 20 servers and got {opened} of them")
    yield "many servers are not a scan either", opened == 20

    answered = scan(h3, h1)
    print(f"     h3 scanned 100 ports on h1 and got {answered} answers")
    yield "the scan starts, then is stopped", 0 < answered < 15
    yield "the controller logged the block", "BLOCKED" in LOG.read_text()
    yield "h3 is cut off", not reaches(h3, h1)
    yield "h2 still works", page(h2, h1.IP()) == "200"

    time.sleep(BLOCK_SECONDS)
    yield "h3 is let back in when the block ends", reaches(h3, h1)


def main():
    with open(LOG, "w") as log:
        controller = subprocess.Popen([sys.executable, str(HERE / "controller.py")], stdout=log, stderr=log,
                                      env={**os.environ, "BLOCK_SECONDS": str(BLOCK_SECONDS)})
    net = Mininet(topo=Line(), switch=Switch, controller=None, autoSetMacs=True)
    failed = 0
    try:
        time.sleep(3)
        net.addController("c0", controller=RemoteController, ip="127.0.0.1", port=6653)
        net.start()
        net.waitConnected(timeout=15)
        if "--cli" in sys.argv:
            CLI(net)
            return 0
        for name, ok in checks(net):
            print(f"{'PASS' if ok else 'FAIL'} {name}", flush=True)
            failed += not ok
    finally:
        net.stop()
        controller.terminate()
    if failed:
        print(f"{failed} failed. What the controller said:\n{LOG.read_text()}")
    else:
        print("All checks passed.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
