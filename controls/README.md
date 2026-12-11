# Replay unit controls

Run `./tests/run.sh all <directory>` from the task root. Each directory below contains the full single-file tree. Every control passes all three visible cases and fails the hidden cases named here. Results were measured with Icarus Verilog 11.0.

| Directory | Mistake | Hidden cases that fail |
| --- | --- | --- |
| `solution` | none | none, all 19 pass |
| `starter` | feedback ignored | fails visible `stream-ack` and `nak-replay`, plus most hidden cases |
| `controls/naive-compare` | range check uses plain integer compare, breaks when the window straddles the 7 to 0 wrap | `seq-wrap`, `stale-behind-base`, `long-wrap`, `full-feedback-held`, and all five `random-*` cases |
| `controls/no-range-check` | every `fb_valid` is accepted, no stale or late feedback rejection | `nak-across-wrap`, `nak-vs-handshake`, `late-ack-after-rewind`, `stale-behind-base`, `full-feedback-held`, and all five `random-*` cases |
| `controls/handshake-over-nak` | transmit handshake beats NAK rewind at the same edge | `nak-vs-handshake`, `double-nak`, `full-feedback-held`, and all five `random-*` cases |
| `controls/no-free-on-nak` | NAK rewinds `send` but leaves `base` where it was | `nak-vs-handshake`, `late-ack-after-rewind`, `stale-behind-base`, `nak-frees-prefix`, `reset-mid-flight`, `double-nak`, `full-feedback-held`, and all five `random-*` cases |
| `controls/nak-unchecked` | range check applied to ACK only, any NAK is honoured | `nak-across-wrap`, `nak-vs-handshake`, `stale-behind-base`, and all five `random-*` cases |
| `controls/comb-ready` | `in_ready` also opens when a same-edge ACK or NAK frees an entry | `full-same-edge-ack`, `nak-across-wrap`, `late-ack-after-rewind`, `nak-frees-prefix`, `long-wrap`, `double-nak`, `full-feedback-held`, and all five `random-*` cases |
| `controls/comb-drop` | `fb_drop` follows the inputs combinationally instead of being registered | `nak-across-wrap`, `nak-vs-handshake`, `late-ack-after-rewind`, `stale-behind-base`, `full-feedback-held`, and all five `random-*` cases |
| `controls/idle-accepts-any` | any feedback is accepted while nothing is outstanding (`send == tail`) | `nak-across-wrap`, `nak-vs-handshake`, `stale-behind-base`, and all five `random-*` cases |

The five `random-*` cases (`random-1` to `random-4` and `random-stall`) are fixed-seed constrained-random runs with a mix of legal, stale and absent feedback, resets, full units and wrapped windows. `random-stall` keeps the link ready only about 30 percent of the time. Every control fails all five.
