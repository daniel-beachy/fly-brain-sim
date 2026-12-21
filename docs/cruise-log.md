# Cruise log

One line per cloud run, newest last: `YYYY-MM-DD HH:MM UTC | start or end | item | result`. At the start of a run, add a `lock` line and push it; a lock under 3 hours old means another run is working on this repo. Mark an item `done` or `blocked` (with the reason) on the end line.

2026-12-21 07:22 UTC | start | C0 | lock
2026-12-21 07:25 UTC | end | C0 | done: setup A (pixi) worked; check_setup.py PASS, MN9 66.3 Hz, 352 active; 5.6 s per trial, 1.5 GB peak; measurements in CLOUD.md
