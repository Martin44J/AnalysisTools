"""
cantilever_beam.py
──────────────────────────────────────────────────────────────────────────────
Python library for fixed-end cantilever beam analysis.

Mirrors the calculation logic from CANTILEVER_BEAMS.py (browser GUI).

Coordinate convention
  x = 0  at the wall (fixed end)
  x = L  at the free end
  Positive load = downward

Units (SI throughout)
  Length / position  : metres  (m)
  Load (point)       : Newtons (N)
  Load (distributed) : N/m
  Elastic modulus    : Pa  (pass GPa × 1e9)
  Yield strength     : Pa  (pass MPa × 1e6)
  Moment of inertia  : m⁴
  Stress             : Pa
  Deflection output  : mm

Example
-------
>>> import cantilever_beam as cb
>>> sec = cb.rectangular_section(b=0.05, h=0.10)
>>> result = cb.analyse(
...     L=2.0, E=200e9, Sy=250e6,
...     section=sec,
...     point_loads=[(1.5, 5000)],          # (position_m, force_N)
...     dist_loads=[(0, 2.0, 500, 500)],    # (x1, x2, w1, w2) N/m
... )
>>> print(result)
"""

import math
from dataclasses import dataclass, field
from typing import Sequence


# ── Section property helpers ──────────────────────────────────────────────────

@dataclass
class Section:
    """Cross-section with moment of inertia I (m⁴) and neutral-axis distance c (m)."""
    I: float  # second moment of area, m⁴
    c: float  # distance from neutral axis to extreme fibre, m


def rectangular_section(b: float, h: float) -> Section:
    """Solid rectangle, width b × height h (metres)."""
    if b <= 0 or h <= 0:
        raise ValueError("b and h must be > 0")
    return Section(I=b * h**3 / 12, c=h / 2)


def circular_section(d: float) -> Section:
    """Solid circle with diameter d (metres)."""
    if d <= 0:
        raise ValueError("d must be > 0")
    return Section(I=math.pi * d**4 / 64, c=d / 2)


def ibeam_section(depth: float, bf: float, tf: float, tw: float) -> Section:
    """
    Standard I-beam (symmetric).
      depth  overall height
      bf     flange width
      tf     flange thickness
      tw     web thickness
    """
    if not (depth > 0 and bf > 0 and tf > 0 and tw > 0):
        raise ValueError("All I-beam dimensions must be > 0")
    hw = depth - 2 * tf
    if hw <= 0:
        raise ValueError("Web height (depth − 2·tf) must be > 0")
    if tw >= bf:
        raise ValueError("Web thickness tw must be less than flange width bf")
    I = bf * depth**3 / 12 - (bf - tw) * hw**3 / 12
    return Section(I=I, c=depth / 2)


def rect_tube_section(b: float, h: float, t: float) -> Section:
    """
    Rectangular hollow tube, outer b × h, wall thickness t (metres).
    """
    if not (b > 0 and h > 0 and t > 0):
        raise ValueError("b, h, t must be > 0")
    if 2 * t >= b or 2 * t >= h:
        raise ValueError("Wall thickness t too large (2·t must be < b and h)")
    I = b * h**3 / 12 - (b - 2*t) * (h - 2*t)**3 / 12
    return Section(I=I, c=h / 2)


# ── Result dataclass ──────────────────────────────────────────────────────────

@dataclass
class BeamResult:
    """
    Outputs from cantilever beam analysis.

    Arrays (length N, x from 0 to L):
      x      position array (m)
      V      shear force (N)
      M      bending moment (N·m)
      delta  deflection (mm, positive = downward)

    Scalars:
      V_wall    shear reaction at wall (N)
      M_wall    moment reaction at wall (N·m)
      sigma_max maximum bending stress (Pa)
      delta_max maximum deflection magnitude (mm)
      SF        safety factor (Sy / sigma_max), inf if no stress
      I         section moment of inertia (m⁴)
      c         neutral-axis distance (m)
    """
    x:         list
    V:         list
    M:         list
    delta:     list  # mm
    V_wall:    float
    M_wall:    float
    sigma_max: float  # Pa
    delta_max: float  # mm
    SF:        float
    I:         float
    c:         float

    def __str__(self):
        lines = [
            "── Cantilever Beam Results ──────────────────────────",
            f"  Wall shear reaction V₀  : {self.V_wall:>12.2f}  N",
            f"  Wall moment reaction M₀ : {self.M_wall:>12.2f}  N·m",
            f"  Max bending stress σ    : {self.sigma_max/1e6:>12.4f}  MPa",
            f"  Max deflection |δ|      : {self.delta_max:>12.4f}  mm",
            f"  Safety factor SF        : {self.SF:>12.3f}",
            f"  Section I               : {self.I:.4e}  m⁴",
            f"  Section c               : {self.c:.5f}  m",
            "─────────────────────────────────────────────────────",
        ]
        return "\n".join(lines)


# ── Core analysis function ────────────────────────────────────────────────────

def analyse(
    L:           float,
    E:           float,
    Sy:          float,
    section:     Section,
    point_loads: Sequence[tuple] = (),
    dist_loads:  Sequence[tuple] = (),
    N:           int = 400,
) -> BeamResult:
    """
    Analyse a fixed-end cantilever beam.

    Parameters
    ----------
    L            Beam length (m)
    E            Elastic modulus (Pa) — e.g. 200e9 for steel
    Sy           Yield strength (Pa)  — e.g. 250e6 for mild steel
    section      Section object (from helpers above, or Section(I=..., c=...))
    point_loads  List of (a, P) tuples:
                   a  load position from wall (m), must satisfy 0 ≤ a ≤ L
                   P  force magnitude (N), positive = downward
    dist_loads   List of (x1, x2, w1, w2) tuples:
                   x1, x2  segment start/end from wall (m)
                   w1, w2  intensity at x1 and x2 (N/m), positive = downward
                   (linearly interpolated between w1 and w2)
    N            Number of points in output arrays (default 400)

    Returns
    -------
    BeamResult
    """
    if L <= 0:
        raise ValueError("L must be > 0")
    if E <= 0:
        raise ValueError("E must be > 0")

    I = section.I
    c = section.c

    # x array: x=0 at wall, x=L at free end
    x = [i / (N - 1) * L for i in range(N)]

    # Filter point loads to valid range
    pt = [(a, P) for (a, P) in point_loads if 0 <= a <= L]

    # Build distributed load intensity at each x
    segs = [(x1, x2, w1, w2) for (x1, x2, w1, w2) in dist_loads if x2 > x1]

    def w_at(xi):
        for (x1, x2, w1, w2) in segs:
            if x1 <= xi <= x2:
                t = (xi - x1) / (x2 - x1)
                return w1 + t * (w2 - w1)
        return 0.0

    wArr = [w_at(xi) for xi in x]

    # Cumulative right-to-left integrals (trapezoid rule):
    #   A[i] = ∫_{x[i]}^{L} w dξ
    #   B[i] = ∫_{x[i]}^{L} w·ξ dξ
    A = [0.0] * N
    B = [0.0] * N
    for i in range(N - 2, -1, -1):
        dx = x[i+1] - x[i]
        A[i] = A[i+1] + 0.5 * (wArr[i]          + wArr[i+1])          * dx
        B[i] = B[i+1] + 0.5 * (wArr[i] * x[i]   + wArr[i+1] * x[i+1]) * dx

    # V(x) = Σ Pⱼ · H(aⱼ − x) + ∫_x^L w dξ
    # M(x) = Σ Pⱼ (aⱼ − x) · H(aⱼ − x) + ∫_x^L w(ξ)(ξ − x) dξ
    V = []
    M = []
    for i, xi in enumerate(x):
        ptV = sum(P for (a, P) in pt if a >= xi)
        ptM = sum(P * (a - xi) for (a, P) in pt if a >= xi)
        V.append(ptV + A[i])
        M.append(ptM + B[i] - xi * A[i])

    # Deflection: δ(x) = (1/EI) ∫_0^x (x−ξ)·M(ξ) dξ
    #   = (1/EI) [ x·CumM(x) − CumxM(x) ]
    CumM  = [0.0] * N
    CumxM = [0.0] * N
    for k in range(1, N):
        dx = x[k] - x[k-1]
        CumM[k]  = CumM[k-1]  + 0.5 * (M[k-1]          + M[k])          * dx
        CumxM[k] = CumxM[k-1] + 0.5 * (M[k-1] * x[k-1] + M[k] * x[k])  * dx

    delta_mm = [(x[k] * CumM[k] - CumxM[k]) / (E * I) * 1000 for k in range(N)]

    # Peak scalars
    V_wall  = abs(V[0])
    M_wall  = abs(M[0])
    sigma   = M_wall * c / I
    d_max   = max(abs(v) for v in delta_mm)
    SF      = (Sy / sigma) if sigma != 0 else float('inf')

    return BeamResult(
        x=x, V=V, M=M, delta=delta_mm,
        V_wall=V_wall, M_wall=M_wall,
        sigma_max=sigma, delta_max=d_max, SF=SF,
        I=I, c=c,
    )
