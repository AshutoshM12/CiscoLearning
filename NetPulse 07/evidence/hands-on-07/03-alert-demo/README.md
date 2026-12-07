# Demo Alert Evidence

Before writing alerts, the copied learner database was backed up byte-for-byte to `netpulse-before-demo.db` (19 devices, 1 pre-existing alert). The original NetPulse 06 database was not changed.

The seeder adds two messages prefixed `[HANDS-ON-07-DEMO]` for existing device `RTR-401`. The first run inserted 2 rows; the repeat run inserted 0 and found both existing. Current totals are 19 devices and 3 alerts; `RTR-401` is the only repeated-alert device. `repeat-seed-output.txt` records the no-op second run. Seed tests verify both idempotence and backup contents.

To remove only the demonstration rows, run from the project root:

```bash
python -m scripts.seed_demo_alerts --cleanup
```

This deletes only the two exact demo messages and leaves the original alert and all devices intact. To restore the original copied state instead, stop the API and copy `netpulse-before-demo.db` over the project's `netpulse.db`.