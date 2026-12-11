"""kit3d - reusable 3D blockout kit for the daily AI-realism harness.
A film's scene file builds a Stage from library scenes + cast + camera presets and calls st.run(); see kit3d/README.md."""
from .stage import Stage, Actor, orbit_p, off, tilt_from, ROOT, BC
from . import cams, cover
