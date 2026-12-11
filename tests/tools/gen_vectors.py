#!/usr/bin/env python3
"""Developer-time vector generator (not used by run.sh; the ZIP ships the output).

Independent cycle-accurate model of replay_unit. Row format, one line per rising edge:

  rst in_valid in_data(hex) tx_ready fb_valid fb_nak fb_seq | in_ready tx_valid tx_data(hex) tx_seq occupancy fb_drop

Left of '|' are inputs driven before the edge. The first four right-hand fields are the
state-only outputs seen BEFORE the edge with those inputs applied (tx_data/tx_seq are
only checked when tx_valid is 1). occupancy and fb_drop are checked AFTER the edge.
Usage: python3 gen_vectors.py <tests_dir>
"""
import os, sys

class Model:
    def __init__(self):
        self.base = self.send = self.tail = 0
        self.mem = [0] * 4
        self.drop = 0
        self.reset_done = False

    def occ(self):
        return (self.tail - self.base) & 7

    def pre(self):
        in_ready = 1 if self.occ() != 4 else 0
        tx_valid = 1 if self.send != self.tail else 0
        data = self.mem[self.send & 3] if tx_valid else 0
        return in_ready, tx_valid, data, self.send

    def edge(self, rst, in_valid, in_data, tx_ready, fb_valid, fb_nak, fb_seq):
        in_ready, tx_valid, _, _ = self.pre()
        if rst:
            self.base = self.send = self.tail = 0
            self.drop = 0
            return
        sent_n = (self.send - self.base) & 7
        in_range = fb_valid and (((fb_seq - self.base) & 7) <= sent_n)
        hs = 1 if (tx_valid and tx_ready) else 0
        acc = 1 if (in_valid and in_ready) else 0
        new_base, new_send = self.base, (self.send + hs) & 7
        if in_range:
            new_base = fb_seq
            if fb_nak:
                new_send = fb_seq
        self.drop = 1 if (fb_valid and not in_range) else 0
        if acc:
            self.mem[self.tail & 3] = in_data
            self.tail = (self.tail + 1) & 7
        self.base, self.send = new_base, new_send

class Case:
    def __init__(self):
        self.m = Model()
        self.rows = []
        self.step(rst=1)

    def step(self, rst=0, v=0, d=0, r=0, fv=0, nak=0, fs=0):
        ir, tv, td, ts = self.m.pre()
        self.m.edge(rst, v, d, r, fv, nak, fs)
        occ = 0 if rst else self.m.occ()
        drop = self.m.drop
        # Row before the first reset edge has no defined pre-edge outputs; the bench skips them.
        self.rows.append("%d %d %02x %d %d %d %d | %d %d %02x %d %d %d" % (
            rst, v, d, r, fv, nak, fs, ir, tv, td if tv else 0, ts if tv else 0, occ, drop))
        return self

    def text(self):
        return "\n".join(self.rows) + "\n"

def lcg(seed):
    s = seed & 0xFFFFFFFF
    while True:
        s = (s * 1664525 + 1013904223) & 0xFFFFFFFF
        hi = s >> 8                     # 24 usable bits per step; join two steps for 48
        s = (s * 1664525 + 1013904223) & 0xFFFFFFFF
        yield hi | ((s >> 8) << 24)

def visible():
    c = {}
    # Stream three packets, drain them, cumulative ACKs free them. No sequence wrap, never full.
    k = Case()
    for i in range(3):
        k.step(v=1, d=0xA0 + i, r=0)
    for _ in range(3):
        k.step(r=1)
    k.step(fv=1, nak=0, fs=2)
    k.step(fv=1, nak=0, fs=3)
    k.step()
    c["stream-ack"] = k
    # Simple replay: send 3, NAK from seq 0 while link stalled, replay 0, 1 and 2.
    k = Case()
    for i in range(3):
        k.step(v=1, d=0x10 + i, r=1)
    k.step(r=0, fv=1, nak=1, fs=0)
    k.step(r=1)
    k.step(r=1)
    k.step(r=1)
    k.step(r=1)
    k.step(fv=1, nak=0, fs=3)
    k.step()
    c["nak-replay"] = k
    # Stall behaviour: tx_valid does not depend on tx_ready, data/seq hold under stall.
    k = Case()
    k.step(v=1, d=0x5A, r=0)
    k.step(v=1, d=0x5B, r=0)
    k.step(r=0)
    k.step(r=0)
    k.step(r=1)
    k.step(r=0)
    k.step(r=1)
    k.step(r=1)
    c["tx-stall"] = k
    return c

def hidden():
    c = {}
    # Fill to four, in_ready low; same-edge ACK must NOT make in_ready high before the edge
    # and must NOT accept the offered word at that edge.
    k = Case()
    for i in range(4):
        k.step(v=1, d=0x30 + i, r=1)
    k.step(v=1, d=0x77, r=1)
    k.step(v=1, d=0x78, r=1, fv=1, nak=0, fs=2)   # in_ready still low pre-edge, word dropped
    k.step(v=1, d=0x79, r=1)                       # now ready (occupancy 2), accepted
    k.step(v=1, d=0x7A, r=1)
    k.step(v=1, d=0x7B, r=1)                       # full again (4) -> ignored
    for _ in range(6):
        k.step(r=1)
    c["full-same-edge-ack"] = k

    # Run 14 packets through with timely cumulative ACKs: sequence numbers wrap past 7.
    k = Case()
    n = 0
    for i in range(14):
        k.step(v=1, d=0xC0 + i, r=1)
        if i % 2 == 1:
            # ack everything sent so far
            k.step(r=1, fv=1, nak=0, fs=(k.m.send) & 7)
    for _ in range(6):
        k.step(r=1, fv=1, nak=0, fs=k.m.send & 7)
    c["seq-wrap"] = k

    # Wrap + NAK replay across the 7->0 boundary.
    k = Case()
    for i in range(6):
        k.step(v=1, d=0x40 + i, r=1)
    k.step(fv=1, nak=0, fs=6)            # base=6, empty; send=6
    for i in range(4):
        k.step(v=1, d=0x50 + i, r=1)     # seqs 6,7,0,1 stored/sent
    k.step()
    k.step(r=0, fv=1, nak=1, fs=7)       # replay from 7 (base 7), crosses wrap
    for _ in range(4):
        k.step(r=1)
    k.step(r=1, fv=1, nak=0, fs=2)
    k.step()
    c["nak-across-wrap"] = k

    # NAK coincident with a transmit handshake: NAK wins. Also fb_seq == send.
    k = Case()
    for i in range(3):
        k.step(v=1, d=0x60 + i, r=0)
    k.step(r=1)                          # send seq0 -> send=1
    k.step(r=1)                          # send seq1 -> send=2
    k.step(r=1, fv=1, nak=1, fs=2)       # NAK(fs==send) at a handshake: send stays 2, base=2
    k.step(r=1)
    k.step(r=1, fv=1, nak=1, fs=1)       # now stale (base=2): dist(1,2)=7 > sent -> drop
    k.step(r=1)
    c["nak-vs-handshake"] = k

    # Late ACK beyond the replay pointer is stale and must be ignored.
    k = Case()
    for i in range(4):
        k.step(v=1, d=0x80 + i, r=1)
    k.step(r=0, fv=1, nak=1, fs=1)       # rewind to 1, base 1
    k.step(r=0, fv=1, nak=0, fs=3)       # ACK 3 > send(1): drop, base stays 1
    k.step(r=0, fv=1, nak=0, fs=1)       # ACK == base: in range, no-op, no drop
    k.step(r=1)
    k.step(r=1)
    k.step(r=1)
    k.step(r=1, fv=1, nak=0, fs=4)
    c["late-ack-after-rewind"] = k

    # Old/duplicate feedback: sequence distance wraps, must be ignored when behind base.
    k = Case()
    for i in range(7):
        k.step(v=1, d=0x90 + i, r=1)
        k.step(r=1, fv=1, nak=0, fs=k.m.send & 7)
    k.step(r=1, fv=1, nak=0, fs=5)       # behind base (7) : drop
    k.step(r=1, fv=1, nak=1, fs=0)       # behind/older NAK: drop, no rewind
    k.step(v=1, d=0x99, r=1)
    k.step(r=1)
    k.step(r=1, fv=1, nak=1, fs=7)       # valid NAK at base: replay
    k.step(r=1)
    k.step(r=1)
    c["stale-behind-base"] = k

    # NAK frees entries before fb_seq and rewinds; occupancy must drop immediately.
    k = Case()
    for i in range(4):
        k.step(v=1, d=0xE0 + i, r=1)
    k.step(r=0, fv=1, nak=1, fs=3)
    k.step(r=1)
    k.step(r=1)
    k.step(v=1, d=0xEE, r=1)
    k.step(r=1, fv=1, nak=0, fs=4)
    k.step(r=1)
    c["nak-frees-prefix"] = k

    # Reset mid-flight with simultaneous traffic and feedback.
    k = Case()
    for i in range(3):
        k.step(v=1, d=0x20 + i, r=1)
    k.step(r=0, fv=1, nak=1, fs=1)
    k.step(rst=1, v=1, d=0xFF, r=1, fv=1, nak=0, fs=2)
    k.step(r=1)
    k.step(v=1, d=0x21, r=1)
    k.step(r=1)
    k.step(r=1, fv=1, nak=0, fs=1)
    k.step(rst=1, fv=1, nak=0, fs=3)     # stale feedback + reset: fb_drop stays 0
    k.step(r=1)
    c["reset-mid-flight"] = k


    # 48 packets with timely cumulative ACKs and a mixed link: sequence numbers wrap several times.
    k = Case()
    g = lcg(4242)
    sent_total = 0
    while sent_total < 48:
        a = next(g)
        r = 1 if (a & 3) != 0 else 0
        k.step(v=1, d=(a >> 8) & 0xFF, r=r)
        if k.m.occ() >= 2 and ((a >> 4) & 1):
            k.step(r=r, fv=1, nak=0, fs=k.m.send & 7)
        sent_total = sent_total + 1
    for _ in range(8):
        k.step(r=1, fv=1, nak=0, fs=k.m.send & 7)
    c["long-wrap"] = k

    # Second NAK arrives before the replay from the first one has finished.
    k = Case()
    for i in range(4):
        k.step(v=1, d=0x11 * (i + 1), r=1)
    k.step(r=0, fv=1, nak=1, fs=0)
    k.step(r=1)
    k.step(r=1)                           # replayed 0 and 1, send=2
    k.step(r=1, fv=1, nak=1, fs=1)        # second NAK while replaying: base=1, send=1
    k.step(r=1)
    k.step(r=1)
    k.step(r=1)
    k.step(r=1)
    k.step(r=1, fv=1, nak=0, fs=4)
    k.step(r=1)
    c["double-nak"] = k

    # Full unit with the producer holding in_valid: feedback frees entries one step at a time.
    k = Case()
    for i in range(4):
        k.step(v=1, d=0xB0 + i, r=0)
    k.step(v=1, d=0xBA, r=0)               # full, rejected
    k.step(v=1, d=0xBB, r=1)               # still full, tx 0
    k.step(v=1, d=0xBC, r=1, fv=1, nak=0, fs=1)   # ACK frees one, byte still refused this edge
    k.step(v=1, d=0xBD, r=1)               # accepted into the freed slot
    k.step(v=1, d=0xBE, r=1, fv=1, nak=1, fs=2)   # NAK while full: frees, rewinds, still refused
    k.step(v=1, d=0xBF, r=1)
    k.step(v=1, d=0xC1, r=1)
    k.step(v=1, d=0xC2, r=1, fv=1, nak=0, fs=7)   # fs out of range: drop
    for _ in range(5):
        k.step(v=1, d=0xC3, r=1, fv=1, nak=0, fs=k.m.send & 7)
    c["full-feedback-held"] = k

    # Constrained random with a mostly stalled link and heavy feedback.
    g = lcg(77777)
    k = Case()
    for _ in range(500):
        a = next(g)
        v = 1 if (a & 1) else 0
        r = 1 if ((a >> 1) % 10) < 3 else 0       # about 30 percent ready
        d = (a >> 4) & 0xFF
        m = k.m
        f = (a >> 12) & 3
        if f == 0:
            fv = 0; nak = 0; fs = 0
        else:
            fv = 1
            nak = 1 if ((a >> 14) & 3) == 0 else 0
            if ((a >> 16) & 7) == 0:
                fs = (a >> 19) & 7
            else:
                span = (m.send - m.base) & 7
                fs = (m.base + ((a >> 19) % (span + 1))) & 7
        k.step(v=v, d=d, r=r, fv=fv, nak=nak, fs=fs)
    c["random-stall"] = k

    # Constrained random, mixture of legal, stale and absent feedback; several seeds.
    for idx, seed in enumerate((1, 20260101, 987654321, 31337), start=1):
        g = lcg(seed)
        k = Case()
        for _ in range(400):
            a = next(g)
            v = 1 if (a & 3) != 0 else 0
            r = 1 if ((a >> 2) & 3) != 0 else 0
            d = (a >> 4) & 0xFF
            f = (a >> 12) & 7
            if f >= 5:
                fv = 0; nak = 0; fs = 0
            else:
                fv = 1
                nak = 1 if ((a >> 15) & 3) == 0 else 0
                m = k.m
                if ((a >> 17) & 7) == 0:
                    fs = (a >> 20) & 7                # possibly stale / out of window
                else:
                    span = (m.send - m.base) & 7
                    fs = (m.base + ((a >> 20) % (span + 1))) & 7  # legal
            rst = 1 if ((a >> 24) & 0x7F) == 0 else 0
            k.step(rst=rst, v=v, d=d, r=r, fv=fv, nak=nak, fs=fs)
        c["random-%d" % idx] = k
    return c

def emit(root, suite, cases):
    d = os.path.join(root, suite)
    os.makedirs(d, exist_ok=True)
    for name, k in cases.items():
        with open(os.path.join(d, name + ".vec"), "w") as f:
            f.write(k.text())
    with open(os.path.join(d, "cases.txt"), "w") as f:
        f.write("\n".join(cases.keys()) + "\n")

if __name__ == "__main__":
    root = sys.argv[1]
    emit(root, "visible", visible())
    emit(root, "hidden", hidden())
