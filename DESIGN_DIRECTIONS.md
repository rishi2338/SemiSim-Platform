# SemiSim visual direction study

This document records the three interface directions considered for the SemiSim redesign and the selected implementation direction.

## Direction A — Classic Modern Scientific Laboratory (selected)

**Character:** a contemporary research instrument: restrained, precise, calm and credible.

- Deep graphite / blue-green surfaces with warm ivory text.
- Muted brass and mineral-teal accents instead of neon gradients.
- Manrope for interface typography and DM Mono for technical labels.
- Fine borders, low-contrast glass surfaces, measured spacing and quiet depth.
- Motion is purposeful: chart entrances, subtle ambient movement and interactive scientific plots.

**Why it fits:** SemiSim is an educational semiconductor instrument. The interface should feel like a sophisticated lab workstation rather than a gaming dashboard.

## Direction B — Cinematic Semiconductor Observatory

**Character:** immersive, dramatic and visualization-led.

- Dark midnight canvas, spectral cyan and violet.
- Large 3D crystal views and glowing energy bands.
- Stronger ambient lighting and animated particle paths.
- Best suited to demonstrations and presentation mode.

**Trade-off:** visually striking, but too much glow and motion can compete with numerical reading and technical controls.

## Direction C — Precision Research Console

**Character:** data-dense and instrument-first.

- Warm off-white, slate and graphite surfaces.
- Compact tables, aligned numeric readouts and precise chart grids.
- Minimal animation; emphasis on reproducibility and comparison.
- Best suited to extended analysis and lab documentation.

**Trade-off:** highly legible, but less expressive for explaining electron and hole behaviour to learners.

## Selected implementation

The current redesign combines Direction A's visual language with selected visualization ideas from Direction B and information hierarchy from Direction C.

The Python material constants, Varshni bandgap equation, intrinsic carrier calculation, conductivity equation, optimizer scoring and PDF report workflow remain unchanged. The Energy Band Studio adds clearly labelled illustrative diagrams and animated carrier motion; these are teaching visualizations, not a replacement for a self-consistent quantum or drift-diffusion solver.
