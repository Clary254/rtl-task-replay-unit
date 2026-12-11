# Go-back-N replay unit

Implement `starter/src/replay_unit.sv`. Keep the module name `replay_unit` and every port unchanged. Edit only that file. The starter accepts and transmits packets but ignores all feedback, so it fails the visible cases.

The unit sits on the transmit side of a link. It stores each accepted byte until the far end has acknowledged it, sends bytes in order with a 3-bit sequence number, and retransmits from an earlier sequence number when the far end asks. All logic is clocked by the rising edge of `clk`. Reset is synchronous. Inputs are binary and stable before each sampling edge.

## Ports

| Port | Dir | Width | Meaning |
| --- | --- | --- | --- |
| `clk`, `rst` | in | 1 | Clock and synchronous reset |
| `in_valid`, `in_data`, `in_ready` | in, in, out | 1, 8, 1 | Producer side. A byte is accepted at an edge when `in_valid && in_ready` |
| `tx_valid`, `tx_data`, `tx_seq`, `tx_ready` | out, out, out, in | 1, 8, 3, 1 | Link side. A transmission completes at an edge when `tx_valid && tx_ready` |
| `fb_valid`, `fb_nak`, `fb_seq` | in | 1, 1, 3 | Feedback from the far end. `fb_seq` is the next sequence number the far end expects, so every packet before it has been received |
| `occupancy` | out | 3 | Number of stored, unacknowledged packets, 0 to 4 |
| `fb_drop` | out | 1 | One-cycle flag: the feedback at the previous edge was ignored |

## Model

Sequence numbers are modulo 8. The unit keeps three sequence counters and a four-entry store indexed by `seq[1:0]`:

* `base`: the oldest unacknowledged packet
* `send`: the next packet to transmit
* `tail`: the sequence number given to the next accepted byte

All three are zero after reset. Define, using 3-bit modular subtraction:

* `occupancy = tail - base`, always 0 to 4.
* `sent = send - base`, the number of packets transmitted but not yet acknowledged.

## Outputs

`in_ready`, `tx_valid`, `tx_data`, `tx_seq`, `occupancy` and `fb_drop` are functions of registered state only. In particular, none of them may change combinationally with `in_valid`, `tx_ready`, `fb_valid`, `fb_nak` or `fb_seq`, and `occupancy` and `fb_drop` change only at a rising edge.

* `in_ready` is 1 when `occupancy != 4`.
* `tx_valid` is 1 when `send != tail`. It does not depend on `tx_ready`.
* `tx_seq` is `send` and `tx_data` is the stored byte for `send`. Both must hold their value while a transmission is stalled by `tx_ready`. They are only checked while `tx_valid` is 1.
* `occupancy` is as defined above.
* `fb_drop` is 0 after reset.

## Behaviour at each rising edge

Rules are evaluated against the state before the edge.

1. **Reset.** If `rst` is high, set `base`, `send`, `tail` to 0 and `fb_drop` to 0. Nothing else happens at that edge, whatever the other inputs are. The first edge of every test asserts reset. Stored data does not need to be cleared.
2. **Accept.** If `in_valid && in_ready`, store `in_data` at `tail[1:0]` and increment `tail`. The decision uses `in_ready` as defined above, so an acknowledgement at the same edge does not let a byte in on a full unit.
3. **Transmit.** If `tx_valid && tx_ready`, increment `send`, unless rule 4 overrides it.
4. **Feedback.** Only when `fb_valid` is high. The feedback is *in range* when `(fb_seq - base) mod 8 <= sent`, which means `fb_seq` lies between `base` and `send` inclusive, taking wraparound into account.
   * In range: set `base` to `fb_seq`, freeing every packet before it. If `fb_nak` is also high, additionally set `send` to `fb_seq` so transmission restarts from there. This replaces the increment from rule 3, so a transmission that completes at the same edge is treated as not sent.
   * Out of range (stale or duplicate feedback, or feedback beyond the current transmit pointer): change nothing for this feedback and set `fb_drop` to 1 for the next cycle.
5. `fb_drop` is 1 after an edge exactly when `fb_valid` was high at that edge, `rst` was low, and the feedback was out of range. Otherwise it is 0.

Feedback with `fb_seq == base` is in range and is a no-op for an ACK; for a NAK it restarts transmission from `base`. Feedback with `fb_seq == send` is in range; a NAK with `fb_seq == send` therefore cancels the increment from rule 3 at that edge.

### Worked example of the range check

Suppose `base = 6`, `send = 1` and `tail = 2`. The packets with sequence numbers 6, 7, 0 are transmitted and unacknowledged, so `sent = (1 - 6) mod 8 = 3` and `occupancy = (2 - 6) mod 8 = 4`.

| `fb_seq` | `(fb_seq - base) mod 8` | In range? | Effect of an ACK |
| --- | --- | --- | --- |
| 6 | 0 | yes | no change |
| 7 | 1 | yes | `base` becomes 7 |
| 1 | 3 | yes | `base` becomes 1, everything transmitted is freed |
| 2 | 4 | no | ignored, `fb_drop` set |
| 5 | 7 | no | ignored, `fb_drop` set |

Comparing the raw values `fb_seq >= base && fb_seq <= send` would reject 7, 0 and 1 here, because the window crosses the 7 to 0 wrap.

## Checking

Run `./tests/run.sh visible ./starter` from the task root with Icarus Verilog (`iverilog -g2012`). The bench drives one vector row per rising edge and prints `PASS` or `FAIL` for each case. It checks `in_ready`, `tx_valid`, `tx_data` and `tx_seq` just before each edge with that edge's inputs applied, and `occupancy` and `fb_drop` just after it and across the falling clock edge. Use `./tests/run.sh visible <dir>` against your own candidate directory, which must contain `src/replay_unit.sv`. Submit synthesizable SystemVerilog that compiles offline with the pinned tools in `environment/Dockerfile`. Hidden cases cover sequence wraparound, a full unit, stalled links, replays that cross the wrap point, stale feedback and reset in flight.
