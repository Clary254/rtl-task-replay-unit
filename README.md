# Go-back-N replay unit RTL task

An RTL design task: implement a replay unit with sequence numbers, ACK and NAK feedback, backpressure and stale feedback rejection.

## Layout

- instruction.md: the specification given to the solver
- starter/: the RTL the solver edits
- solution/: the reference RTL and design notes
- tests/: the runner, visible cases and hidden cases
- controls/: plausible partial fixes that must fail hidden cases

## Running the checks

Run from the repository root in a bash shell with Icarus Verilog 11.0 installed.
- ./tests/run.sh visible ./starter
- ./tests/run.sh all ./solution
- ./tests/run.sh all ./controls/naive-compare

## Notes

The tests/hidden folder and the solution folder are the answer key. Keep this repository private.
