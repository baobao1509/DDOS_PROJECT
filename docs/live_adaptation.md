# Supervised live threshold adaptation (lab)

This is real threshold adaptation from newly observed live scores, not MLP
retraining and not automatic ground-truth labeling. The default controller still
uses the original offline v2 thresholds. Opt in using --adapt shadow or apply.

The normal client is trusted ONLY for a controlled lab session explicitly started
by the operator. Its calibration script reserves source ports not present in the
old capture and publishes a fresh manifest in a labels-only shared directory.
IP, source port, target IP/port, protocol, manifest creation and expiry must match.
Attacker traffic and low-scoring unknown traffic never supply training labels.
Authentication/IP identity alone would not prove benign behavior in production;
this lab label source must be replaced with independently verified feedback there.

Each learning cycle:

1. Collect >=100 unique valid snapshots from >=50 distinct flow identities.
2. Compute t_limit=P95 and t_block=P99 using linear quantiles and strict >.
3. Validate on >=100 later snapshots from >=50 OTHER flow identities, with no
   training-flow reuse. The metrics are snapshot-level, not independent-trial
   confidence bounds or per-IP accuracy estimates.
4. Reject t_block>0.5. Reject validation false block rate>1.5%, or worse than the
   original offline/current policy on the SAME validation data. No attack labels
   or attack scores optimize thresholds. Rejections are not repaired by searching
   different quantiles.
5. Save the version, hashes of model/scaler/features, sample counts, label-run
   provenance and metrics. In apply mode, use an approved version from the next
   row onward; in shadow mode it never controls nftables.
6. Continue new learning/validation cycles from newly trusted observations. The
   sample buffer is bounded to 2,000 snapshots and observation cycles expire at
   15 minutes. Accepted threshold versions do NOT expire. The active version stays
   in use until a new version passes validation or the operator requests rollback.
   Expiring an observation window never discards the active thresholds.

No attack recall guarantee follows from benign-only validation. A version can
reduce observed benign blocking while weakening attack recall. Evaluate a new,
separate attack/benign workload after activation. If benign scores overlap attack
scores or quantiles exceed the safety cap, adaptation is rejected; investigate
features/domain mismatch or retrain with labeled representative data separately.

## Initial setup and run

Stop the old controller with Ctrl+C and check the project guard is removed.
Only the client needs recreation for its new label volume:

```bash
docker compose up -d --no-deps client
```

Keep the listener :9090 and existing CICFlowMeter capture running. Start exactly
one adaptive controller, terminal 1:

```bash
docker compose exec detector python -u live_controller.py --adapt apply --measure-experiments --report
```

IMPORTANT: initial apply warmup does NOT enforce ANY source until validation
succeeds. This bootstrap is only for the controlled lab observation period, not
an unprotected production deployment. Do not run the attacker until ACTIVATED.
Shadow mode also never touches nftables and cannot produce real enforcement T2:

```bash
docker compose exec detector python -u live_controller.py --adapt shadow --report
```

Terminal 2, start the controlled benign manifest/workload AFTER the controller:

```bash
docker compose exec -T client python -u /app/run_calibration.py
```

Default: 240 sequential normal requests, same small payload as run_normal.py,
2-second spacing, 1-second timeout. Expect about 8 minutes or longer with timeouts;
this is not a high-rate generator and never tunes traffic from model results.
There may be insufficient valid data or rejected candidates; do not force approval.
Normal run_normal.py does not publish labels and will not train the adapter.

Progress appears as ADAPT LEARNING, CANDIDATE, VALIDATING, ACTIVATED or REJECTED.
After ACTIVATED, run one existing attack experiment in terminal 3:

```bash
docker compose exec -T attacker python -u /app/run_experiment.py
```

For a separate benign evaluation, run run_normal.py after calibration. It is not
added to the calibration set because its ports are not in the trusted manifest.
The first-response JSON/log includes the threshold version and values. The older
CSV schema is retained; do not mix offline-v2 and adaptive experiment results
without consulting the per-experiment policy metadata.

## Status and rollback

```bash
docker compose exec -T detector python adaptive_thresholds.py status
docker compose exec -T detector python adaptive_thresholds.py rollback-offline
```

Rollback takes effect on the next controller tick, restores offline thresholds
and pauses learning. Existing firewall rules retain their current TTL; rollback
is not a flush of unrelated rules. Resume learning explicitly:

```bash
docker compose exec -T detector python adaptive_thresholds.py resume
```

Artifacts: results/live_adapt/status.json, active.json, history.jsonl,
versions/*.json and labels/*.json. The attacker cannot write the labels volume;
the client can write only labels, not policy versions or control requests. The
controller remains the single owner of the adaptation state lock.

At the end Ctrl+C the controller; verify `docker compose exec -T detector nft list
tables` has no inet ddos_guard and still contains Docker NAT. Model/scaler,
feature definitions, offline results and per-IP firewall policy are unchanged.

A label run is also disqualified from further learning if its source is observed
under an active firewall rule: otherwise blocked/limited traffic could teach the
adapter effects of its own interventions. Start a new controlled label run after
rules expire (or a fresh lab warmup). This safeguard can leave the current version
unchanged if no more trustworthy observations are available; it does not lower
minimum sample counts or bypass validation to make progress.

## Restart using an approved version

An adaptive controller automatically loads the saved approved version on restart,
while continuing to accept fresh trusted data for future updates. If there is no
approved version yet, it starts supervised warmup. --adapt-resume is optional and
only requires that an approved version already exists:

```bash
docker compose exec detector python -u live_controller.py --adapt apply --adapt-resume --measure-experiments --report
```

Resume verifies the version file matches the active pointer, approval/validation
limits and all model/scaler/feature hashes. Threshold versions have no expiry.
Legacy expires_ns metadata in older version files is ignored. Invalid/mismatched
artifacts are refused; they do not silently replace the saved policy with offline
thresholds. Old benign manifests do
not become new training labels on resume; launch a new run_calibration.py when
fresh trusted updates are needed. Shadow approvals may be explicitly resumed in
apply mode; they are never silently promoted by a shadow controller.

## Real lab validation of the initial adaptation path

One controlled benign run completed: 240 connection attempts, 237 successful and
3 failed. The controller learned candidate adapt_1793119923404076109_9023afbe from
100 snapshots of 99 distinct benign flow identities, then approved it using 100
later snapshots of 100 OTHER benign flow identities:

- t_limit = 0.008577633230015633
- t_block = 0.023855138672520794
- Validation false BLOCK = 0%, same as offline thresholds on that group.
- Read-only replay audit of that same validation group: LIMIT-or-BLOCK goes from
  99% with offline thresholds to 5% with adaptive thresholds. This is a validation
  comparison, not a claim of generalization or unique-IP accuracy.

One subsequent attack experiment (exp_0c126fc1486e48d18666f40ea16c7ea4) produced
first BLOCK, detection 1122.586007 ms, mitigation 2.594763 ms and total 1125.18077 ms.
Both time targets passed for this one experiment. Attack results were not used to
choose thresholds. The per-experiment response JSON records the adaptive version.

The remaining benign observation after activation still included 2 BLOCK
snapshots and connection failures. Adaptation therefore has NOT eliminated
false positives. The cap/validation gate is not a production accuracy guarantee.

Artifacts include controller.log, calibration_client.log, attack_after_adapt.log,
validation_comparison.json, version JSON, labels manifest/history, and the normal
experiment CSV/response JSON. The controller was stopped after testing and
cleanup was verified separately. Newer code also excludes learning from a label
run once its source is under firewall intervention; the initial accepted version
was learned/validated during unprotected warmup, before any such intervention.
