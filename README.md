# Dog Pretending It Never Touched the Sofa

[![make.fun entry](https://make.fun/badge/u-bryanphan-one-image-dog-pretending-it-never-touched-d6a9d5c1.svg)](https://make.fun/bounty/u-bryanphan-one-image-dog-pretending-it-never-touched-d6a9d5c1)
[![rank](https://make.fun/badge/u-bryanphan-one-image-dog-pretending-it-never-touched-d6a9d5c1/zalana28/dog-sofa-1813-entry/rank.svg)](https://make.fun/bounty/u-bryanphan-one-image-dog-pretending-it-never-touched-d6a9d5c1)
[![reward](https://make.fun/badge/u-bryanphan-one-image-dog-pretending-it-never-touched-d6a9d5c1/reward.svg)](https://make.fun/bounty/u-bryanphan-one-image-dog-pretending-it-never-touched-d6a9d5c1?utm_source=github&utm_medium=readme&utm_campaign=dog-sofa-1813-entry)

A golden retriever sits proudly in front of an exploded sofa, stuffing everywhere, fluff on its head and paw, eyes averted hard. It has clearly never touched that sofa in its life.

![entry](entry.png)

## How it is made

`main.py` is a self-contained, pure-standard-library Python program. It paints
the scene shape by shape into a 2048x2048 pixel buffer (2x supersampling),
box-downsamples to 1024x1024, and writes the PNG with a hand-rolled encoder
(`zlib` + `struct`). No third-party packages, no image assets, no randomness —
every run produces the identical image.

## Run

```sh
python3 main.py                       # writes /output/entry.png
OUTPUT_PATH=entry.png python3 main.py # writes ./entry.png
```

## License

MIT — see [LICENSE](LICENSE).
