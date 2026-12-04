#!/usr/bin/env python3
"""Copy the built poster to the grader's output directory and check it."""

import os
import shutil
import sys


MAX_BYTES = 1048576
MAX_SIDE = 1024


def jpeg_size(data):
    position = 2
    sof_markers = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                   0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
    while position + 9 < len(data):
        if data[position] != 0xFF:
            position += 1
            continue
        while position < len(data) and data[position] == 0xFF:
            position += 1
        if position >= len(data):
            break
        marker = data[position]
        position += 1
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            continue
        if position + 2 > len(data):
            break
        segment_length = int.from_bytes(data[position:position + 2], "big")
        if marker in sof_markers and position + 7 <= len(data):
            height = int.from_bytes(data[position + 3:position + 5], "big")
            width = int.from_bytes(data[position + 5:position + 7], "big")
            return width, height
        if segment_length < 2:
            break
        position += segment_length
    return None


def main():
    source = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    destination = os.path.join(output_dir, "entry.png")
    try:
        os.makedirs(output_dir, exist_ok=True)
        shutil.copyfile(source, destination)
    except OSError as error:
        print(f"copy failed: {error}", file=sys.stderr)
        return

    try:
        with open(destination, "rb") as handle:
            data = handle.read()
    except OSError as error:
        print(f"read failed: {error}", file=sys.stderr)
        return

    problems = []
    if len(data) > MAX_BYTES:
        problems.append(f"file is {len(data)} bytes; limit is {MAX_BYTES}")

    dimensions = None
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        if len(data) >= 24 and data[12:16] == b"IHDR":
            dimensions = (int.from_bytes(data[16:20], "big"),
                          int.from_bytes(data[20:24], "big"))
        else:
            problems.append("invalid PNG header")
    elif data.startswith(b"\xff\xd8\xff"):
        dimensions = jpeg_size(data)
        if dimensions is None:
            problems.append("invalid JPEG frame header")
    else:
        problems.append("not a PNG or JPEG")

    if dimensions and (dimensions[0] > MAX_SIDE or dimensions[1] > MAX_SIDE):
        problems.append(f"image is {dimensions[0]}x{dimensions[1]}; limit is {MAX_SIDE}x{MAX_SIDE}")

    for problem in problems:
        print(problem, file=sys.stderr)


if __name__ == "__main__":
    main()
