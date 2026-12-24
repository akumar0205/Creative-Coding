# Sketches

One folder per sketch. Each folder holds its code and its PNG/SVG
outputs together. New sketches use py5 class mode (a `py5.Sketch`
subclass; see [AGENTS.md](AGENTS.md)). To run one, see [AGENTS.md](AGENTS.md) for the
environment setup, then from this directory:

```bash
./run.sh <folder>/<file>.py
```

| Folder | Code | PNG | SVG | Notes |
|---|---|---|---|---|
| [asanoha](asanoha/) | [asanoha.py](asanoha/asanoha.py) | [asanoha_full.png](asanoha/asanoha_full.png) | [asanoha_lines.svg](asanoha/asanoha_lines.svg) | fifty fine dense lace napkins in flat colours by row (5x10 grid) on cream textured paper, sized for 30x40in MPix giclee (7200x9600 PNG), each draped differently over an invisible ball, side view (5x5 swell field in the fabric) |
| [blossoms](blossoms/) | [blossoms.py](blossoms/blossoms.py) | [blossoms.png](blossoms/blossoms.png) | [blossoms.svg](blossoms/blossoms.svg) | Helper `extract_rose_outlines.py`; input `rose.jpeg`; preview PNGs also in folder |
| [buffer_demo](buffer_demo/) | [buffer_demo.py](buffer_demo/buffer_demo.py) | [buffer_demo.png](buffer_demo/buffer_demo.png) | [buffer_demo.svg](buffer_demo/buffer_demo.svg) | Buffer-technique demo |
| [clipping](clipping/) | [py5_test.py](clipping/py5_test.py) | [circle_grid.png](clipping/circle_grid.png) | [circle_grid.svg](clipping/circle_grid.svg) | Site title: Planets. Code writes the SVG only |
| [diffusion](diffusion/) | [diffusion.py](diffusion/diffusion.py) | [diffusion_full.png](diffusion/diffusion_full.png) | [diffusion_grid.svg](diffusion/diffusion_grid.svg) | |
| [halo](halo/) | [halo.py](halo/halo.py) | [halo_full.png](halo/halo_full.png) | [halo.svg](halo/halo.svg) | Site title: Halo |
| [life_noise](life_noise/) | [life_noise.py](life_noise/life_noise.py) | [life_noise.png](life_noise/life_noise.png) | [life_noise.svg](life_noise/life_noise.svg) | Site title: Game of Life. Also `life_noise_small.png` |
| [masking](masking/) | [masking.py](masking/masking.py) | [blue_circle_lines_full.png](masking/blue_circle_lines_full.png) | [blue_circle_lines_only.svg](masking/blue_circle_lines_only.svg) | Site title: Isolation |
| [pat](pat/) | [pat.py](pat/pat.py) | [waves_full.png](pat/waves_full.png) | [waves_lines.svg](pat/waves_lines.svg) | |
| [pattern_study](pattern_study/) | [pattern_study.py](pattern_study/pattern_study.py) | [pattern_full.png](pattern_study/pattern_full.png) | [pattern_lines.svg](pattern_study/pattern_lines.svg) | `pattern_lines.svg` is near-empty (0 paths); see Cleanup notes |
| [sage_green](sage_green/) | [sage_green.py](sage_green/sage_green.py) | [sage_green_full.png](sage_green/sage_green_full.png), [sage_green_web.png](sage_green/sage_green_web.png) | — | Site title: Seven Eyed Lamb. PNG only by design; `_print`/`_web` code variants |
| [waterfall](waterfall/) | [waterfall.py](waterfall/waterfall.py) | — | — | Empty placeholder, no outputs yet |

## Cleanup notes

Nothing was deleted. Stray files that used to sit in this root
folder were moved into their sketch folders:

- `pattern_full.png`, `pattern_lines.svg` → [pattern_study](pattern_study/)
- `blue_circle_lines_full.png`, `blue_circle_lines_only.svg` →
  [masking/_root_duplicates](masking/_root_duplicates/). These were
  byte-identical duplicates of the masking copies, which stay put.
- `halo.svg` → [halo/root_halo.svg](halo/root_halo.svg). Near-empty
  stray (0 paths); the real halo vector is `halo/halo.svg`.
- `waterfall.py` → [waterfall/waterfall.py](waterfall/waterfall.py)

`masking`, `pattern_study`, `buffer_demo`, `clipping`, and the
[new_sketch.sh](new_sketch.sh) template now save outputs with
`SCRIPT_DIR` joins (the same pattern as `blossoms` and `pat`), so
running them from this root folder no longer drops output files here.

Known quirks:

- `pattern_lines.svg` has 0 paths. If you need that vector, check
  where recording starts in `pattern_study.py`.
- `clipping/py5_test.py` saves SVG only (`py5.size(..., py5.SVG, ...)`).
  The PNG in that folder came from elsewhere.
- `sage_green` saves PNG only, by design.

## Not sketches

- [skills/create-a4-sketch](skills/create-a4-sketch/) — template tooling.
- `.venv/` — virtual environment. `.opencode/` — editor tooling.
- Root docs and scripts: [AGENTS.md](AGENTS.md) (dev guide),
  [README.txt](README.txt) and [SETUP.txt](SETUP.txt) (setup),
  [run.sh](run.sh), [new_sketch.sh](new_sketch.sh).
