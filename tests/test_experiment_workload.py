"""Check the supplied traffic pattern without generating traffic."""
import contextlib
import importlib.util
import io
from pathlib import Path
import unittest
from unittest.mock import Mock, patch, call

spec = importlib.util.spec_from_file_location('generator', Path(__file__).resolve().parents[1] / 'docker/attacker/run_experiment.py')
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)


class WorkloadTests(unittest.TestCase):
    def test_exact_user_pattern(self):
        sockets = [Mock() for _ in range(200)]
        sockets[7].connect.side_effect = TimeoutError('unit test')
        with patch.object(g.time, 'sleep') as sleep, contextlib.redirect_stdout(io.StringIO()):
            ok, failed, first = g.run_workload(sockets, '172.24.0.3')
        self.assertEqual((ok, failed), (199, 1))
        self.assertIsInstance(first, int)
        self.assertEqual(sleep.call_args_list, [call(1)] * 10)
        for i, sock in enumerate(sockets):
            sock.connect.assert_called_once_with(('172.24.0.3', 9090))
            sock.close.assert_called_once()
            if i != 7:
                sock.sendall.assert_called_once_with(b'X' * 100)
        sockets[7].sendall.assert_not_called()


if __name__ == '__main__':
    unittest.main()
