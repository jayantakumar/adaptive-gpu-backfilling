# SPDX-License-Identifier: MIT
"""Verify two pinned 1 MiB ranges of MIT Supercloud 202201. No rows saved."""

from collections import Counter
import csv
import hashlib
from io import StringIO
from pathlib import Path
import sys
from urllib.request import Request, urlopen


LOG = "https://mit-supercloud-dataset.s3.amazonaws.com/datacenter-challenge/202201/slurm-log.csv"
SIZE = 103_165_427
LENGTH = 1 << 20
SLICES = {
    0: "34ca129aa0fcbe02cd7d48f2de5c93aa5d18102971b5350b4bab1914bcbb088f",
    SIZE // 2: "2316163db5beeb6ba2560d9bdafa6328f0bd73fb6653813f54390767154e66ca",
}


def read_range(offset, local_path):
    if local_path:
        with Path(local_path).open("rb") as log:
            log.seek(offset)
            raw = log.read(LENGTH)
    else:
        span = f"{offset}-{offset + LENGTH - 1}"
        request = Request(LOG, headers={"Range": "bytes=" + span})
        with urlopen(request, timeout=30) as reply:
            if reply.status != 206 or reply.headers.get("Content-Range") != f"bytes {span}/{SIZE}":
                raise ValueError("Expected a bounded response to the byte-range request")
            raw = reply.read(LENGTH)
    if hashlib.sha256(raw).hexdigest() != SLICES[offset]:
        raise ValueError(f"Unexpected input at byte {offset}")
    # Drop partial lines at both ends. Check CSV structure separately below.
    begin = raw.index(b"\n") + 1 if offset else 0
    return StringIO(raw[begin:raw.rindex(b"\n")].decode("utf-8"))


def volta(value):
    # https://mit-supercloud-dataset.s3.amazonaws.com/datacenter-challenge/202201/tres-mapping.txt
    if value in ("", r"\N"):
        return None
    items = dict(item.split("=") for item in value.split(","))
    return int(items.get("1002", 0))


def summarize(local_path=None):
    fields = None
    for offset in SLICES:
        reader = csv.DictReader(read_range(offset, local_path), fieldnames=fields, strict=True)
        fields = reader.fieldnames
        if len(fields) != 29 or "time_eligible" not in fields:
            raise ValueError("Unexpected header")
        counts = Counter()
        widths = Counter()
        for row in reader:
            if None in row or None in row.values():
                raise ValueError("Truncated CSV record")
            counts["rows"] += 1
            counts["empty_gres"] += not row["gres_used"]
            counts["flag8"] += row["flags"] == "8"
            width = volta(row["tres_req"])
            if width:
                widths[width] += 1
                counts["volta_requests"] += 1
                counts["same_alloc"] += width == volta(row["tres_alloc"])
                counts["volta_flag8"] += row["flags"] == "8"
                counts["single_volta_flag8"] += width == 1 and row["flags"] == "8"
                submit, eligible, start, end = (
                    int(row["time_" + field]) for field in ["submit", "eligible", "start", "end"]
                )
                if 0 < submit <= eligible < start < end:
                    counts["waited_volta"] += 1
                    counts["waited_two_one_node"] += (
                        width == 2 and row["nodes_alloc"] == "1" and volta(row["tres_alloc"]) == 2
                    )
        print(offset, dict(counts), "Volta widths", dict(sorted(widths.items())))


if __name__ == "__main__":
    if len(sys.argv) > 2:
        raise SystemExit("Usage: python3 check_mit.py [local-slurm-log.csv]")
    summarize(*sys.argv[1:])
