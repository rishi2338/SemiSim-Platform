# SemiSim redesign reference

This folder contains the supplied visual-system assets:

- `tokens.css` — graphite, teal, cyan and brass design tokens.
- `shell.css` — responsive navigation rail, central stage and contextual column.
- `motion.css` — transitions, interaction feedback and reduced-motion handling.
- `Shell.tsx` — React shell/navigation reference.

## Integration note

The current SemiSim application is the existing Streamlit/Python application. These files are preserved as a separate React/CSS design reference and are not wired into the Streamlit runtime. `Shell.tsx` imports a `Stage` component from `./Stage`, which is not included in this supplied archive, and its view panels are placeholders. The Python simulation logic and existing app entry point are therefore left unchanged.
