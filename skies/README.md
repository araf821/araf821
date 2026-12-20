# Light on the plate

GitHub shows images without scripts, so the plate's shaders are filmed ahead of time as 10 second loops and embedded in the SVG.

- **Skies** (`skies/*.avif`) are filmed from the `.glsl` files here. Winter uses `clouds` and `aurora` for nights, `snow-light` for flurries and light snow, `snow-steady` for regular snow, and `snow-heavy` for heavy snow. The holidays use `hills` and `hills-clear`.
- **Light on the squares** follows the data, so the Refresh README workflow bakes it with `scripts/bake.py` and keeps it on the `light` branch. That branch is one commit, replaced every time. Each file is named after a hash of everything it lights: squares, colours, bulbs and snow.
- `scripts/light.py` puts both into the drawn plate. The sky can play if the matching glow is missing or slow. Reduced-motion viewers get the hand-drawn plate.

## Change a sky

```sh
pip install -r requirements.txt -r scripts/bake-requirements.txt playwright
python scripts/skies.py          # or one of them: python scripts/skies.py aurora
```

This uses your installed Chrome. Commit the new `.avif`. Keep anything that moves a whole number of turns per loop, or it will jump.

## Change the light

Edit `scripts/bake.py` and raise `METHOD` in `scripts/light.py`, so the plate asks for the new version. Colours and layout need no bump. Merging runs the workflow, which bakes it.

## If the squares don't glow

Check the function log for `no glow: ...`. If the last workflow run failed at "Bake the light", run Refresh README again.
