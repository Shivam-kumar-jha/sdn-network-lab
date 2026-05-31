#!/usr/bin/env python3
'''
simple_controller.py — Ryu SDN L2 Learning Switch
==================================================
Implements a Layer-2 MAC-learning switch using OpenFlow 1.3.

How it works:
  1. On switch connect   -> install table-miss flow (unknown pkts to controller)
  2. On PACKET_IN        -> learn src MAC, look up dst MAC
  3. Known dst           -> install specific flow rule, forward to correct port
  4. Unknown dst         -> flood to all ports, wait for reply to learn dst

Usage:
  ryu-manager --ofp-tcp-listen-port 6633 simple_controller.py

OpenFlow version: 1.3
'''

from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER, set_ev_cls
from ryu.ofproto import ofproto_v1_3
from ryu.lib.packet import packet, ethernet


# Ethernet type constants
ETH_TYPE_ARP  = 0x0806
ETH_TYPE_IP   = 0x0800
ETH_TYPE_IPV6 = 0x86DD


class SimpleSwitch(app_manager.RyuApp):
    '''
    Ryu application: L2 MAC-learning switch.

    self.mac_to_port maps  {datapath_id: {mac_address: port_number}}
    A flow rule is installed for each known (src_mac, dst_mac) pair so that
    subsequent packets bypass the controller entirely.
    '''

    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    def __init__(self, *args, **kwargs):
        super(SimpleSwitch, self).__init__(*args, **kwargs)
        self.mac_to_port = {}   # {dpid: {mac: port}}

    # ── Switch connect ────────────────────────────────────────────────────────
    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def switch_features_handler(self, ev):
        '''
        Called when a switch connects.
        Installs the table-miss flow: any unmatched packet -> send to controller.
        '''
        datapath = ev.msg.datapath
        ofproto  = datapath.ofproto
        parser   = datapath.ofproto_parser

        self.logger.info('[+] Switch %s connected', datapath.id)

        match   = parser.OFPMatch()
        actions = [parser.OFPActionOutput(
            ofproto.OFPP_CONTROLLER,
            ofproto.OFPCML_NO_BUFFER,
        )]
        self._add_flow(datapath, priority=0, match=match, actions=actions)

    # ── Flow rule helper ──────────────────────────────────────────────────────
    def _add_flow(self, datapath, priority, match, actions, idle_timeout=0, hard_timeout=0):
        '''Install a flow rule in the switch.'''
        ofproto = datapath.ofproto
        parser  = datapath.ofproto_parser

        inst = [parser.OFPInstructionActions(ofproto.OFPIT_APPLY_ACTIONS, actions)]
        mod  = parser.OFPFlowMod(
            datapath=datapath,
            priority=priority,
            match=match,
            instructions=inst,
            idle_timeout=idle_timeout,
            hard_timeout=hard_timeout,
        )
        datapath.send_msg(mod)

    # ── Packet-in handler ─────────────────────────────────────────────────────
    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def packet_in_handler(self, ev):
        '''
        Called for every packet the switch doesn't have a rule for.
        1. Parse the Ethernet header.
        2. Learn the source MAC -> in_port mapping.
        3. Decide output port (specific port if dst known, flood if unknown).
        4. Install a flow rule for known dst (avoids future controller round-trips).
        5. Send the current packet out.
        '''
        msg      = ev.msg
        datapath = msg.datapath
        ofproto  = datapath.ofproto
        parser   = datapath.ofproto_parser
        in_port  = msg.match['in_port']
        dpid     = datapath.id

        # ── Parse packet ──────────────────────────────────────────────────
        pkt = packet.Packet(msg.data)
        eth = pkt.get_protocol(ethernet.ethernet)
        if eth is None:
            return

        dst = eth.dst
        src = eth.src

        # ── MAC learning ──────────────────────────────────────────────────
        self.mac_to_port.setdefault(dpid, {})
        self.mac_to_port[dpid][src] = in_port

        # ── Forwarding decision ───────────────────────────────────────────
        if dst in self.mac_to_port[dpid]:
            out_port = self.mac_to_port[dpid][dst]
        else:
            out_port = ofproto.OFPP_FLOOD    # Unknown dst: flood

        actions = [parser.OFPActionOutput(out_port)]

        # Install flow rule for known destinations so future packets bypass controller
        if out_port != ofproto.OFPP_FLOOD:
            match = parser.OFPMatch(in_port=in_port, eth_dst=dst, eth_src=src)
            self._add_flow(
                datapath,
                priority=1,
                match=match,
                actions=actions,
                idle_timeout=60,   # remove rule after 60 s of inactivity
            )
            self.logger.info('[FLOW] dpid=%s  %s -> %s  port %s',
                             dpid, src, dst, out_port)
        else:
            self.logger.debug('[FLOOD] dpid=%s  %s -> %s  (dst unknown)',
                              dpid, src, dst)

        # ── Send current packet out ───────────────────────────────────────
        # If the switch buffered the packet, pass buffer_id; otherwise send raw data.
        data = msg.data if msg.buffer_id == ofproto.OFP_NO_BUFFER else None
        out  = parser.OFPPacketOut(
            datapath=datapath,
            buffer_id=msg.buffer_id,
            in_port=in_port,
            actions=actions,
            data=data,
        )
        datapath.send_msg(out)
