"""Descoberta por broadcast nas sub-redes locais do Windows."""

from __future__ import annotations

import asyncio
import ctypes
import ipaddress
import socket
import sys
from contextlib import suppress

from msmart.const import DISCOVERY_MSG

DISCOVERY_PORTS = (6445, 20086)
DISCOVERY_TIMEOUT = 2
ERROR_INSUFFICIENT_BUFFER = 122


class _IpAddressRow(ctypes.Structure):
    _fields_ = [
        ("address", ctypes.c_uint32),
        ("index", ctypes.c_uint32),
        ("mask", ctypes.c_uint32),
        ("broadcast", ctypes.c_uint32),
        ("reassembly_size", ctypes.c_uint32),
        ("unused", ctypes.c_uint16),
        ("type", ctypes.c_uint16),
    ]


class _IpAddressTable(ctypes.Structure):
    _fields_ = [("count", ctypes.c_uint32), ("rows", _IpAddressRow * 1)]


def _local_interfaces() -> set[ipaddress.IPv4Interface]:
    if sys.platform != "win32":
        return set()
    get_table = ctypes.WinDLL("iphlpapi").GetIpAddrTable
    get_table.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32), ctypes.c_int]
    get_table.restype = ctypes.c_uint32
    size = ctypes.c_uint32()
    if get_table(None, ctypes.byref(size), False) != ERROR_INSUFFICIENT_BUFFER:
        return set()
    buffer = ctypes.create_string_buffer(size.value)
    if get_table(buffer, ctypes.byref(size), False):
        return set()

    count = ctypes.c_uint32.from_buffer(buffer).value
    rows = (_IpAddressRow * count).from_buffer(buffer, _IpAddressTable.rows.offset)
    interfaces = set()
    for row in rows:
        address = ipaddress.IPv4Address(socket.ntohl(row.address))
        if address.is_global or address.is_loopback or address.is_unspecified:
            continue
        mask = ipaddress.IPv4Address(socket.ntohl(row.mask))
        with suppress(ValueError):
            interface = ipaddress.IPv4Interface(f"{address}/{mask}")
            if 0 < interface.network.prefixlen < 31:
                interfaces.add(interface)
    return interfaces


async def _probe(interface: ipaddress.IPv4Interface) -> dict[str, None]:
    loop = asyncio.get_running_loop()
    responders: dict[str, None] = {}
    broadcast = str(interface.network.broadcast_address)
    with suppress(OSError, TimeoutError), socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.bind((str(interface.ip), 0))
        sock.setblocking(False)
        for attempt in range(3):
            if attempt:
                await asyncio.sleep(0.25)
            for port in DISCOVERY_PORTS:
                await loop.sock_sendto(sock, DISCOVERY_MSG, (broadcast, port))
        async with asyncio.timeout(DISCOVERY_TIMEOUT):
            while True:
                data, (ip, _) = await loop.sock_recvfrom(sock, 4096)
                if data and ipaddress.IPv4Address(ip) in interface.network:
                    responders[ip] = None
    return responders


async def local_responders() -> list[str]:
    """Devolve os IPs que responderam ao pacote de descoberta da Midea."""
    responses = await asyncio.gather(*(_probe(interface) for interface in _local_interfaces()))
    return list(dict.fromkeys(ip for response in responses for ip in response))
