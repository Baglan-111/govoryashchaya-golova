"""Признаки пикселя для различения кресла (рубчик, сероватый) и тела (борода, футболка)."""
import numpy as np
from fblur import gblur
def feats(rgb):
    I = rgb.astype(np.float32)
    L = I @ np.array([.299, .587, .114], np.float32)
    br = I[..., 2] - I[..., 0]
    m2 = gblur(L, 2); m6 = gblur(L, 6)
    sd3 = np.sqrt(np.maximum(gblur(L * L, 3) - gblur(L, 3) ** 2, 0))
    hp = gblur(np.abs(L - gblur(L, 1.2)), 3)
    gx = np.zeros_like(L); gy = np.zeros_like(L)
    gx[:, 1:-1] = (L[:, 2:] - L[:, :-2]) / 2; gy[1:-1] = (L[2:] - L[:-2]) / 2
    exx = gblur(gx * gx, 4); eyy = gblur(gy * gy, 4); exy = gblur(gx * gy, 4)
    tr = exx + eyy + 1e-3
    coh = np.sqrt((exx - eyy) ** 2 + 4 * exy ** 2) / tr
    en = np.log1p(tr)
    brm = gblur(br, 4)
    sat = gblur(I.max(-1) - I.min(-1), 3)
    return np.stack([m2 / 50, m6 / 50, brm / 10, sat / 10, sd3 / 10, hp / 5, coh, en / 3], -1)
