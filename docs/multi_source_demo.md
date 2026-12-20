# Two-source live demo

The model/scaler/65 features/offline thresholds are unchanged. Traffic roles are
workload descriptions, not labels supplied to the MLP. PASS/LIMIT/BLOCK are
observed results, never forced.

Compose services in the lab:

- `attacker` (`ddos-attacker`): existing burst workload, marker/T0 and measurement.
- `client` (`ddos-client`): a different IP, one small connection every 2 seconds,
  15 attempts, 1-second timeout. This is a normal-workload candidate, not a promise
  that the MLP will PASS it. Successful connect is not a model classification.
- `detector`: existing listener :9090, MLP controller and nftables.

Create/start the additional client from project root:

```bash
docker compose up -d --no-deps client
```

Python files are bind-mounted; no image rebuild is required. Keep the current
CICFlowMeter live capture running on the lab interface. If the listener is absent:

```bash
docker compose exec -d detector python -u lab_listener.py
```

Stop any older controller with Ctrl+C first. Only one controller may enforce in
the detector namespace. In terminal 1:

```bash
docker compose exec detector python -u live_controller.py --measure-experiments
```

In terminal 2, start the normal candidate:

```bash
docker compose exec -T client python -u /app/run_normal.py
```

While it runs, in terminal 3, run exactly one burst experiment:

```bash
docker compose exec -T attacker python -u /app/run_experiment.py
```

Controller DECISION logs identify source IP/port, score and action. In the
current lab, attacker is 172.24.0.2, client 172.24.0.4, detector 172.24.0.3;
confirm addresses if containers/networks are recreated. The role/name does not
override any score. Only flows belonging to the attack experiment's marker
contribute to T0/T1/T2. The normal client does not overwrite that marker.

Observe actual rules in another terminal:

```bash
docker compose exec -T detector nft list table inet ddos_guard
```

Each IP has its own hooked input chain, e.g. `src_172_24_0_2`, its own LIMIT rate
bucket (5/second burst 5), and a 10-second controller TTL. Source-IP matches keep
an unrelated source out of the rule. Adding/escalating/expiring one source never
flushes another source's chain. A batch update is atomic; failed escalation keeps
the previous rule intact. PASS does not immediately downgrade an active rule.

```bash
python scripts/show_live_experiments.py
```

This displays the latest measured attack experiment, not an aggregate classification
for all sources. Flow snapshots may be missed or shift from completed-flow
training data. Observed decisions are not ground-truth accuracy measurements.

After the traffic finishes, allow TTL rollback, then stop the controller with
Ctrl+C and verify:

```bash
docker compose exec -T detector nft list tables
```

`inet ddos_guard` must be absent. Docker `ip nat` must remain. Table-wide deletion
is reserved for startup/exit of the single owning controller; per-source changes
and TTL expiry only operate on that source's chain.

## Validation on 2026-10-27

Six controller regression tests (including independent TTL expiry), four
measurement tests and one workload test passed. A separate temporary detector
container exercised actual nftables for two IPs: adding B preserves A, escalating
A preserves B, deleting A preserves B, and a deliberately invalid transaction
leaves existing rules unchanged. Final cleanup preserved Docker NAT.

One live two-source demo was run with the original offline artifacts unchanged:

- Client 172.24.0.4: 15 connection successes, 0 failures. One captured/controller
  flow was PASS, score 0.0001451242279. This is not a claim that every connection
  was classified; short flows may be missed by snapshots/polling.
- Attacker 172.24.0.2: one fixed experiment, 120 connection successes, 80 failures.
  First response BLOCK, score 0.9999955892562866.
- Experiment exp_7ee3006e807242049d7f8c1033202680:
  detection 1929.806907 ms; mitigation 4.147886 ms; total 1933.954793 ms.
  Both timing targets passed for this experiment only.
- TTL rollbacks were logged for attacker only; the client continued connecting.
- Controller was stopped using SIGINT. `nft list tables` returned `table ip nat`
  only; no ddos_guard remained. Containers and listener remain available.

Logs: results/live_experiments/multi_source_controller.log,
multi_source_normal.log and multi_source_attack.log. Timing results appended to
results/live_experiments.csv. No traffic/model/threshold tuning followed the run.

## Completed short-flow export fix

The live worker now also appends completed flows (packetCount > 1) immediately
from its existing onFlowGenerated callback. The original feature serializer is
reused without changing flow construction or feature calculations. Partial
snapshots remain enabled. The controller deduplicates by Flow ID, Timestamp and
a digest of the actual 65 input values, so a completed vector is not discarded
merely because it has the same duration as an earlier partial snapshot. Invalid
vectors still skip inference with source/feature details; no zero-fill is used.

The modified Java code must be loaded into a new CICFlowMeter process: restarting
only the Python controller is insufficient. Close the old GUI and, from the
project root, run the existing GUI task with the separate build output:

```bash
(cd tools/CICFlowMeter && sudo env JAVA_HOME=/usr/lib/jvm/java-8-openjdk-amd64 ./gradlew -I live-build.gradle execute)
```

The separate build-live directory avoids overwriting the older build artifacts
owned by another user. Select the same lab interface in the GUI and start capture.
Do not leave two capture workers writing the same CSV. Then restart the Python
controller and run the normal and attack workloads as documented above. The new
export increases flow visibility; it does not guarantee PASS for the normal role.

Validation: Java 8 build succeeded; CompletedFlowExportCheck verified that a
short flow ending with RST is exported without any preceding snapshot, matches
the original vector, has one CSV header and is not re-exported as a current flow.
Seven controller tests passed, including same-duration/different-vector handling.
Live validation of this fix awaits restart of the existing GUI/capture process.

## Report display

For a concise presentation, stop the previous controller and run:

```bash
docker compose exec detector python -u live_controller.py --measure-experiments --report
```

This prints a cumulative per-IP snapshot table about every 5 seconds when data
changes: latest score/action, actual active rule, PASS/LIMIT/BLOCK counts and
invalid-input skips. Counts are model snapshots, not unique connections or
accuracy metrics. A PASS snapshot does not remove an unexpired LIMIT/BLOCK rule;
the two columns are deliberately separate. Repeated DECISION/KEEP, expected
measurement skips and individual invalid-input lines are hidden in this mode;
skips remain counted. Enforcement, escalation, rollback, errors and first-response
metrics (including FAIL targets) remain visible. Full nanosecond values stay in
CSV/JSON; omit --report to inspect technical details, or use --verbose for every
snapshot. No model, inference, calibration or firewall policy changes are made.

## Incremental input and batched inference

The Python controller now seeks to the end of an existing capture at startup,
reads only appended complete CSV lines, and scores batches of up to 128 rows.
New files created after startup are read from their beginning. Incomplete final
lines wait for the next write. File replacement and detected truncation reopen
the stream and emit a warning. Malformed lines are counted/logged, never filled
with zero. This reader assumes CICFlowMeter's one physical line per flow format.
It supports append-only files and detected rotation/truncation, not arbitrary
in-place edits of historical CSV rows.

Startup history is ignored as before, but without loading/hash-checking the full
history. The duplicate-snapshot cache is bounded to 100,000 entries; sufficiently
old evicted snapshots can be reconsidered if the exporter emits them again.
Raw invalid rows still skip inference. Scaler/model, feature order, strict
threshold comparisons, per-source enforcement and TTL values are unchanged.

While there is unread data, the controller drains bounded batches immediately;
otherwise it waits 100 ms. TTL expiry is checked between batches. This is an
incremental file handoff, not a socket/message broker and not a hard realtime
guarantee. It avoids another Java rebuild for this optimization.

Stop the older controller with Ctrl+C, verify cleanup, then use the same command:

```bash
docker compose exec detector python -u live_controller.py --measure-experiments --report
```

On shutdown the PERFORMANCE line reports new input rows/bytes, actual decisions,
batch count, CSV read/parse time and inference time. These diagnostic totals are
not T0→T1 detection delay. Model calls may have small floating-point differences
between single-row and batch execution; the strict policy does not add an epsilon.
The recorded benchmark used 384 actual test rows (63 benign, 321 attack), found
maximum score difference 1.63e-9 and no decision mismatches on that sample. This
is a limited equivalence check, not a new accuracy evaluation.

The technical benchmark is saved as results/streaming_benchmark.json. It includes
first-call overhead in the single-row timing, so the speed ratio is illustrative
rather than a warmed-up throughput guarantee. Full live detection delay must be
measured again with the experiment marker. False-positive reduction has not been
claimed: the decision thresholds and MLP remain unchanged.
