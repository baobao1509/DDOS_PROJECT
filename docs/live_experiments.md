# First-response measurement in the lab

T0/T1/T2 use Unix `time.time_ns()` in containers on the same Docker host. T0 is
sampled immediately before atomic marker publication and the first TCP connect;
marker publication overhead is included and separately reported. T1 is sampled
immediately after the first matching MLP LIMIT/BLOCK decision. T2 is sampled
immediately after nftables successfully returns. No CICFlowMeter duration,
dataset Timestamp or inference runtime substitutes for these timestamps.

The current generator uses the user's supplied pattern: 10 bursts of 20
sequential TCP connections, 100 bytes per connection, timeout 0.2 seconds, then
sleep(1) after each burst. It attempts at most 200 connections. Total wall time
can exceed 10 seconds because connection attempts/timeouts add to the sleeps.
The first experiment recorded below used the earlier paced 50-connection pattern. No model feedback adjusts this pattern. It resolves
only `ddos-detector:9090` and refuses addresses outside 172.24.0.0/16. Ports are
reserved before T0 and must not occur in the existing capture for this source.
The marker includes these source ports and target IP to distinguish the
experiment from old flows. These ports are correlation metadata, not MLP inputs.

Compose adds writable marker storage to the attacker and a separate results
path to the detector; `/models` stays read-only. For the initial volume change,
stop the previous controller with Ctrl+C and check `nft list tables` before
`docker compose up -d --no-deps attacker detector`. No image rebuild is required.

Run from project root, using separate terminals where needed:

1. Listener, only if :9090 is absent:
   `docker compose exec -d detector python -u lab_listener.py`
2. CICFlowMeter was already running and its snapshot updated after the listener
   preflight. If it needs restarting, the project's documented GUI command is
   `cd tools/CICFlowMeter && sudo ./gradlew execute` using its existing Java
   environment. In the GUI, select the existing lab capture interface and start
   capture. Do not use `cfm` here: that command processes offline PCAP files.
   Verify `/tmp/cic_live_current_flows.csv` and `/tmp/cic_live_snapshot.log` update
   on traffic. Snapshot writes are packet-driven, so silence alone is not proof
   the capture stopped. Do not modify feature logic to change this behavior.
3. Controller (one enforcing controller only):
   `docker compose exec detector python -u live_controller.py --measure-experiments`
4. After startup, with no guard already active, run exactly once:
   `docker compose exec -T attacker python /app/run_experiment.py`

Do not start another experiment until the first is reviewed. A leftover marker
without ended_ns needs manual inspection; the generator refuses to overwrite it.

Results append to `results/live_experiments.csv`, with nanosecond timestamps and
millisecond differences. Targets are calculated from observed timestamps:
`detection_delay_ms <= 5000`, `mitigation_ms <= 10000`. A per-experiment response
JSON claims the first decision before enforcement; later KEEP, escalation,
rollback, and restarts do not replace T1. Failed enforcement has no successful
T2 and does not get silently replaced by a later successful attempt. Measurement
with a pre-existing active guard is rejected. Dry-run cannot record real T2.

Stop the controller with Ctrl+C after observation, then run
`docker compose exec -T detector nft list tables`. The project guard must be
absent and Docker NAT retained. If there was no first response, the CSV retains
only its header (or previous successful records); an observation JSON reports
null T1/T2 and null target checks. No artificial metric row is written.

## First experiment, 2026-10-27

ID: `exp_20404e9bc8644f95a25a208d0aabe54a`.
Source `172.24.0.2`, target `172.24.0.3:9090`.
T0: `1793101563847096067` ns.
First TCP connect API call: `1793101563847491410` ns, 0.395343 ms after T0.
Workload ended: `1793101573847449754` ns.
Connections: 50 successful, 0 failed, 0 unattempted.

The controller logged three decisions, all PASS, with scores
0.0001444938971, 0.0001508612913, 0.0001468559494. No LIMIT/BLOCK was observed.
Therefore T1/T2, detection delay, mitigation time, total response time and their
PASS/FAIL target comparisons are unavailable for this experiment. Only one
experiment was run; neither traffic nor thresholds were tuned to force a result.
The marker/archive, controller.log and observation report are under
`results/live_experiments`. The CSV has a header and no response rows.
After SIGINT, `nft list tables` showed only `table ip nat`, with no ddos_guard.
The controller was stopped; the listener remains running.

This is not a measured success against the delay targets. Short completed flows
may be absent between snapshot/poll intervals; 50 successful connections do not
imply 50 model decisions. The MLP was trained on completed CIC-DDoS2019 flows;
offline accuracy does not transfer automatically to partial-flow snapshots.
That historical run used the single-attacker firewall. The current multi-source
version uses per-IP chains and TTLs; see multi_source_demo.md. TTL remains 10
seconds and the per-source LIMIT/BLOCK policy is retained.

## Running the supplied burst workload

Stop the existing controller with Ctrl+C and verify `nft list tables` before
starting the updated controller with `--measure-experiments`. Do not run the old
inline `docker exec ... python -c` command in parallel: it does not publish a
marker. Instead run `docker compose exec -T attacker python /app/run_experiment.py`
exactly once. No Docker rebuild/recreation is needed for these Python-only edits.
The controller now logs source port and destination with each decision, plus
`MEASUREMENT SKIP ... reason=...` once per reason/experiment for unmatched
LIMIT/BLOCK events. A successful matching first response prints `EXPERIMENT`,
T0/T1/T2 and durations and appends a CSV row. No particular action is guaranteed.
