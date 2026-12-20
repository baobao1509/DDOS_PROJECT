"""TEST ONLY adapter. Real nft helpers, real controller TTL loop, synthetic scores.

Input is stdin JSON in a disposable container with no production state mounts.
The whitelist is scoped to the separate internal test network allocated by Docker.
"""
import argparse
import ipaddress
import json
from pathlib import Path
import sys

sys.path.insert(0, '/sut')
import live_controller as c


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--subnet', required=True)
    args = parser.parse_args()
    c.LAB_NETWORK = ipaddress.ip_network(args.subnet)
    operation = json.loads(sys.stdin.read())
    if operation['op'] == 'rule':
        c.apply_source_rule(operation['source'], operation['action'])
    elif operation['op'] == 'remove':
        c.remove_source_rule(operation['source'])
    elif operation['op'] == 'controller':
        features = [f'fixture_{i}' for i in range(65)]
        c.load_mlp = lambda _: (None, None, features, .1, .2)
        c.predict_scores = lambda model, scaler, frame: frame[features[0]].to_numpy()
        path = Path('/tmp/security_sensor.csv')
        path.write_text(','.join(['Flow ID','Timestamp','Src IP','Dst Port','Flow Duration']+features)+'\n')
        sys.argv = ['security-lab-controller','--csv',str(path)]
        c.main()
    else:
        raise ValueError('Unsupported test operation')


if __name__ == '__main__': main()
