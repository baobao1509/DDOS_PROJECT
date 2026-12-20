"""Bounded tail reader for CICFlowMeter's one-physical-line-per-flow CSV.

Does not rescan history. Incomplete writes are retained until newline; rotation
and truncation reopen the stream. No feature values are synthesized.
"""
import csv
from pathlib import Path


class CSVStream:
    def __init__(self, path, skip_existing=True, max_rows=128, max_bytes=262144):
        self.path = Path(path)
        self.max_rows, self.max_bytes = max_rows, max_bytes
        self.columns = None
        self.identity = None
        self.offset = 0
        self.pending = b''
        self.discard_fragment = False
        self.bytes_read = 0
        self.invalid_rows = 0
        self.resets = 0
        # Only files present at startup are skipped. Files created later are new.
        if self.path.exists():
            self._open_generation(skip_existing)

    def _open_generation(self, skip_existing=False):
        with self.path.open('rb') as stream:
            stat = stream.fileno()
            import os
            info = os.fstat(stat)
            self.identity = (info.st_dev, info.st_ino)
            self.columns = None
            self.pending = b''
            self.offset = 0
            self.discard_fragment = False
            header = stream.readline(65537)
            if len(header) > 65536:
                raise ValueError('CSV header vượt 64 KiB')
            if not header.endswith(b'\n'):
                return  # writer has not finished the header yet
            self.columns = next(csv.reader([header.decode('utf-8-sig').rstrip('\r\n')]))
            if not self.columns or len(set(self.columns)) != len(self.columns):
                raise ValueError('CSV header rỗng hoặc trùng tên cột')
            self.offset = stream.tell()
            if skip_existing:
                stream.seek(0, 2)
                self.offset = stream.tell()
                if self.offset:
                    stream.seek(-1, 2)
                    self.discard_fragment = stream.read(1) != b'\n'

    def poll(self):
        info = self.path.stat()  # caller reports missing file; retry next poll
        identity = (info.st_dev, info.st_ino)
        if self.identity != identity or info.st_size < self.offset:
            if self.identity is not None:
                self.resets += 1
            self._open_generation()
        if self.columns is None:
            self._open_generation()
            if self.columns is None:
                return []
        if b'\n' not in self.pending:
            with self.path.open('rb') as stream:
                import os
                actual = os.fstat(stream.fileno())
                if (actual.st_dev, actual.st_ino) != self.identity:
                    return []  # replaced between stat/open; reopen next poll
                stream.seek(self.offset)
                chunk = stream.read(self.max_bytes)
                self.offset += len(chunk)
                self.bytes_read += len(chunk)
                self.pending += chunk
        records = []
        processed = 0
        while b'\n' in self.pending and processed < self.max_rows:
            raw, self.pending = self.pending.split(b'\n', 1)
            processed += 1
            if self.discard_fragment:
                self.discard_fragment = False
                continue
            if not raw.strip():
                continue
            try:
                values = next(csv.reader([raw.decode('utf-8').rstrip('\r')], strict=True))
                if values == self.columns:
                    continue  # exporter may repeat the identical header
                if len(values) != len(self.columns):
                    raise ValueError('Sai số cột')
                records.append(dict(zip(self.columns, values)))
            except (UnicodeDecodeError, csv.Error, ValueError):
                self.invalid_rows += 1
        if len(self.pending) > self.max_bytes and b'\n' not in self.pending:
            self.pending = b''
            self.discard_fragment = True
            self.invalid_rows += 1
        return records

    @property
    def has_backlog(self):
        if b'\n' in self.pending:
            return True
        try:
            return self.path.stat().st_size > self.offset
        except FileNotFoundError:
            return False
