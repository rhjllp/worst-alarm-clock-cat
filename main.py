# Wake the Cat: shipping one stubborn picture.
#
# What the judge sees, in order of how fast it reads:
#   1. a fat orange cat, dead to the world, earmuffs on, eye mask down,
#      one paw raised in a sleepy "go away" wave;
#   2. a little alarm clock in full meltdown beside the pillow —
#      sweating, bells shaking, hauling on a megaphone rope with
#      everything its tiny arms have;
#   3. the escalation ladder at its feet: trumpet, cymbal, and a bucket
#      of water it clearly does not dare to use.
# The joke is the gap between the clock's total effort and the cat's
# total indifference, so the picture carries no words at all.
#
# This program's only job is delivery: take the finished 1024x1024 PNG
# that sits next to it in the repository, prove it fits the gate
# (square, whole PNG, under one mebibyte), place it at
# /output/entry.png, and prove the placed copy is byte-identical.
# Deterministic by construction: same input file, same output bytes,
# every run, no clock, no randomness, no network, no third-party code —
# only the Python standard library, so the sandbox needs nothing extra.

import hashlib
import os
import struct

EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1024 * 1024
OUTPUT_PATH = "/output/entry.png"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def read_header(path):
    """Return (width, height) from the PNG IHDR chunk."""
    with open(path, "rb") as handle:
        header = handle.read(24)
    if len(header) < 24 or header[:8] != PNG_SIGNATURE:
        raise ValueError("entry.png does not start with a PNG signature")
    if header[12:16] != b"IHDR":
        raise ValueError("entry.png has no IHDR chunk where one belongs")
    width, height = struct.unpack(">II", header[16:24])
    return width, height


def check_gate(path):
    """Enforce the competition gate before anything is delivered."""
    width, height = read_header(path)
    if width != EXPECTED_WIDTH or height != EXPECTED_HEIGHT:
        raise ValueError(
            "picture must be %dx%d, this one is %dx%d"
            % (EXPECTED_WIDTH, EXPECTED_HEIGHT, width, height)
        )
    size = os.path.getsize(path)
    if size == 0:
        raise ValueError("entry.png is empty")
    if size > MAX_BYTES:
        raise ValueError(
            "picture is %d bytes, over the %d byte cap" % (size, MAX_BYTES)
        )
    return size


def fingerprint(path):
    """SHA-256 of a file, read in chunks so memory stays flat."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(65536)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def deliver(source, target):
    """Copy source to target atomically via a staging file."""
    folder = os.path.dirname(target)
    os.makedirs(folder, exist_ok=True)
    staging = os.path.join(folder, ".entry-staging.png")
    with open(source, "rb") as src, open(staging, "wb") as dst:
        while True:
            chunk = src.read(65536)
            if not chunk:
                break
            dst.write(chunk)
    os.chmod(staging, 0o644)
    os.replace(staging, target)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "entry.png")
    if not os.path.isfile(source):
        raise SystemExit("entry.png is missing beside main.py")
    size = check_gate(source)
    deliver(source, OUTPUT_PATH)
    if fingerprint(source) != fingerprint(OUTPUT_PATH):
        raise SystemExit("delivered copy differs from the repository file")
    print(
        "OK: %s delivered (%d bytes, %dx%d, sha256 %s)"
        % (OUTPUT_PATH, size, EXPECTED_WIDTH, EXPECTED_HEIGHT,
           fingerprint(OUTPUT_PATH)[:16])
    )


if __name__ == "__main__":
    main()
