"""Entry program for 'Astral Age Sprint: One Minute of Star Magic'.

Copies the entry's keyframes sheet (keyframes.jpg, the 8-still contact
sheet of video.mp4 made with the ffmpeg commands in RULES.txt) to
/output/entry.png and prints that path. Standard library only.
"""
import os
import shutil


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"), "entry.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    shutil.copyfile(os.path.join(here, "keyframes.jpg"), out)
    print(out)


if __name__ == "__main__":
    main()
