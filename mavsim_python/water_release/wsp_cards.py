"""Water-sensitive cards (chapter 28c-R): from the drops that land to what a card shows.

A drop spreads on the card; the stain is wider than the drop. Two published
relations between drop diameter y and stain diameter x (um), both as quoted
by Thomson and Lyn (2011), Trans. ASABE 54(3): 803-807:

    USDA-ARS (Hoffmann and Hewitt 2005):   y = 0.53549306 x - 0.000084839 x^2
    Hill and Inaba (1989):                 y = 0.51 x + 53

Under the second a drop below 53 um leaves no measurable stain.

Coverage (the share of the card stained) is the sum of the stain areas of the
drops that land on it. The drops are counted and sized as they LAND: a drop
that has partly evaporated in flight is smaller and carries less liquid than
when it left the atomizer. (Chapter 28c divided the original volume by the
landed diameter, which inflates the stains of the fine drops.)
"""
import numpy as np

A1, A2 = 0.53549306, 0.000084839


def stain_usda(d_um):
    """stain diameter (um) of a drop of diameter d_um: the USDA-ARS equation solved for the stain (its lower root).
    The equation peaks at a drop of 845 um; larger drops are given that stain."""
    d = np.minimum(np.asarray(d_um, float), A1 ** 2 / (4 * A2) - 1e-9)
    return (A1 - np.sqrt(A1 ** 2 - 4 * A2 * d)) / (2 * A2)


def stain_hill(d_um):
    """stain diameter (um) by Hill and Inaba; nothing below 53 um"""
    return np.clip((np.asarray(d_um, float) - 53.0) / 0.51, 0.0, None)


def stain_area_per_volume(d_m, rule='usda'):
    """stained area (m2) per m3 of liquid landing as drops of diameter d_m"""
    d_um = np.asarray(d_m, float) * 1e6
    x = (stain_usda if rule == 'usda' else stain_hill)(d_um) * 1e-6
    return (np.pi * x ** 2 / 4) / (np.pi * np.maximum(np.asarray(d_m, float), 1e-9) ** 3 / 6)


def coverage_weight(remaining_m3, d_land_m, rule='usda'):
    """stained area (m2) left by landed drops, given the liquid each still carries and its diameter as it lands"""
    return np.asarray(remaining_m3, float) * stain_area_per_volume(d_land_m, rule)
