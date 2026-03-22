# cantilever_beam.py — Python Library Reference

A pure-Python library for fixed-end cantilever beam analysis. No dependencies beyond the standard library — no NumPy, no SciPy. Calculations mirror those in the `CANTILEVER_BEAMS.py` browser GUI exactly.

---

## Contents

1. [Quick Start](#quick-start)
2. [Coordinate System and Sign Convention](#coordinate-system-and-sign-convention)
3. [Units](#units)
4. [API Reference](#api-reference)
   - [Section helpers](#section-helpers)
   - [analyse()](#analyse)
   - [BeamResult](#beamresult)
5. [Load Types](#load-types)
   - [Point loads](#point-loads)
   - [Distributed loads](#distributed-loads)
6. [Examples](#examples)
   - [Single point load at free end](#single-point-load-at-free-end)
   - [Multiple point loads](#multiple-point-loads)
   - [Uniform distributed load](#uniform-distributed-load)
   - [Triangular (linearly varying) distributed load](#triangular-linearly-varying-distributed-load)
   - [Combined point and distributed loads](#combined-point-and-distributed-loads)
   - [Custom section properties](#custom-section-properties)
   - [Parameter sweep / batch analysis](#parameter-sweep--batch-analysis)
   - [Plotting with matplotlib](#plotting-with-matplotlib)
7. [Theory Notes](#theory-notes)
8. [Common Mistakes](#common-mistakes)

---

## Quick Start

Place `cantilever_beam.py` in the same directory as your script (or on your Python path), then:

```python
import cantilever_beam as cb

sec    = cb.rectangular_section(b=0.05, h=0.10)   # 50 mm wide × 100 mm tall
result = cb.analyse(
    L=2.0,                       # beam length: 2 m
    E=200e9,                     # steel: 200 GPa
    Sy=250e6,                    # mild steel yield: 250 MPa
    section=sec,
    point_loads=[(2.0, 5000)],   # 5 kN at the free end
)
print(result)
```

Output:

```
── Cantilever Beam Results ──────────────────────────
  Wall shear reaction V₀  :      5000.00  N
  Wall moment reaction M₀ :     10000.00  N·m
  Max bending stress σ    :      120.0000  MPa
  Max deflection |δ|      :       16.0000  mm
  Safety factor SF        :         2.083
  Section I               : 4.1667e-06  m⁴
  Section c               : 0.05000  m
─────────────────────────────────────────────────────
```

---

## Coordinate System and Sign Convention

```
  Wall (fixed)                        Free end
     x = 0 ─────────────────────────── x = L
     │
     └── x increases toward the free end
```

- **x = 0** is always at the wall.
- **x = L** is always at the free end.
- **Positive loads are downward** (consistent with the GUI).
- Shear V and moment M are computed from the free end looking toward the wall, which means at x = 0 their magnitudes equal the wall reactions.

---

## Units

All inputs and outputs use SI units unless noted.

| Quantity              | Unit      | Notes                               |
|-----------------------|-----------|-------------------------------------|
| Length, position      | m         |                                     |
| Point load magnitude  | N         |                                     |
| Distributed load      | N/m       |                                     |
| Elastic modulus E     | Pa        | Pass as `200e9` for 200 GPa         |
| Yield strength Sy     | Pa        | Pass as `250e6` for 250 MPa         |
| Moment of inertia I   | m⁴        |                                     |
| Neutral axis dist. c  | m         |                                     |
| Bending stress output | Pa        | Divide by `1e6` to convert to MPa   |
| Deflection output     | mm        | Already converted from metres       |

---

## API Reference

### Section helpers

These functions compute `I` and `c` for standard cross-sections and return a `Section` object.

---

#### `rectangular_section(b, h)`

Solid rectangle.

| Parameter | Description          | Unit |
|-----------|----------------------|------|
| `b`       | Width                | m    |
| `h`       | Height (in bending direction) | m |

```python
sec = cb.rectangular_section(b=0.05, h=0.10)
# I = b·h³/12,  c = h/2
```

---

#### `circular_section(d)`

Solid circular cross-section.

| Parameter | Description | Unit |
|-----------|-------------|------|
| `d`       | Diameter    | m    |

```python
sec = cb.circular_section(d=0.05)
# I = π·d⁴/64,  c = d/2
```

---

#### `ibeam_section(depth, bf, tf, tw)`

Symmetric I-beam (same top and bottom flange).

| Parameter | Description      | Unit |
|-----------|------------------|------|
| `depth`   | Overall height   | m    |
| `bf`      | Flange width     | m    |
| `tf`      | Flange thickness | m    |
| `tw`      | Web thickness    | m    |

```python
sec = cb.ibeam_section(depth=0.200, bf=0.100, tf=0.012, tw=0.007)
# I = bf·depth³/12 − (bf−tw)·hw³/12  where hw = depth − 2·tf
# c = depth/2
```

Raises `ValueError` if flanges overlap (`depth ≤ 2·tf`) or web is wider than flange (`tw ≥ bf`).

---

#### `rect_tube_section(b, h, t)`

Rectangular hollow section (box tube), uniform wall thickness.

| Parameter | Description              | Unit |
|-----------|--------------------------|------|
| `b`       | Outer width              | m    |
| `h`       | Outer height (bending direction) | m |
| `t`       | Wall thickness           | m    |

```python
sec = cb.rect_tube_section(b=0.080, h=0.120, t=0.006)
# I = b·h³/12 − (b−2t)·(h−2t)³/12
# c = h/2
```

Raises `ValueError` if `2·t ≥ b` or `2·t ≥ h`.

---

#### `Section(I, c)` — custom section

Use this directly when you already know `I` and `c` (e.g. from a catalogue or separate calculation).

| Parameter | Description                             | Unit |
|-----------|-----------------------------------------|------|
| `I`       | Second moment of area                   | m⁴   |
| `c`       | Distance from neutral axis to outer fibre | m  |

```python
sec = cb.Section(I=4.17e-6, c=0.05)
```

---

### `analyse()`

```python
result = cb.analyse(
    L,
    E,
    Sy,
    section,
    point_loads=(),
    dist_loads=(),
    N=400,
)
```

**Parameters**

| Parameter     | Type             | Description |
|---------------|------------------|-------------|
| `L`           | `float`          | Beam length (m) |
| `E`           | `float`          | Elastic modulus (Pa) |
| `Sy`          | `float`          | Yield strength (Pa) — used only for safety factor |
| `section`     | `Section`        | Cross-section object |
| `point_loads` | list of 2-tuples | `(a, P)` — position (m) and force (N). See [Point loads](#point-loads). |
| `dist_loads`  | list of 4-tuples | `(x1, x2, w1, w2)` — segment bounds and intensities (N/m). See [Distributed loads](#distributed-loads). |
| `N`           | `int`            | Number of points in output arrays (default 400). Increase for smoother plots; decrease for speed in batch runs. |

**Returns** a `BeamResult` object (see below).

**Raises** `ValueError` if `L ≤ 0` or `E ≤ 0`.

Point loads outside the range `[0, L]` are silently ignored. Distributed load segments with `x2 ≤ x1` are silently ignored.

---

### `BeamResult`

Returned by `analyse()`. All fields are read-only after creation.

#### Scalar outputs

| Field        | Type    | Unit | Description |
|--------------|---------|------|-------------|
| `V_wall`     | `float` | N    | Shear reaction at the wall (always ≥ 0) |
| `M_wall`     | `float` | N·m  | Moment reaction at the wall (always ≥ 0) |
| `sigma_max`  | `float` | Pa   | Maximum bending stress (at wall, outer fibre) |
| `delta_max`  | `float` | mm   | Maximum deflection magnitude anywhere along the beam |
| `SF`         | `float` | —    | Safety factor: `Sy / sigma_max`. Returns `inf` if there is no stress. |
| `I`          | `float` | m⁴   | Section moment of inertia (echoed from input) |
| `c`          | `float` | m    | Neutral axis distance (echoed from input) |

#### Array outputs

All arrays have length `N` and are indexed from `x=0` (wall) to `x=L` (free end).

| Field   | Type         | Unit | Description |
|---------|--------------|------|-------------|
| `x`     | list[float]  | m    | Position along beam |
| `V`     | list[float]  | N    | Shear force at each position |
| `M`     | list[float]  | N·m  | Bending moment at each position |
| `delta` | list[float]  | mm   | Deflection at each position (positive = downward) |

#### `print(result)`

Calling `print()` on a `BeamResult` displays a formatted summary table.

---

## Load Types

### Point loads

Passed as a list of `(a, P)` tuples to `point_loads`:

- `a` — position of the load from the wall (m), must be `0 ≤ a ≤ L`
- `P` — force magnitude in Newtons, **positive = downward**

```python
point_loads=[
    (2.0, 10000),   # 10 kN at the free end
    (1.0,  3000),   # 3 kN at 1 m from the wall
]
```

Multiple point loads are fully supported via superposition.

---

### Distributed loads

Passed as a list of `(x1, x2, w1, w2)` tuples to `dist_loads`:

- `x1`, `x2` — start and end position from the wall (m), must have `x2 > x1`
- `w1` — load intensity at `x1` (N/m)
- `w2` — load intensity at `x2` (N/m)
- The intensity is **linearly interpolated** between `w1` and `w2` across the segment.

```python
dist_loads=[
    (0.0, 2.0, 500, 500),   # uniform 500 N/m over full length
    (0.5, 1.5, 800,   0),   # triangular: 800 N/m at x=0.5, tapering to 0 at x=1.5
]
```

Multiple segments are supported and can overlap — if a point `x` falls inside more than one segment, the **first matching segment** in the list is used.

---

## Examples

### Single point load at free end

```python
import cantilever_beam as cb

sec = cb.rectangular_section(b=0.04, h=0.08)
r   = cb.analyse(L=1.5, E=200e9, Sy=355e6, section=sec,
                 point_loads=[(1.5, 2000)])

print(r)
print(f"Max deflection : {r.delta_max:.3f} mm")
print(f"Safety factor  : {r.SF:.2f}")
```

---

### Multiple point loads

```python
import cantilever_beam as cb

sec = cb.ibeam_section(depth=0.200, bf=0.100, tf=0.012, tw=0.007)
r   = cb.analyse(
    L=3.0, E=200e9, Sy=275e6,
    section=sec,
    point_loads=[
        (3.0, 8000),    # 8 kN at free end
        (1.5, 4000),    # 4 kN at midspan
        (0.5, 1500),    # 1.5 kN near wall
    ],
)
print(r)
```

---

### Uniform distributed load

```python
import cantilever_beam as cb

sec = cb.rectangular_section(b=0.06, h=0.12)
r   = cb.analyse(
    L=2.5, E=70e9, Sy=270e6,    # aluminium alloy
    section=sec,
    dist_loads=[(0.0, 2.5, 300, 300)],   # 300 N/m uniform
)
print(r)
```

Analytical check for uniform UDL: `δ_max = w·L⁴ / (8EI)`

---

### Triangular (linearly varying) distributed load

Full-length triangular load — maximum at the wall, zero at the free end:

```python
import cantilever_beam as cb

sec = cb.circular_section(d=0.060)
r   = cb.analyse(
    L=2.0, E=200e9, Sy=250e6,
    section=sec,
    dist_loads=[(0.0, 2.0, 1000, 0)],   # 1000 N/m at wall, 0 at free end
)
print(r)
```

---

### Combined point and distributed loads

```python
import cantilever_beam as cb

sec = cb.rect_tube_section(b=0.080, h=0.120, t=0.005)
r   = cb.analyse(
    L=3.0, E=200e9, Sy=355e6,
    section=sec,
    point_loads=[(3.0, 5000)],                        # 5 kN at tip
    dist_loads=[(0.0, 3.0, 200, 200),                 # 200 N/m self-weight
                (1.0, 2.0, 1000, 500)],               # tapered load mid-section
)
print(r)
```

---

### Custom section properties

When using a catalogued section or a section computed externally:

```python
import cantilever_beam as cb

# Example: 203×133 UB section from a steel table
# I_xx = 2340 cm⁴ = 2340e-8 m⁴,  d/2 = 203.2/2 mm = 0.1016 m
sec = cb.Section(I=2340e-8, c=0.1016)

r = cb.analyse(L=4.0, E=200e9, Sy=275e6, section=sec,
               point_loads=[(4.0, 12000)])
print(r)
```

---

### Parameter sweep / batch analysis

Find the minimum beam height that keeps the safety factor above 2.5:

```python
import cantilever_beam as cb

L, E, Sy = 2.0, 200e9, 250e6
b = 0.05

for h_mm in range(60, 160, 5):
    h   = h_mm / 1000
    sec = cb.rectangular_section(b=b, h=h)
    r   = cb.analyse(L=L, E=E, Sy=Sy, section=sec,
                     point_loads=[(L, 3000)])
    status = "OK" if r.SF >= 2.5 else "  "
    print(f"h = {h_mm:3d} mm  |  SF = {r.SF:5.2f}  |  δ = {r.delta_max:6.3f} mm  {status}")
```

---

### Plotting with matplotlib

The array outputs plug directly into matplotlib:

```python
import cantilever_beam as cb
import matplotlib.pyplot as plt

sec = cb.rectangular_section(b=0.05, h=0.10)
r   = cb.analyse(L=2.0, E=200e9, Sy=250e6, section=sec,
                 point_loads=[(2.0, 5000)],
                 dist_loads=[(0.0, 2.0, 300, 300)])

fig, axes = plt.subplots(3, 1, figsize=(8, 9), sharex=True)

axes[0].plot(r.x, r.V)
axes[0].set_ylabel("Shear force V (N)")
axes[0].axhline(0, color='k', linewidth=0.5)
axes[0].grid(True)

axes[1].plot(r.x, r.M, color='tab:orange')
axes[1].set_ylabel("Bending moment M (N·m)")
axes[1].axhline(0, color='k', linewidth=0.5)
axes[1].grid(True)

axes[2].plot(r.x, r.delta, color='tab:green')
axes[2].set_ylabel("Deflection δ (mm)")
axes[2].set_xlabel("Position x (m)")
axes[2].invert_yaxis()   # downward deflection shown downward
axes[2].grid(True)

fig.suptitle(
    f"Cantilever  L={max(r.x):.1f} m  |  "
    f"δ_max={r.delta_max:.3f} mm  |  SF={r.SF:.2f}"
)
plt.tight_layout()
plt.show()
```

---

## Theory Notes

The library uses the same numerical approach as the GUI.

**Shear force** is computed by integrating from the free end toward the wall:

```
V(x) = Σ Pⱼ · H(aⱼ − x)  +  ∫_x^L w(ξ) dξ
```

where `H` is the Heaviside step function (i.e., only loads to the right of `x` contribute).

**Bending moment** follows from the same free-body approach:

```
M(x) = Σ Pⱼ (aⱼ − x) · H(aⱼ − x)  +  ∫_x^L w(ξ)(ξ − x) dξ
```

**Deflection** is obtained from the moment–curvature relation `EI δ''(x) = M(x)`, integrated twice with boundary conditions `δ(0) = 0` and `δ'(0) = 0` (fixed wall):

```
δ(x) = (1/EI) ∫_0^x (x − ξ) M(ξ) dξ
```

All integrals are evaluated numerically using the **trapezoid rule** over `N` evenly-spaced points. At `N=400` the error relative to analytical solutions is well below 0.1 % for all standard load cases.

**Bending stress** uses the elastic flexure formula at the critical section (wall):

```
σ_max = M_wall · c / I
```

**Safety factor** is simply:

```
SF = Sy / σ_max
```

---

## Common Mistakes

| Mistake | Fix |
|--------|-----|
| Passing modulus in GPa (e.g. `E=200`) | Multiply by `1e9`: `E=200e9` |
| Passing yield strength in MPa (e.g. `Sy=250`) | Multiply by `1e6`: `Sy=250e6` |
| Passing section dimensions in mm | Convert to metres: divide by 1000 |
| Point load position `a > L` | Load is silently ignored; check your geometry |
| Distributed segment with `x2 <= x1` | Segment is silently ignored; swap the values |
| Overlapping distributed segments | Only the first matching segment applies at each point; order matters |
| Expecting deflection in metres | `delta` and `delta_max` are already in **mm** |
| Expecting stress in MPa | `sigma_max` is in **Pa**; use `r.sigma_max / 1e6` for MPa |
