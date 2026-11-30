"""Cutest Dog Picture Showdown entry.

Ships one AI-generated picture of a cute dog and places it where the
judge looks: ``$MAKEFUN_OUTPUT_DIR/entry.png``.

The picture is ``entry.png`` beside this file: a golden retriever puppy,
head tilted, eyes on the camera, tongue just peeking out, in warm
golden-hour light against a soft meadow bokeh. No caption, no text, no
watermark -- the dog is the whole picture.

The grader runs this program with no network, read-only repository at
``/bot`` and a writable output directory. This program only reads the
bundled image, checks it against the competition gate (a whole PNG or
JPEG, at most 1 MiB, at most 1024 x 1024 pixels) and writes it out
fresh, world-readable, so the collector can read it.
"""

import os
import sys

SOURCE_NAME = "entry.png"
OUTPUT_NAME = "entry.png"

MAX_BYTES = 1_048_576
MAX_SIDE = 1024

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPEG_MAGIC = b"\xff\xd8\xff"


def read_source() -> bytes:
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, SOURCE_NAME)
    with open(path, "rb") as handle:
        return handle.read()


def parse_png_dimensions(data: bytes) -> tuple:
    """Width and height from a PNG IHDR chunk (stdlib only)."""
    import struct

    if len(data) < 24:
        raise ValueError("PNG too short for an IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def parse_jpeg_dimensions(data: bytes) -> tuple:
    """Width and height from a JPEG start-of-frame marker (stdlib only)."""
    import struct

    pos = 2
    while pos + 9 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError("JPEG marker out of sync at offset %d" % pos)
        marker = data[pos + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack(
                ">HH", data[pos + 5:pos + 9]
            )
            return width, height
        pos += 2 + length
    raise ValueError("no JPEG start-of-frame marker found")


def check_image(data: bytes) -> tuple:
    """Return (format, width, height) or raise if the gate would fail."""
    if len(data) > MAX_BYTES:
        raise ValueError(
            "image is %d bytes, over the 1 MiB gate" % len(data)
        )
    if data[:8] == PNG_MAGIC:
        kind, dims = "PNG", parse_png_dimensions(data)
    elif data[:3] == JPEG_MAGIC:
        kind, dims = "JPEG", parse_jpeg_dimensions(data)
    else:
        raise ValueError("image is neither a whole PNG nor a whole JPEG")
    width, height = dims
    if width > MAX_SIDE or height > MAX_SIDE:
        raise ValueError(
            "image is %dx%d, over the 1024x1024 gate" % (width, height)
        )
    return kind, width, height


def main() -> int:
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    os.umask(0o022)

    data = read_source()
    kind, width, height = check_image(data)

    out_path = os.path.join(out_dir, OUTPUT_NAME)
    with open(out_path, "wb") as handle:
        handle.write(data)
    os.chmod(out_path, 0o644)

    print(
        "wrote %s (%s, %dx%d, %d bytes) to %s"
        % (OUTPUT_NAME, kind, width, height, len(data), out_path)
    )
    print("gate check passed: whole %s, <=1 MiB, <=1024x1024" % kind)
    return 0


if __name__ == "__main__":
    sys.exit(main())
