"""Builds the model and textures for Afrar's Tachi and its scabbard. Run: python build_tachi.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from katana import build, settings  # noqa: E402

BLACK = (.016, .016, .018)
SWORD = settings(
    handle=30.0, blade=92.0, radius=147.0, lean=.20, hand=5.5,
    wide=3.3, wide_tip=3.0, thick=.36, point=5.6, groove=True, temper="waves", temper_show=.80,
    steel=(.40, .41, .43), edge=(.66, .67, .69), gloss=.17, wear=120, stain=0,
    grip=(1.98, 1.44), pitch=1.22, gap=1.38, cover=.30, charm=3.5, ring=True, knot=True,
    cloth=(.205, .092, .042), cloth_worn=(.29, .150, .080), cloth_rough=.78, lanes=4, stitch=.12, braid=.018, skin=(.74, .70, .60),
    guard="square", guard_size=7.7, guard_thick=.50, fuchi=1.25, cap=1.75, cap_flat=.62, collar=2.7, fancy=1,
    iron=(BLACK, .46, .55), rim_worn=BLACK, brass=((.72, .47, .15), .28, 1), collar_metal=((.74, .50, .19), .27, 1), fittings=((.014, .014, .016), .30, .5), horn=((.015, .015, .017), .33, 0),
    sheath=(2.20, 1.38), mouth=2.5, mouth_rings=3, wood=True, lacquer=(.31, .056, .014), slant=1.55)

if __name__ == "__main__":
    build(os.path.join(HERE, "output"), "ce_afrar_tachi", "Afrar's Tachi", SWORD)
