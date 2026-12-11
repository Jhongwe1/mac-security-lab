#!/usr/bin/env python3
"""Summarise SPDM message sizes from an spdm-emu pcap (LINKTYPE_MCTP 291 or LINKTYPE_PCI_DOE 292).

spdm-emu writes one pcap record per transport message: for MCTP, a 4-byte MCTP transport header
followed by the MCTP message (1-byte message type, then the SPDM or secured message). orig_len keeps
the full size even when incl_len is capped at 64 KiB, so sizes come from orig_len.

usage: spdm_pcap_sizes.py <file.pcap> [--md] [--logical]

--logical groups CHUNK_SEND/CHUNK_GET transfers back into logical SPDM messages.
"""
import struct
import sys

LINKTYPE_MCTP, LINKTYPE_PCI_DOE = 291, 292
MCTP_TYPE_SPDM, MCTP_TYPE_SECURED = 0x05, 0x06

CODES = {
    0x84: "GET_VERSION", 0x04: "VERSION", 0xE1: "GET_CAPABILITIES", 0x61: "CAPABILITIES",
    0xE3: "NEGOTIATE_ALGORITHMS", 0x63: "ALGORITHMS", 0x81: "GET_DIGESTS", 0x01: "DIGESTS",
    0x82: "GET_CERTIFICATE", 0x02: "CERTIFICATE", 0x83: "CHALLENGE", 0x03: "CHALLENGE_AUTH",
    0xE0: "GET_MEASUREMENTS", 0x60: "MEASUREMENTS", 0xE4: "KEY_EXCHANGE", 0x64: "KEY_EXCHANGE_RSP",
    0xE5: "FINISH", 0x65: "FINISH_RSP", 0xE6: "PSK_EXCHANGE", 0x66: "PSK_EXCHANGE_RSP",
    0xE7: "PSK_FINISH", 0x67: "PSK_FINISH_RSP", 0xE8: "HEARTBEAT", 0x68: "HEARTBEAT_ACK",
    0xE9: "KEY_UPDATE", 0x69: "KEY_UPDATE_ACK", 0xEA: "GET_ENCAPSULATED_REQUEST",
    0x6A: "ENCAPSULATED_REQUEST", 0xEB: "DELIVER_ENCAPSULATED_RESPONSE", 0x6B: "ENCAPSULATED_RESPONSE_ACK",
    0xEC: "END_SESSION", 0x6C: "END_SESSION_ACK", 0xED: "GET_CSR", 0x6D: "CSR",
    0xEE: "SET_CERTIFICATE", 0x6E: "SET_CERTIFICATE_RSP", 0xEF: "GET_MEASUREMENT_EXTENSION_LOG",
    0x6F: "MEASUREMENT_EXTENSION_LOG", 0xF0: "SUBSCRIBE_EVENT_TYPES", 0x70: "SUBSCRIBE_EVENT_TYPES_ACK",
    0xF1: "SEND_EVENT", 0x71: "EVENT_ACK", 0xF2: "GET_KEY_PAIR_INFO", 0x72: "KEY_PAIR_INFO",
    0xF3: "SET_KEY_PAIR_INFO", 0x73: "SET_KEY_PAIR_INFO_ACK", 0xFC: "SET_KEY_PAIR_INFO",
    0x85: "CHUNK_SEND", 0x05: "CHUNK_SEND_ACK", 0x86: "CHUNK_GET", 0x06: "CHUNK_RESPONSE",
    0x87: "GET_ENDPOINT_INFO", 0x07: "ENDPOINT_INFO", 0xFE: "VENDOR_DEFINED_REQUEST",
    0x7E: "VENDOR_DEFINED_RESPONSE", 0xFF: "RESPOND_IF_READY", 0x7F: "ERROR",
}


def records(path):
    with open(path, "rb") as f:
        hdr = f.read(24)
        magic = struct.unpack("<I", hdr[:4])[0]
        endian = "<" if magic == 0xA1B2C3D4 else ">"
        linktype = struct.unpack(endian + "I", hdr[20:24])[0]
        while True:
            rh = f.read(16)
            if len(rh) < 16:
                return
            _ts, _us, incl, orig = struct.unpack(endian + "IIII", rh)
            yield linktype, orig, f.read(incl)


def main():
    path = sys.argv[1]
    md = "--md" in sys.argv
    rows, total = [], {"req": 0, "rsp": 0}
    for linktype, orig, data in records(path):
        skip = 4 if linktype == LINKTYPE_MCTP else 8  # MCTP transport header / DOE header
        body = data[skip:]
        size = orig - skip
        if linktype == LINKTYPE_MCTP and body and body[0] == MCTP_TYPE_SECURED:
            sid = struct.unpack("<I", body[1:5])[0] if len(body) >= 5 else 0
            name, direction = f"SECURED(session 0x{sid:08x})", "?"
        else:
            spdm = body[1:] if linktype == LINKTYPE_MCTP else body
            ver, code = (spdm[0], spdm[1]) if len(spdm) >= 2 else (0, 0)
            name = CODES.get(code, f"0x{code:02x}")
            direction = "req" if code & 0x80 else "rsp"
            name = f"{name} (v{ver >> 4}.{ver & 0xF})"
        if direction in total:
            total[direction] += size
        rows.append((direction, name, size))
    if md:
        print("| # | dir | message | bytes |\n|---:|---|---|---:|")
        for i, (d, n, s) in enumerate(rows, 1):
            print(f"| {i} | {d} | {n} | {s:,} |")
        print(f"\nrequests: {total['req']:,} B, responses: {total['rsp']:,} B, records: {len(rows)}")
    else:
        for i, (d, n, s) in enumerate(rows, 1):
            print(f"{i:3d} {d:3s} {n:45s} {s:8d}")
        print(f"requests={total['req']} responses={total['rsp']} records={len(rows)}")



def logical(path):
    """Group transport records into logical SPDM messages, undoing CHUNK_SEND/CHUNK_GET.

    Chunk layout after the 4-byte SPDM header: 8 bytes (1.2/1.3: u16 seq, u16 reserved, u32 size;
    1.4: u32 seq, u32 size), then u32 LargeMessageSize only in the first chunk (seq 0), then data.
    Returns rows of (direction, name, logical_size, wire_bytes, round_trips).
    """
    out, pending = [], None  # pending: [dir, name, size, wire, rt]
    for linktype, orig, data in records(path):
        skip = 4 if linktype == LINKTYPE_MCTP else 8
        body = data[skip:]
        wire = orig - skip
        if linktype == LINKTYPE_MCTP and body and body[0] == MCTP_TYPE_SECURED:
            out.append(("?", "SECURED", wire, wire, 0))
            continue
        spdm = body[1:] if linktype == LINKTYPE_MCTP else body
        if len(spdm) < 4:
            continue
        ver, code = spdm[0], spdm[1]
        if code in (0x85, 0x06):  # CHUNK_SEND (req) / CHUNK_RESPONSE (rsp)
            if ver >= 0x14:
                seq = struct.unpack("<I", spdm[4:8])[0]
            else:
                seq = struct.unpack("<H", spdm[4:6])[0]
            if seq == 0 and len(spdm) >= 18:
                large = struct.unpack("<I", spdm[12:16])[0]
                inner = CODES.get(spdm[17], f"0x{spdm[17]:02x}")
                d = "req" if code == 0x85 else "rsp"
                if pending and code == 0x06:  # ERROR(LargeResponse) round trip belongs to this message
                    wire += pending[3]
                    pending = None
                pending = [d, inner, large, wire, 1]
            elif pending:
                pending[3] += wire
                pending[4] += 1
            last = spdm[2] & 0x01
            if last and pending:
                out.append(tuple(pending))
                pending = None
            continue
        if code in (0x86, 0x05):  # CHUNK_GET / CHUNK_SEND_ACK: overhead of the message in flight
            if pending:
                pending[3] += wire
            elif out:
                d, n, s, w, rt = out[-1]
                out[-1] = (d, n, s, w + wire, rt)
            continue
        if code == 0x7F and len(spdm) >= 3 and spdm[2] == 0x0F:  # ERROR(LargeResponse)
            pending = ["rsp", "(LargeResponse)", 0, wire, 1]
            continue
        name = CODES.get(code, f"0x{code:02x}")
        out.append(("req" if code & 0x80 else "rsp", name, wire, wire, 1))
    return out



def main_logical(path, md):
    rows = logical(path)
    if md:
        print("| # | dir | message | logical bytes | wire bytes | round trips |\n|---:|---|---|---:|---:|---:|")
        for i, (d, n, s_, w, rt) in enumerate(rows, 1):
            print(f"| {i} | {d} | {n} | {s_:,} | {w:,} | {rt} |")
    else:
        for i, (d, n, s_, w, rt) in enumerate(rows, 1):
            print(f"{i:3d} {d:3s} {n:34s} logical={s_:7d} wire={w:7d} rt={rt}")
    print(f"total wire bytes: {sum(r[3] for r in rows):,}")


if __name__ == "__main__":
    if "--logical" in sys.argv:
        main_logical(sys.argv[1], "--md" in sys.argv)
    else:
        main()
