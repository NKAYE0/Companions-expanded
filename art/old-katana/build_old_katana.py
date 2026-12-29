"""Builds the model and textures for the Old Katana, a rusty and worn version of Joji's Katana. Run: python build_old_katana.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), "jojis-katana")]
from build_katana import SWORD  # noqa: E402
from katana import build, settings  # noqa: E402

OLD = settings(**dict(
    vars(SWORD), rust=.78,
    steel=(.21, .20, .19), edge=(.29, .28, .265), gloss=.40, temper_show=.25, wear=1100, stain=.6,
    cloth=(.060, .046, .034), cloth_worn=(.150, .115, .080), cloth_rough=.85, skin=(.40, .33, .23),
    rim_worn=(.10, .070, .045), lacquer=(.018, .015, .013), horn=((.045, .034, .024), .70, 0)))

if __name__ == "__main__":
    build(os.path.join(HERE, "output"), "ce_old_katana", "Old Katana", OLD)
