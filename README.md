# Astral Age Sprint: One Minute of Star Magic

A 30-second vertical pilot for an 80s New Age space magic fantasy series,
made entirely from scratch: every frame and every note of the soundtrack
was generated procedurally by `make_video.py` (PIL/numpy + ffmpeg) — no
borrowed footage, art, music, or characters.

A hooded traveller crosses a violet nebula beneath a chrome ring, passes a
chrome pyramid under the stars, wakes a glowing sigil portal, drifts
through a canyon of floating chrome shards, walks a bridge of light toward
a bright star — and returns, backlit by the nebula dawn.

[![Astral Age Sprint](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![Rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/oliversmith74928-oss/astral-age-sprint-20261207/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![Reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/oliversmith74928-oss/astral-age-sprint-20261207/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

## Files

- `video.mp4` — the 30 s vertical video (1080×1920, H.264 + AAC).
- `keyframes.jpg` — sheet of 8 stills from the video (the judged image).
- `make_video.py` — the program that made the video; run it to regenerate
  `video.mp4` from scratch.
- `main.py` — entry point: copies `keyframes.jpg` to
  `$MAKEFUN_OUTPUT_DIR/entry.png` and prints that path.
