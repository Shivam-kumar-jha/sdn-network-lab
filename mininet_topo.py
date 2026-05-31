#!/usr/bin/env python3
'''
mininet_topo.py — SDN Lab Network Topology
==========================================
Creates a 3-switch mesh topology with 3 hosts for SDN learning.

Topology:
  H1 (10.0.1.1) -- S1 -- S2 -- H2 (10.0.1.2)
                    \\   /
                     S3
                     |
                 H3 (10.0.2.1)

Prerequisites:
  sudo apt-get install -y mininet
  pip3 install ryu

Usage:
  # Terminal 1: start Ryu controller
  ryu-manager --ofp-tcp-listen-port 6633 simple_controller.py

  # Terminal 2: start this topology
  sudo python3 mininet_topo.py
'''

from mininet.net import Mininet
from mininet.node import OVSSwitch, RemoteController
from mininet.link import TCLink
from mininet.topo import Topo
from mininet.cli import CLI
from mininet.util import dumpNodeConnections
from mininet.log import setLogLevel


class SDNTopo(Topo):
    '''
    3-switch mesh topology.

    Switches S1, S2, S3 form a triangle (each pair connected).
    Each switch has one host:
      S1 - H1  (10.0.1.1/24)
      S2 - H2  (10.0.1.2/24)
      S3 - H3  (10.0.2.1/24)
    '''

    def build(self):
        # ── Switches ──────────────────────────────────────────────────────
        s1 = self.addSwitch('s1', cls=OVSSwitch, protocols='OpenFlow13')
        s2 = self.addSwitch('s2', cls=OVSSwitch, protocols='OpenFlow13')
        s3 = self.addSwitch('s3', cls=OVSSwitch, protocols='OpenFlow13')

        # ── Hosts ─────────────────────────────────────────────────────────
        h1 = self.addHost('h1', ip='10.0.1.1/24', defaultRoute='via 10.0.1.254')
        h2 = self.addHost('h2', ip='10.0.1.2/24', defaultRoute='via 10.0.1.254')
        h3 = self.addHost('h3', ip='10.0.2.1/24', defaultRoute='via 10.0.2.254')

        # ── Host-to-switch links ───────────────────────────────────────────
        self.addLink(h1, s1, bw=100)
        self.addLink(h2, s2, bw=100)
        self.addLink(h3, s3, bw=100)

        # ── Switch-to-switch links (mesh) ──────────────────────────────────
        self.addLink(s1, s2, bw=1000)
        self.addLink(s2, s3, bw=1000)
        self.addLink(s3, s1, bw=1000)


def main():
    setLogLevel('info')

    topo = SDNTopo()
    net = Mininet(
        topo=topo,
        controller=None,   # controller added separately below
        link=TCLink,
        switch=OVSSwitch,
    )

    # Connect to external Ryu controller
    c0 = net.addController(
        'c0',
        controller=RemoteController,
        ip='127.0.0.1',
        port=6633,
    )

    print('[+] Starting Mininet network...')
    net.start()

    print('[+] Network topology:')
    dumpNodeConnections(net.hosts + net.switches)

    print('[+] Testing connectivity (pingAll)...')
    net.pingAll()

    print('')
    print('[+] Mininet CLI ready. Try:')
    print('      h1 ping -c 3 h2')
    print('      h1 ping -c 3 h3')
    print('      pingall')
    print('      h1 iperf h2          (bandwidth test)')
    print('      exit                  (shut down)')
    print('')

    CLI(net)

    print('[*] Shutting down Mininet...')
    net.stop()


if __name__ == '__main__':
    main()
