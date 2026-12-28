"""Размытие Гаусса для float-массивов на чистом numpy (Pillow умеет только 8 бит, scipy на Mac нет).
Три прохода прямоугольного окна через накопленную сумму дают почти гауссово ядро. Края кадра повторяются."""
import numpy as np


def _box(a, r, axis):
    if r <= 0:
        return a
    pad = [(0, 0)] * a.ndim
    pad[axis] = (r + 1, r)
    c = np.cumsum(np.pad(a, pad, mode='edge'), axis=axis, dtype=np.float64)
    n = a.shape[axis]
    hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=axis)
    lo = np.take(c, np.arange(0, n), axis=axis)
    return ((hi - lo) / (2 * r + 1)).astype(np.float32)


def gblur(a, sigma):
    """a: (H, W) или (H, W, C). sigma в пикселях."""
    a = np.asarray(a, np.float32)
    if sigma <= 0:
        return a
    w = (4 * sigma * sigma + 1) ** 0.5
    r = max(1, int(round((w - 1) / 2)))
    for _ in range(3):
        a = _box(a, r, 0)
        a = _box(a, r, 1)
    return a
