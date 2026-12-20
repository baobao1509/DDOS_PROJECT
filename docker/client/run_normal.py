
"""Bounded normal-workload candidate, one connection every 2 seconds.

The role is not a model label: MLP can still LIMIT/BLOCK these flows.
"""
import ipaddress
import socket
import time

HOST, PORT = 'ddos-detector', 9090

def main():
    target = socket.gethostbyname(HOST)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as route:
        route.connect((target, PORT))
        source = route.getsockname()[0]
    lab = ipaddress.ip_network('172.24.0.0/16')
    if ipaddress.ip_address(source) not in lab or ipaddress.ip_address(target) not in lab:
        raise RuntimeError('Chỉ chạy trong mạng lab 172.24.0.0/16')
    print(f'NORMAL WORKLOAD candidate src={source} dst={target}:{PORT}', flush=True)
    ok = failed = 0
    for i in range(15):
        try:
            with socket.create_connection((target, PORT), timeout=1) as connection:
                connection.sendall(b'normal lab request\n')
            ok += 1
            print(f'NORMAL request={i+1} connected (đây không phải MLP action)', flush=True)
        except OSError as exc:
            failed += 1
            print(f'NORMAL request={i+1} failed={exc}', flush=True)
        time.sleep(2)
    print(f'NORMAL complete success={ok} failed={failed}', flush=True)

if __name__ == '__main__':
    main()
