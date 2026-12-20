"""One bounded lab experiment using the user-provided workload: 10 bursts of 20.

Fixed workload; no model feedback, threshold tuning or automatic retry experiment.
T0 is Unix time_ns immediately before publishing the marker and starting traffic.
Marker publication/startup overhead is included in the measured delay.
"""
import csv
import fcntl
import ipaddress
import json
from pathlib import Path
import socket
import time
import uuid

TARGET = "ddos-detector"
PORT = 9090
BURSTS = 10
CONNECTIONS_PER_BURST = 20
SOCKET_TIMEOUT_SECONDS = 0.2
PAYLOAD = b"X" * 100
DIRECTORY = Path("/experiments")
SNAPSHOT = Path("/host_tmp/cic_live_current_flows.csv")
LAB_NETWORK = ipaddress.ip_network("172.24.0.0/16")


def run_workload(sockets, target_ip):
    # Same pattern as the user's command: 20 sequential attempts, then sleep(1).
    # Timeouts add to wall time, so this is 10 bursts, not exactly 10 wall seconds.
    successes = failures = 0
    first_connect_ns = None
    for sec in range(BURSTS):
        ok = failed = 0
        for index in range(CONNECTIONS_PER_BURST):
            sock = sockets[sec * CONNECTIONS_PER_BURST + index]
            try:
                if first_connect_ns is None:
                    first_connect_ns = time.time_ns()
                sock.connect((target_ip, PORT))
                sock.sendall(PAYLOAD)
                ok += 1
            except OSError:
                failed += 1
            finally:
                sock.close()
        successes += ok
        failures += failed
        print('second', sec + 1, 'success', ok, 'failed', failed, flush=True)
        time.sleep(1)
    return successes, failures, first_connect_ns


def main():
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    # One generator at a time; the active marker also carries an explicit end.
    with (DIRECTORY / "generator.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        active = DIRECTORY / "active.json"
        if active.exists():
            previous = json.loads(active.read_text())
            if "ended_ns" not in previous:
                raise RuntimeError("Marker trước chưa kết thúc; kiểm tra experiment đó trước khi chạy mới")
        target_ip = socket.gethostbyname(TARGET)
        # UDP connect selects route/source without sending a packet.
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as route:
            route.connect((target_ip, PORT))
            source_ip = route.getsockname()[0]
        if ipaddress.ip_address(source_ip) not in LAB_NETWORK or ipaddress.ip_address(target_ip) not in LAB_NETWORK:
            raise RuntimeError("Chỉ chạy trong lab 172.24.0.0/16")
        # Reserve new source ports absent from the existing CSV. These are only
        # correlation metadata, never additional inputs to the MLP.
        with SNAPSHOT.open(newline="") as stream:
            existing_ports = {int(row["Src Port"]) for row in csv.DictReader(stream)
                              if row["Src IP"] == source_ip and int(row["Dst Port"]) == PORT}
        sockets = []
        try:
            while len(sockets) < BURSTS * CONNECTIONS_PER_BURST:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.bind((source_ip, 0))
                if sock.getsockname()[1] in existing_ports:
                    sock.close()
                    continue
                sock.settimeout(SOCKET_TIMEOUT_SECONDS)
                sockets.append(sock)
            experiment_id = "exp_" + uuid.uuid4().hex
            marker = {
                "experiment_id": experiment_id, "source_ip": source_ip,
                "target_ip": target_ip, "target_port": PORT,
                "source_ports": [s.getsockname()[1] for s in sockets],
                "workload": "user_provided_20_connections_then_sleep_1s",
                "bursts": BURSTS, "connections_per_burst": CONNECTIONS_PER_BURST,
                "socket_timeout_seconds": SOCKET_TIMEOUT_SECONDS, "payload_bytes": len(PAYLOAD),
                "clock": "Unix time.time_ns, containers on same Docker host",
            }
            # No network traffic occurs before T0. Atomic replace makes the
            # marker visible in full, before the first TCP connect.
            t0_ns = time.time_ns()
            marker["t0_ns"] = t0_ns
            archive = DIRECTORY / f"{experiment_id}.marker.json"
            temporary = DIRECTORY / f"{experiment_id}.tmp"
            temporary.write_text(json.dumps(marker, indent=2), encoding="utf-8")
            temporary.replace(active)
            archive.write_text(json.dumps(marker, indent=2), encoding="utf-8")
            successes, failures, first_connect_ns = run_workload(sockets, target_ip)
            marker.update(ended_ns=time.time_ns(), first_connect_ns=first_connect_ns,
                          connection_success=successes, connection_fail=failures)
            temporary.write_text(json.dumps(marker, indent=2), encoding="utf-8")
            temporary.replace(active)
            archive.write_text(json.dumps(marker, indent=2), encoding="utf-8")
            print(json.dumps(marker, indent=2), flush=True)
            print(f"CONNECTIONS success={successes} fail={failures}; unattempted={len(sockets)-successes-failures}")
            print(f"T0→first connect API overhead={(first_connect_ns-t0_ns)/1e6:.6f} ms")
            print("Chỉ một experiment; không tự chạy lại nếu không có LIMIT/BLOCK.")
        finally:
            for sock in sockets:
                sock.close()


if __name__ == "__main__":
    main()
