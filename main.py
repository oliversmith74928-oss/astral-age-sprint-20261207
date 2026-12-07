"""Astral Age Sprint entry point.

Copies the sheet of stills (keyframes.jpg) made from video.mp4 to
$MAKEFUN_OUTPUT_DIR/entry.png and prints that path. Standard library only.
"""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "entry.png")
    src = os.path.join(HERE, "keyframes.jpg")
    shutil.copyfile(src, out)
    print(out)


if __name__ == "__main__":
    main()
