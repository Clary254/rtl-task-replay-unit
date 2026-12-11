# Replay unit controls

Run `./tests/run.sh all <directory>` from the task root. Each directory below contains the full single-file tree. Every control passes all three visible cases and fails the hidden cases named here (the four `random-*` cases fail for every control).

| Directory | Mistake | Hidden cases that fail |
| --- | --- | --- |
| `solution` | none | none, all 15 pass |
| `starter` | feedback ignored | fails visible `stream-ack` and `nak-replay`, plus most hidden cases |
| `controls/naive-compare` | range check uses plain integer compare, breaks when the window straddles the 7 to 0 wrap | `seq-wrap`, `stale-behind-base` |
| `controls/no-range-check` | every `fb_valid` is accepted, no stale or late feedback rejection | `nak-across-wrap`, `nak-vs-handshake`, `late-ack-after-rewind`, `stale-behind-base` |
| `controls/handshake-over-nak` | transmit handshake beats NAK rewind at the same edge | `nak-vs-handshake` |
| `controls/no-free-on-nak` | NAK rewinds `send` but leaves `base` where it was | `nak-frees-prefix`, `nak-vs-handshake`, `late-ack-after-rewind`, `stale-behind-base`, `reset-mid-flight` |
| `controls/nak-unchecked` | range check applied to ACK only, any NAK is honoured | `nak-across-wrap`, `nak-vs-handshake`, `stale-behind-base` |
| `controls/comb-ready` | `in_ready` also opens when a same-edge ACK or NAK frees an entry | `full-same-edge-ack`, `nak-across-wrap`, `late-ack-after-rewind`, `nak-frees-prefix` |

The four `random-*` cases are fixed-seed constrained-random runs with a mix of legal, stale and absent feedback, resets, full units and wrapped windows. They fail all six controls.
