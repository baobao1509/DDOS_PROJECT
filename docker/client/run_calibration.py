"""Operator-controlled benign LAB observation, not automatic ground truth.

Run after starting an adaptive controller; do not run attack traffic during
initial calibration. Keeps the normal client's payload and 2-second spacing.
"""
import argparse
import csv
import fcntl
import ipaddress
import json
from pathlib import Path
import socket
import time
import uuid


def save(path, data):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(data, indent=2), encoding='utf-8')
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--requests', type=int, default=240)
    args = parser.parse_args()
    if not 1 <= args.requests <= 2000:
        parser.error('requests phải trong 1..2000')
    directory = Path('/adapt')
    directory.mkdir(parents=True, exist_ok=True)
    with (directory/'client.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        target = socket.gethostbyname('ddos-detector')
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as route:
            route.connect((target, 9090))
            source = route.getsockname()[0]
        lab = ipaddress.ip_network('172.24.0.0/16')
        if any(ipaddress.ip_address(ip) not in lab for ip in (source, target)):
            raise RuntimeError('Chỉ dùng cho lab 172.24.0.0/16')
        existing = set()
        with Path('/host_tmp/cic_live_current_flows.csv').open(newline='') as stream:
            for row in csv.DictReader(stream):
                if row.get('Src IP') == source and row.get('Dst Port') == '9090':
                    try:
                        existing.add(int(row['Src Port']))
                    except (ValueError, TypeError):
                        pass  # incomplete concurrent tail, not an inference sample
        sockets = []
        try:
            attempts = 0
            while len(sockets) < args.requests:
                attempts += 1
                if attempts > args.requests * 50:
                    raise RuntimeError('Không đủ source port mới; chưa bắt đầu traffic')
                connection = socket.socket()
                connection.bind((source, 0))
                if connection.getsockname()[1] in existing:
                    connection.close(); continue
                connection.settimeout(1)
                sockets.append(connection)
            now = time.time_ns()
            marker = dict(run_id='benign_'+uuid.uuid4().hex,
                          label_source='operator_controlled_lab_benign',
                          source_ip=source, target_ip=target, target_port=9090,
                          source_ports=[s.getsockname()[1] for s in sockets], t0_ns=now,
                          expires_ns=now+int((args.requests*3+300)*1e9), requests=args.requests)
            archive = directory/(marker['run_id']+'.json')
            save(archive, marker); save(directory/'benign_active.json', marker)
            print(f"BENIGN LAB observation src={source} target={target}:9090; "
                  f"{args.requests} requests, interval=2s. KHÔNG chạy attacker trước ADAPT ACTIVATED.", flush=True)
            ok = failed = 0
            for i, connection in enumerate(sockets):
                try:
                    connection.connect((target, 9090))
                    connection.sendall(b'normal lab request\n')
                    ok += 1
                except OSError:
                    failed += 1
                finally:
                    connection.close()
                if (i+1) % 10 == 0 or i == len(sockets)-1:
                    print(f'BENIGN {i+1}/{args.requests}: connected={ok}, failed={failed}', flush=True)
                time.sleep(2)
            marker.update(ended_ns=time.time_ns(), connection_success=ok, connection_fail=failed)
            save(archive, marker); save(directory/'benign_active.json', marker)
            print('Observation complete. Xem status controller; không tự ép activate nếu bị reject.', flush=True)
        finally:
            for connection in sockets:
                connection.close()


if __name__ == '__main__':
    main()
