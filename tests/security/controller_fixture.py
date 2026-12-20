"""TEST ONLY process: simulated MLP scores; real controller loop/signal handling.

Never imported by normal mode. CSV/state are supplied only by security fixtures.
"""
import argparse
import json
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'docker/detector'))
import live_controller as c

FEATURES = [f'fixture_{i}' for i in range(65)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--csv', required=True)
    parser.add_argument('--calls')
    args = parser.parse_args()
    if args.calls:
        def fake_run(command, **kwargs):
            with open(args.calls, 'a') as handle:
                handle.write(json.dumps(dict(command=command, input=kwargs.get('input'))) + '\n')
            return SimpleNamespace(returncode=0)
        c.subprocess.run = fake_run
    c.load_mlp = lambda _: (None, None, FEATURES, .1, .2)
    c.predict_scores = lambda model, scaler, frame: frame[FEATURES[0]].to_numpy()
    sys.argv = ['security-controller-fixture', '--csv', args.csv, '--report']
    c.main()


if __name__ == '__main__':
    main()
