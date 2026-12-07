"""Entry program for 'Astral Age Sprint: One Minute of Star Magic'.

Copies the entry's keyframes sheet (keyframes.jpg, the 8-still contact
sheet of video.mp4 made with the ffmpeg commands in RULES.txt) to
/output/entry.png and prints that path. Standard library only.

Before copying, it verifies the sheet against the gate in RULES.txt
(JPEG/PNG, at most 1024x1024 pixels and 1,048,576 bytes) by reading the
JPEG header, so a bad sheet fails loudly here instead of at the gate.
"""
import os
import shutil
import struct

MAX_BYTES = 1_048_576
MAX_DIM = 1024


def jpeg_size(path):
    """Return (width, height) of a JPEG by scanning its SOF markers."""
    with open(path, "rb") as f:
        data = f.read(2)
        if data != b"\xff\xd8":
            raise ValueError("keyframes.jpg is not a JPEG")
        while True:
            marker = f.read(2)
            if len(marker) < 2 or marker[0] != 0xFF:
                raise ValueError("no SOF marker found in keyframes.jpg")
            code = marker[1]
            if code in (0xC0, 0xC1, 0xC2):
                f.read(2)  # segment length
                f.read(1)  # sample precision
                h, w = struct.unpack(">HH", f.read(4))
                return w, h
            length = struct.unpack(">H", f.read(2))[0]
            f.seek(length - 2, 1)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "keyframes.jpg")
    size = os.path.getsize(src)
    if size > MAX_BYTES:
        raise ValueError(f"keyframes.jpg is {size} bytes, over the 1 MiB gate")
    w, h = jpeg_size(src)
    if w > MAX_DIM or h > MAX_DIM:
        raise ValueError(f"keyframes.jpg is {w}x{h}, over the 1024x1024 gate")
    out = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"), "entry.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    shutil.copyfile(src, out)
    print(out)


if __name__ == "__main__":
    main()
