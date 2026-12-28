# Cruise log

Newest last. One line per event: `YYYY-MM-DD HH:MM UTC | lock, done or blocked | item | note`. A lock under 3 hours old with nothing after it means another run is working on this repo. (The two C0 lines below use an older format.)

2026-12-21 07:22 UTC | start | C0 | lock
2026-12-21 07:25 UTC | end | C0 | done: setup A (pixi) worked; check_setup.py PASS, MN9 66.3 Hz, 352 active; 5.6 s per trial, 1.5 GB peak; measurements in CLOUD.md
2026-12-28 13:06 UTC | lock | C1
2026-12-28 13:54 UTC | done | C1 | All 27 conditions, 30 trials each. Cloud equals the Mac run in every number compared (MN9, active neurons, total spikes, dose curve), and agrees with the authors within 1.4 standard errors, correlation 0.999 or more. 6.8 s a trial with 3 processes. results/cloud_repro.md. Not checked: only five conditions have published spike files to compare with
2026-12-28 13:54 UTC | lock | C2
2026-12-28 13:59 UTC | done | C2 | Experiment code in fbs/ (kernel, damage, battery, scores), with tests. The experiments run on a compiled kernel instead of Brian2: 0.06 s a trial against 6.8, and the same spike count for every neuron in all 810 reproduction trials. Water rate 260 Hz (MN9 52 Hz). Reference battery at 30 trials in results/battery_full.json. Sanity checks 1 and 2 pass as tests. Not checked: the kernel's background noise against Brian2, which belongs to C9

## For the owner
