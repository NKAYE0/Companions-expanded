"""Builds the model and textures for Joji's Katana and its scabbard. Run: python build_katana.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from katana import build, settings  # noqa: E402

SWORD = settings(
    handle=26.0, blade=74.0, radius=132.0, lean=.17, hand=5.0,
    wide=3.25, wide_tip=2.8, thick=.35, point=4.4, groove=False, temper="straight", temper_show=.45,
    steel=(.43, .435, .44), edge=(.58, .585, .59), gloss=.24, wear=700, stain=.35,
    grip=(1.90, 1.42), pitch=1.72, gap=1.02, cover=.40, charm=1.5, ring=False, knot=False,
    cloth=(.017, .016, .017), cloth_worn=(.055, .040, .030), cloth_rough=.62, lanes=3, stitch=.16, braid=.012, skin=(.60, .55, .44),
    guard="round", guard_size=7.3, guard_thick=.42, fuchi=1.3, cap=1.5, cap_flat=.36, collar=2.2, fancy=0,
    iron=((.040, .038, .036), .52, .8), rim_worn=(.13, .105, .070), brass=((.40, .27, .12), .42, 1), collar_metal=((.46, .30, .14), .40, 1), fittings=((.120, .052, .028), .50, .85), horn=((.016, .014, .013), .45, 0),
    sheath=(2.12, 1.32), mouth=1.9, mouth_rings=1, wood=False, lacquer=(.0085, .008, .0085), slant=.5)

if __name__ == "__main__":
    build(os.path.join(HERE, "output"), "ce_joji_katana", "Joji's Katana", SWORD)
