"""
A learning switch that cuts off a host when it scans ports. OpenFlow 1.3, os-ken.

Every new TCP connection reaches the controller, because the rules it installs match one
connection each. That lets it count how many different ports a host tries on one other
machine. A host that tries SCAN_PORTS of them within SCAN_WINDOW seconds is dropped at its
own switch port for BLOCK_SECONDS, and everyone else keeps working.
"""

import os
import sys
import time
from collections import defaultdict

from os_ken import cfg
from os_ken.base import app_manager
from os_ken.controller import ofp_event
from os_ken.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER, set_ev_cls
from os_ken.lib.packet import ethernet, ether_types, ipv4, packet, tcp
from os_ken.ofproto import ofproto_v1_3

SCAN_PORTS = 15
SCAN_WINDOW = 10
BLOCK_SECONDS = int(os.environ.get("BLOCK_SECONDS", 60))


class ScanGuard(app_manager.OSKenApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.port_of = defaultdict(dict)   # switch -> {MAC address: port it was seen on}
        self.tried = defaultdict(dict)     # MAC address -> {(IP, TCP port): when}

    def add_rule(self, switch, priority, match, actions, idle=0, hard=0):
        p, o = switch.ofproto_parser, switch.ofproto
        switch.send_msg(p.OFPFlowMod(
            datapath=switch, priority=priority, match=match, idle_timeout=idle, hard_timeout=hard,
            instructions=[p.OFPInstructionActions(o.OFPIT_APPLY_ACTIONS, actions)]))

    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def switch_connected(self, ev):
        """Send anything without a rule to the controller."""
        switch = ev.msg.datapath
        p, o = switch.ofproto_parser, switch.ofproto
        self.add_rule(switch, 0, p.OFPMatch(), [p.OFPActionOutput(o.OFPP_CONTROLLER, o.OFPCML_NO_BUFFER)])

    def is_scanning(self, mac, ip, segment):
        """Record one connection attempt. True if this host has now tried too many ports of one machine."""
        now = time.monotonic()
        recent = {k: t for k, t in self.tried[mac].items() if now - t < SCAN_WINDOW}
        recent[(ip.dst, segment.dst_port)] = now
        self.tried[mac] = recent
        return sum(address == ip.dst for address, _ in recent) >= SCAN_PORTS

    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def packet_in(self, ev):
        msg = ev.msg
        switch, in_port = msg.datapath, msg.match["in_port"]
        p, o = switch.ofproto_parser, switch.ofproto

        pkt = packet.Packet(msg.data)
        eth = pkt.get_protocol(ethernet.ethernet)
        if eth.ethertype == ether_types.ETH_TYPE_LLDP:
            return
        ip, segment = pkt.get_protocol(ipv4.ipv4), pkt.get_protocol(tcp.tcp)

        new_connection = segment and segment.has_flags(tcp.TCP_SYN) and not segment.has_flags(tcp.TCP_ACK)
        if new_connection and self.is_scanning(eth.src, ip, segment):
            # A connection is counted at the first switch it reaches, which is the one the
            # host is plugged into. Blocking the port also stops a forged address.
            self.add_rule(switch, 100, p.OFPMatch(in_port=in_port), [], hard=BLOCK_SECONDS)
            self.tried.pop(eth.src)
            self.logger.warning("BLOCKED %s (%s): %d ports of %s in %d seconds. Switch %s port %s, %d seconds",
                                eth.src, ip.src, SCAN_PORTS, ip.dst, SCAN_WINDOW, switch.id, in_port, BLOCK_SECONDS)
            return

        self.port_of[switch.id][eth.src] = in_port
        out_port = self.port_of[switch.id].get(eth.dst, o.OFPP_FLOOD)
        actions = [p.OFPActionOutput(out_port)]

        if out_port != o.OFPP_FLOOD:
            match = dict(in_port=in_port, eth_src=eth.src, eth_dst=eth.dst, eth_type=eth.ethertype)
            if ip:
                match.update(ip_proto=ip.proto)
            if segment:   # one rule per connection, so the next connection is seen too
                match.update(ipv4_src=ip.src, ipv4_dst=ip.dst, tcp_src=segment.src_port, tcp_dst=segment.dst_port)
            self.add_rule(switch, 1, p.OFPMatch(**match), actions, idle=15)

        switch.send_msg(p.OFPPacketOut(
            datapath=switch, buffer_id=msg.buffer_id, in_port=in_port, actions=actions,
            data=msg.data if msg.buffer_id == o.OFP_NO_BUFFER else None))


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    cfg.CONF(args=["--ofp-tcp-listen-port", "6653"], project="os_ken")
    # Load this file as a module, so os-ken can find the class in it.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    app_manager.AppManager.run_apps(["controller"])
