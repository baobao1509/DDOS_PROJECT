# Live MLP prototype

Build from the project root:

```bash
docker compose build detector
```

The detector image uses Python 3.14 and TensorFlow CPU 2.22.0rc0, matching the
training environment. All four inference artifacts are read from `/models`:
`mlp_model.keras`, `mlp_scaler.joblib`, `mlp_features.json`, `mlp_v2_summary.json`.
The summary must contain exactly one observation_fraction=0.10 row. Thresholds
are loaded without rounding or recalibration. No training or scaler fitting occurs.

Compose keeps the existing proxy command. The controller runs separately in the
detector network namespace, as before. With the existing lab services running:

```bash
# One-shot replay of the current snapshot, with no nftables calls:
docker compose exec detector python -u live_controller.py --dry-run --once

# Observe only snapshots arriving after startup:
docker compose exec detector python -u live_controller.py --dry-run

# After stopping dry-run, enable enforcement:
docker compose exec detector python -u live_controller.py
```

The default snapshot is `/host_tmp/cic_live_current_flows.csv`, mapped from host
`/tmp`. `--csv PATH` and `--model-dir PATH` allow explicit paths for diagnostics.
`--once` is permitted only with `--dry-run` and fails if no valid flow is inferred.
Normal continuous mode ignores snapshots already present at startup. If the CSV
is absent, continuous mode logs the read error and waits for it.

Stop the controller with Ctrl+C (SIGTERM also triggers cleanup), then verify:

```bash
docker compose exec detector nft list tables
```

`table inet ddos_guard` must be absent. Other tables, including Docker NAT,
must remain unchanged. Dry-run never deletes even a pre-existing guard table.
Do not run multiple enforcing controllers in the same namespace.

Decisions use strict comparisons: score <= t_limit PASS, t_limit < score <=
t_block LIMIT, score > t_block BLOCK. MLP already includes sigmoid; its score is
called “điểm nghi ngờ”, without a calibration claim. Missing/NaN/Inf features are
logged and skipped; values are never zero-filled. Only sources in 172.24.0.0/16
and destination port 9090 are eligible. Confirm the lab addresses before testing;
the controller does not change the Docker network configuration.

The nftables rules and 10-second TTL retain the previous controller behavior.
LIMIT uses 5/second burst 5 as a demo enforcement parameter, independent of the
learned score thresholds. LIMIT can escalate to BLOCK; lower scores do not remove
an active BLOCK before TTL. The current controller uses a separate chain, LIMIT rate bucket and 10-second
TTL for each source IP; see multi_source_demo.md. Individual source updates do
not reset the shared guard table. Partial live flow snapshots
can differ from the offline dataset distribution. No T0→T1 detection delay is
measured. `mitigation_ms` measures only decision→enforcement completion (T1→T2).

`live_controller_rf.py` preserves the original RF controller. `live_predict.py`
remains the RF reference script; use `live_controller.py --dry-run --once` for
MLP snapshot prediction. The RF artifact and offline scripts are retained.

Regression tests (mocked model/nftables; no rules or traffic generated):

```bash
.venv/bin/python -m unittest discover -s tests -p test_live_controller_mlp.py
```

## Validation performed on 2026-10-27

- Docker image build succeeded; TensorFlow CPU reports 2.22.0-rc0; model, scaler,
  feature list and offline 10% thresholds load successfully inside the container.
- Syntax and five regression tests passed. Artifact/offline script SHA256 hashes
  were unchanged throughout deployment checks.
- Dry-run replay used the recorded CICFlowMeter CSV from 2026-10-26, not a new
  live capture: 1,407 eligible flows, 663 PASS, 740 LIMIT, 4 BLOCK; score range
  0.0004913195735–1.0; no missing/invalid feature skips. No model quality claim is
  made from these counts.
- A temporary detector container replayed recorded flows to exercise actual
  nftables: LIMIT score 0.002371801529, BLOCK score 0.04759081453, PASS score
  0.001886101905. LIMIT rule, escalation and TTL removal were verified using nft.
  A separate replay verified SIGTERM cleanup while BLOCK was still active.
- After both enforcement checks, `nft list tables` returned only `table ip nat`,
  identical to the initial table listing; `inet ddos_guard` was absent.
- No new traffic was generated. Continuous live traffic remains untested because
  no lab services or updating `/tmp/cic_live_current_flows.csv` were present.
  Temporary validation containers exited and were removed.
