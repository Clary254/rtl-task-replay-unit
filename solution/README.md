# Reference

The unit keeps three modulo-8 counters (`base`, `send`, `tail`) and a four-entry store indexed by the low two sequence bits. Three decisions carry the design:

1. **Modular range check.** Feedback is accepted only when `(fb_seq - base) <= (send - base)` using 3-bit subtraction. A plain `fb_seq >= base && fb_seq <= send` is correct until the window straddles the 7 to 0 wrap, then it rejects legal feedback. The same check also discards late ACKs that point beyond `send` after a NAK has rewound it, and duplicate or old ACKs that fall behind `base`. With a window of four and eight sequence numbers an old value is always at modular distance 5 or more, so the test is unambiguous.
2. **NAK wins over the transmit handshake.** On an in-range NAK, `send` is loaded from `fb_seq` rather than incremented. A packet that completes at the same edge is replayed, including the edge where `fb_seq == send`.
3. **`in_ready` is state-only.** It is `occupancy != 4`, so an ACK at the same edge cannot admit a byte, and no combinational path runs from feedback to the producer. `fb_drop` is registered, so ignored feedback is visible one cycle later.

Memory writes use `tail[1:0]`, which can never alias a live entry because a write only happens when `occupancy < 4`.

From the task root run `./tests/run.sh all ./solution`. Expected: all 19 cases pass (3 visible, 16 hidden). The `solution` directory holds the complete single-file candidate tree.

`tests/tools/gen_vectors.py` is the developer-time generator for every `.vec` file. It contains an independent Python model of the unit, and the random cases use a fixed-seed LCG, so the vectors regenerate byte for byte with `python3 tests/tools/gen_vectors.py tests`. It is not run by `run.sh`.
