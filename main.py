"""Hand in the front page for Thursday 3 December 2026.

The repository ships one finished picture, image.jpg: a newspaper
front page ("THE WORLD — THURSDAY 3 DECEMBER 2026") with four panels
for the day's biggest stories — the Russian strikes on Kyiv, Warren
Buffett's death at 96, the Senate passing the Epstein files bill, and
Kim Jong Un meeting Xi Jinping in Beijing.

This program's only job is to place that picture where the grader
expects it, as /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png).
It copies the bytes exactly, so every run produces the same file.

Before copying it makes sure the picture is shippable: it exists, it
is not empty, it stays under the 1 MiB cap, it is a complete JPEG
(start marker first, end marker last), and its frame header says
1024 by 1024. After copying it reads the new file back and compares
its sha256 with the source's, so a short or garbled write fails loudly
instead of handing in a broken image.

Standard library only. No network, no randomness, no arguments.
"""

import hashlib
import os
import sys

IMAGE_FILE = "image.jpg"
TARGET_FILE = "entry.png"
SIZE_LIMIT = 1024 * 1024
SIDE = 1024
CHUNK = 65536

# Start-of-frame markers that carry width and height (baseline,
# extended sequential, progressive, and lossless variants).
FRAME_MARKERS = frozenset(
    [0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
     0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF]
)


class EntryError(Exception):
    """Anything that means this entry cannot be handed in."""


def jpeg_size(blob):
    """Read (width, height) out of a JPEG byte string.

    Steps through the marker segments after the SOI marker until a
    frame marker is found. Raises EntryError when the bytes are not a
    JPEG at all, when the frame header is missing, or when a segment
    length is nonsense.
    """
    if len(blob) < 4:
        raise EntryError("image is too short to be a JPEG")
    if blob[0] != 0xFF or blob[1] != 0xD8:
        raise EntryError("image does not start with a JPEG SOI marker")

    cursor = 2
    while cursor + 9 <= len(blob):
        if blob[cursor] != 0xFF:
            cursor += 1
            continue
        marker = blob[cursor + 1]
        if marker in FRAME_MARKERS:
            height = (blob[cursor + 5] << 8) + blob[cursor + 6]
            width = (blob[cursor + 7] << 8) + blob[cursor + 8]
            return width, height
        if marker == 0xD9 or marker == 0xDA:
            raise EntryError("no JPEG frame header before image data")
        if 0xD0 <= marker <= 0xD8:
            cursor += 2
            continue
        size = (blob[cursor + 2] << 8) + blob[cursor + 3]
        if size < 2:
            raise EntryError("JPEG segment has an impossible length")
        cursor += 2 + size
    raise EntryError("no JPEG frame header found")


def load_source(path):
    """Read the shipped picture and check it is shippable."""
    if not os.path.isfile(path):
        raise EntryError("shipped image missing: " + path)
    with open(path, "rb") as handle:
        blob = handle.read()
    if not blob:
        raise EntryError("shipped image is empty: " + path)
    if len(blob) > SIZE_LIMIT:
        raise EntryError(
            "shipped image is %d bytes, over the %d byte limit"
            % (len(blob), SIZE_LIMIT)
        )
    if blob[:2] != b"\xff\xd8" or blob[-2:] != b"\xff\xd9":
        raise EntryError("shipped image is not a complete JPEG")
    width, height = jpeg_size(blob)
    if (width, height) != (SIDE, SIDE):
        raise EntryError(
            "shipped image is %d by %d, expected %d by %d"
            % (width, height, SIDE, SIDE)
        )
    return blob


def hand_in(blob, destination):
    """Write the picture out and prove the copy is exact.

    Writes in chunks, then reads the destination back in chunks and
    compares both the bytes and the sha256 digest with the source.
    """
    with open(destination, "wb") as handle:
        for offset in range(0, len(blob), CHUNK):
            handle.write(blob[offset:offset + CHUNK])

    digest = hashlib.sha256()
    copied = bytearray()
    with open(destination, "rb") as handle:
        while True:
            piece = handle.read(CHUNK)
            if not piece:
                break
            digest.update(piece)
            copied.extend(piece)
    if bytes(copied) != blob:
        raise EntryError("written file differs from the shipped image")
    written_size = jpeg_size(bytes(copied))
    if written_size != (SIDE, SIDE):
        raise EntryError(
            "written image is %d by %d, expected %d by %d"
            % (written_size[0], written_size[1], SIDE, SIDE)
        )
    if digest.hexdigest() != hashlib.sha256(blob).hexdigest():
        raise EntryError("written file sha256 does not match the source")
    return digest.hexdigest()


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    blob = load_source(os.path.join(here, IMAGE_FILE))

    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(output_dir, exist_ok=True)
    destination = os.path.join(output_dir, TARGET_FILE)

    digest = hand_in(blob, destination)
    print(
        "wrote %s (%d bytes, sha256 %s)"
        % (destination, len(blob), digest)
    )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except EntryError as problem:
        print("error: " + str(problem), file=sys.stderr)
        sys.exit(1)
