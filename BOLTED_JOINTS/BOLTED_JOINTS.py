#!/usr/bin/env python3
"""
BOLTED JOINT ANALYZER
Preload, separation, yield, and shear/slip checks for metric bolted joints.
Single-file tool — no external dependencies.

Run:  python3 BOLTED_JOINTS.py
"""

import http.server, json, socket, threading, webbrowser, sys, time

# ──────────────────────────────────────────────────────────────────────
# HTML / CSS / JS  (embedded single-page application)
# ──────────────────────────────────────────────────────────────────────

HTML = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Bolted Joint Analyzer</title>
<style>
/* ── reset & base ─────────────────────────────────────────────── */
*{margin:0;padding:0;box-sizing:border-box}
html,body{height:100%;font:12px 'Courier New',Courier,monospace;background:#f0f0f0;color:#222}
body{display:flex;flex-direction:column;overflow:hidden}

/* ── header ───────────────────────────────────────────────────── */
#hdr{background:#1565c0;color:#fff;padding:7px 14px;display:flex;align-items:center;gap:16px;flex-shrink:0}
#hdr h1{font-size:14px;letter-spacing:1px}
#hdr .sub{font-size:11px;color:#bbdefb}

/* ── main body ────────────────────────────────────────────────── */
#body{display:flex;flex:1;overflow:hidden;gap:8px;padding:8px}

/* left panel */
#left{width:340px;flex-shrink:0;overflow-y:auto;display:flex;flex-direction:column;gap:6px;padding-right:4px}

/* middle panel (diagrams) */
#middle{flex:1;display:flex;flex-direction:column;gap:6px;overflow:hidden;min-width:0}

/* right panel (equations) */
#right{width:340px;flex-shrink:0;overflow-y:auto;display:flex;flex-direction:column;gap:6px}

/* ── sections ─────────────────────────────────────────────────── */
.sec{background:#1565c0;color:#fff;padding:4px 8px;font-size:11px;font-weight:bold;letter-spacing:.5px}
.card{background:#fff;border:1px solid #ccc;padding:8px 10px}

/* ── input rows ───────────────────────────────────────────────── */
.irow{display:flex;align-items:center;gap:4px;margin:4px 0}
.irow label{width:160px;font-size:11px;color:#444;flex-shrink:0}
.irow input,.irow select{flex:1;font:11px 'Courier New',monospace;padding:3px 5px;border:1px solid #bbb;background:#fafafa;min-width:0}
.irow select{cursor:pointer}
.irow .unit{width:44px;font-size:10px;color:#888;text-align:left;flex-shrink:0}

/* ── output rows ──────────────────────────────────────────────── */
.orow{display:flex;align-items:center;gap:4px;margin:3px 0}
.orow label{width:160px;font-size:11px;color:#444;flex-shrink:0}
.oval{flex:1;font:12px 'Courier New',monospace;font-weight:bold;color:#111;text-align:right;padding:2px 6px;background:#f9f9f9;border:1px solid #ddd;min-width:0}
.orow .unit{width:44px;font-size:10px;color:#888;text-align:left;flex-shrink:0}

/* safety factor coloring */
.sf-pass{color:#27ae60}.sf-warn{color:#e67e22}.sf-fail{color:#c0392b}

/* ── buttons ──────────────────────────────────────────────────── */
.btn{background:#1565c0;color:#fff;border:none;padding:7px 16px;font:12px 'Courier New',monospace;font-weight:bold;cursor:pointer;letter-spacing:.5px}
.btn:hover{background:#0d47a1}.btn:active{background:#08306e}
.btnrow{display:flex;gap:8px;margin:6px 0}

/* ── canvas wrappers ──────────────────────────────────────────── */
.cvwrap{flex:1;position:relative;min-height:0;background:#fff;border:1px solid #ccc}
.cvwrap canvas{position:absolute;top:0;left:0;width:100%;height:100%}

/* ── sweep table ──────────────────────────────────────────────── */
#sweep-wrap{flex:1;min-height:0;overflow-y:auto;background:#fff;border:1px solid #ccc}
#sweep-tbl{width:100%;border-collapse:collapse;font-size:11px}
#sweep-tbl th{background:#e8f0fe;padding:4px 6px;text-align:center;position:sticky;top:0;border-bottom:1px solid #bbb;font-size:10px}
#sweep-tbl td{padding:3px 6px;text-align:center;border-bottom:1px solid #eee;cursor:pointer}
#sweep-tbl tr:hover td{background:#dceeff}
#sweep-tbl tr.sel td{background:#bbdefb;font-weight:bold}
.pass-tag{color:#27ae60;font-weight:bold}.fail-tag{color:#c0392b;font-weight:bold}

/* ── member rows ──────────────────────────────────────────────── */
#members-list .mrow{display:flex;align-items:center;gap:4px;margin:3px 0}
#members-list .mrow input,#members-list .mrow select{flex:1;font:11px 'Courier New',monospace;padding:3px 5px;border:1px solid #bbb;background:#fafafa;min-width:0}
#members-list .mrow .lbl{width:18px;font-size:10px;color:#888;text-align:center;flex-shrink:0}
#members-list .mrow .unit{width:44px;font-size:10px;color:#888;flex-shrink:0}
.link-btn{background:none;border:none;color:#1565c0;font:11px 'Courier New',monospace;cursor:pointer;padding:2px 4px}
.link-btn:hover{text-decoration:underline}

/* ── tabs ─────────────────────────────────────────────────────── */
.tabs{display:flex;gap:0;margin-bottom:0}
.tab{padding:5px 14px;font:11px 'Courier New',monospace;font-weight:bold;cursor:pointer;background:#e0e0e0;border:1px solid #ccc;border-bottom:none;color:#555}
.tab.active{background:#fff;color:#1565c0;border-bottom:1px solid #fff;margin-bottom:-1px;z-index:1}

/* ── equations panel ───────────────────────────────────────────── */
.eq-card{background:#fff;border:1px solid #ccc;padding:10px 14px;font-size:11px;line-height:1.7}
.eq-card .eq-title{font-weight:bold;color:#1565c0;font-size:11px;margin:0 0 6px;letter-spacing:.3px}
.eq-card .eq-desc{color:#555;margin:0 0 4px;font-size:10.5px}
.eq-block{background:#f5f7fa;border:1px solid #e0e4ea;padding:6px 10px;margin:4px 0 8px;font-family:'Courier New',monospace;font-size:11px;color:#222;white-space:pre-wrap;line-height:1.6}
.eq-block .eq-var{color:#1565c0;font-weight:bold}
.eq-block .eq-val{color:#c0392b;font-weight:bold}
.eq-block .eq-res{color:#222;font-weight:bold;border-bottom:2px solid #1565c0;padding-bottom:1px}
.eq-sep{border:none;border-top:1px solid #ddd;margin:8px 0}

/* ── footer ───────────────────────────────────────────────────── */
#ftr{background:#263238;color:#90a4ae;padding:6px 14px;font-size:10px;flex-shrink:0;display:flex;gap:24px;flex-wrap:wrap}
#ftr b{color:#b0bec5}
</style>
</head>
<body>

<!-- ═══ HEADER ═══ -->
<div id="hdr">
  <h1>&#9670; BOLTED JOINT ANALYZER</h1>
  <span class="sub">Preload &middot; Separation &middot; Yield &middot; Shear/Slip</span>
</div>

<!-- ═══ BODY ═══ -->
<div id="body">

<!-- ── LEFT PANEL ── -->
<div id="left">

  <!-- Bolt Selection -->
  <div class="sec">BOLT SELECTION</div>
  <div class="card">
    <div class="irow">
      <label>Bolt Size</label>
      <select id="in-bolt" onchange="boltChanged()"></select>
      <span class="unit"></span>
    </div>
    <div class="irow">
      <label>Property Class</label>
      <select id="in-class" onchange="classChanged()">
        <option value="4.6">4.6</option>
        <option value="8.8" selected>8.8</option>
        <option value="10.9">10.9</option>
        <option value="12.9">12.9</option>
      </select>
      <span class="unit"></span>
    </div>
    <div class="irow">
      <label>d (nominal)</label>
      <input type="number" id="in-d" step="any" readonly>
      <span class="unit">mm</span>
    </div>
    <div class="irow">
      <label>A<sub>t</sub> (tensile area)</label>
      <input type="number" id="in-At" step="any" readonly>
      <span class="unit">mm&sup2;</span>
    </div>
    <div class="irow">
      <label>Pitch</label>
      <input type="number" id="in-pitch" step="any" readonly>
      <span class="unit">mm</span>
    </div>
    <div class="irow">
      <label>S<sub>p</sub> (proof)</label>
      <input type="number" id="in-Sp" step="any" readonly>
      <span class="unit">MPa</span>
    </div>
    <div class="irow">
      <label>S<sub>y</sub> (yield)</label>
      <input type="number" id="in-Sy" step="any" readonly>
      <span class="unit">MPa</span>
    </div>
    <div class="irow">
      <label>S<sub>ut</sub> (ultimate)</label>
      <input type="number" id="in-Sut" step="any" readonly>
      <span class="unit">MPa</span>
    </div>
  </div>

  <!-- Joint Configuration -->
  <div class="sec">JOINT CONFIGURATION</div>
  <div class="card">
    <div class="irow">
      <label>Joint Type</label>
      <select id="in-jtype">
        <option value="through" selected>Through-bolt + nut</option>
        <option value="tapped">Tapped hole (no nut)</option>
      </select>
      <span class="unit"></span>
    </div>
    <div class="irow">
      <label>Washer</label>
      <select id="in-washer">
        <option value="yes" selected>Yes</option>
        <option value="no">No</option>
      </select>
      <span class="unit"></span>
    </div>
    <div style="margin:6px 0 2px;font-size:11px;color:#444;font-weight:bold">Clamped Members</div>
    <div id="members-list"></div>
    <div style="margin-top:4px">
      <button class="link-btn" onclick="addMember()">+ Add Member</button>
      <button class="link-btn" onclick="removeMember()">- Remove</button>
    </div>
    <div class="irow" style="margin-top:6px">
      <label>Total Grip, l</label>
      <input type="number" id="in-grip" step="any" readonly>
      <span class="unit">mm</span>
    </div>
  </div>

  <!-- Loading -->
  <div class="sec">LOADING</div>
  <div class="card">
    <div class="irow">
      <label>External Axial, F<sub>e</sub></label>
      <input type="number" id="in-Fe" value="10000" step="any">
      <span class="unit">N</span>
    </div>
    <div class="irow">
      <label>External Shear, F<sub>s</sub></label>
      <input type="number" id="in-Fs" value="0" step="any">
      <span class="unit">N</span>
    </div>
    <div class="irow">
      <label>Shear Planes</label>
      <input type="number" id="in-nshear" value="1" step="1" min="1">
      <span class="unit"></span>
    </div>
    <div class="irow">
      <label>Load intro factor, n</label>
      <input type="number" id="in-loadn" value="0.5" step="0.05" min="0" max="1">
      <span class="unit"></span>
    </div>
  </div>

  <!-- Friction / Preload -->
  <div class="sec">PRELOAD</div>
  <div class="card">
    <div class="irow">
      <label>Nut Factor, K</label>
      <select id="in-K">
        <option value="0.30">Dry / Black oxide (0.30)</option>
        <option value="0.20" selected>As-received / Zinc (0.20)</option>
        <option value="0.18">Oiled (0.18)</option>
        <option value="0.15">Cadmium plated (0.15)</option>
        <option value="0.12">Waxed / Anti-seize (0.12)</option>
        <option value="custom">Custom...</option>
      </select>
      <span class="unit"></span>
    </div>
    <div class="irow" id="row-Kcustom" style="display:none">
      <label>Custom K</label>
      <input type="number" id="in-Kcustom" value="0.20" step="0.01" min="0.01">
      <span class="unit"></span>
    </div>
    <div class="irow">
      <label>Preload % of S<sub>p</sub></label>
      <input type="number" id="in-pct" value="75" step="5" min="10" max="100">
      <span class="unit">%</span>
    </div>
    <div class="irow">
      <label>Slip coeff, &mu;</label>
      <input type="number" id="in-mu" value="0.15" step="0.01" min="0">
      <span class="unit"></span>
    </div>
  </div>

  <!-- Calculate -->
  <div class="btnrow">
    <button class="btn" onclick="calculate()" style="flex:1">&#9654; CALCULATE</button>
    <button class="btn" onclick="doSweep()" style="flex:1;background:#546e7a">&#9776; SWEEP</button>
    <button class="btn" onclick="copyResults()" style="flex:0;background:#37474f" title="Copy summary to clipboard">&#9776;</button>
  </div>

  <!-- Results -->
  <div class="sec">RESULTS</div>
  <div class="card" id="results-card">
    <div class="orow"><label>Bolt stiffness, k<sub>b</sub></label><span class="oval" id="r-kb">&mdash;</span><span class="unit">N/mm</span></div>
    <div class="orow"><label>Joint stiffness, k<sub>m</sub></label><span class="oval" id="r-km">&mdash;</span><span class="unit">N/mm</span></div>
    <div class="orow"><label>Stiffness ratio, C</label><span class="oval" id="r-C">&mdash;</span><span class="unit"></span></div>
    <hr style="margin:4px 0;border:none;border-top:1px solid #ddd">
    <div class="orow"><label>Preload, F<sub>i</sub></label><span class="oval" id="r-Fi">&mdash;</span><span class="unit">N</span></div>
    <div class="orow"><label>Torque, T</label><span class="oval" id="r-T">&mdash;</span><span class="unit">N&middot;m</span></div>
    <hr style="margin:4px 0;border:none;border-top:1px solid #ddd">
    <div class="orow"><label>Bolt load, F<sub>b</sub></label><span class="oval" id="r-Fb">&mdash;</span><span class="unit">N</span></div>
    <div class="orow"><label>Clamp load, F<sub>m</sub></label><span class="oval" id="r-Fm">&mdash;</span><span class="unit">N</span></div>
    <div class="orow"><label>Bolt stress, &sigma;<sub>b</sub></label><span class="oval" id="r-sigb">&mdash;</span><span class="unit">MPa</span></div>
    <hr style="margin:4px 0;border:none;border-top:1px solid #ddd">
    <div class="orow"><label>n<sub>sep</sub> (separation)</label><span class="oval" id="r-nsep">&mdash;</span><span class="unit"></span></div>
    <div class="orow"><label>n<sub>y</sub> (yield)</label><span class="oval" id="r-ny">&mdash;</span><span class="unit"></span></div>
    <div class="orow"><label>n<sub>slip</sub> (shear/slip)</label><span class="oval" id="r-nslip">&mdash;</span><span class="unit"></span></div>
  </div>

</div><!-- /left -->

<!-- ── MIDDLE PANEL (diagrams) ── -->
<div id="middle">
  <!-- Tabs -->
  <div class="tabs">
    <div class="tab active" onclick="showTab('detail')">DETAIL</div>
    <div class="tab" onclick="showTab('sweep')">SWEEP</div>
  </div>

  <!-- Detail tab -->
  <div id="tab-detail" style="flex:1;display:flex;flex-direction:column;gap:6px;min-height:0">
    <div class="cvwrap" style="flex:1.2"><canvas id="cv-joint"></canvas></div>
    <div class="cvwrap" style="flex:1"><canvas id="cv-force"></canvas></div>
  </div>

  <!-- Sweep tab -->
  <div id="tab-sweep" style="flex:1;display:none;flex-direction:column;gap:6px;min-height:0">
    <div id="sweep-wrap">
      <table id="sweep-tbl"><thead><tr>
        <th>Bolt</th><th>Class</th><th>A<sub>t</sub></th><th>F<sub>i</sub></th><th>T</th><th>C</th>
        <th>n<sub>sep</sub></th><th>n<sub>y</sub></th><th>n<sub>slip</sub></th><th>Status</th>
      </tr></thead><tbody id="sweep-body"></tbody></table>
    </div>
  </div>
</div><!-- /middle -->

<!-- ── RIGHT PANEL (equations) ── -->
<div id="right">
  <div class="sec">CALCULATION REFERENCE</div>

  <div class="eq-card">
    <div class="eq-title">1. BOLT STIFFNESS, k<sub>b</sub></div>
    <div class="eq-desc">Stepped-cylinder model (Shigley Eq 8-17). The bolt is treated as two springs in series: the unthreaded shank (area A<sub>d</sub>) and the threaded portion (tensile stress area A<sub>t</sub>).</div>
    <div class="eq-block" id="eq-kb">
k<sub>b</sub> = (A<sub>d</sub> &middot; A<sub>t</sub> &middot; E) / (A<sub>d</sub> &middot; l<sub>t</sub> + A<sub>t</sub> &middot; l<sub>d</sub>)

where  A<sub>d</sub> = &pi;d&sup2;/4  (shank area)
       l<sub>d</sub> = unthreaded length in grip + 0.4d
       l<sub>t</sub> = threaded length in grip + 0.4d
       E  = 207 GPa  (bolt steel)</div>
  </div>

  <div class="eq-card">
    <div class="eq-title">2. MEMBER STIFFNESS, k<sub>m</sub></div>
    <div class="eq-desc">Frustum-cone model (Shigley Eq 8-20). Each clamped member is modeled as a conical compression zone with half-angle &alpha;=30&deg;. Multiple members combine in series.</div>
    <div class="eq-block" id="eq-km">
For each member i with thickness t<sub>i</sub>, modulus E<sub>i</sub>:

k<sub>i</sub> = (&pi; E<sub>i</sub> d tan&alpha;) / ln[((2t<sub>i</sub> tan&alpha; + D - d)(D + d)) / ((2t<sub>i</sub> tan&alpha; + D + d)(D - d))]

where  D = 1.5d  (bearing diameter)
       &alpha; = 30&deg;

1/k<sub>m</sub> = &Sigma; 1/k<sub>i</sub>  (series combination)</div>
  </div>

  <div class="eq-card">
    <div class="eq-title">3. STIFFNESS RATIO &amp; PRELOAD</div>
    <div class="eq-desc">The stiffness ratio C determines how much of the external load reaches the bolt vs. relieves the clamp. Preload is set as a fraction of proof load.</div>
    <div class="eq-block" id="eq-preload">
C  = k<sub>b</sub> / (k<sub>b</sub> + k<sub>m</sub>)

F<sub>i</sub> = (%S<sub>p</sub>) &middot; S<sub>p</sub> &middot; A<sub>t</sub>

T  = K &middot; d &middot; F<sub>i</sub>    (tightening torque)</div>
  </div>

  <div class="eq-card">
    <div class="eq-title">4. BOLT &amp; CLAMP LOADS</div>
    <div class="eq-desc">Under external tensile load F<sub>e</sub>, the bolt load increases by C&middot;n&middot;F<sub>e</sub> while the clamp force decreases by (1&minus;C)&middot;n&middot;F<sub>e</sub>. The factor n accounts for where in the grip the load is introduced (n=0 at bolt head, n=1 at nut).</div>
    <div class="eq-block" id="eq-loads">
F<sub>b</sub> = F<sub>i</sub> + C &middot; n &middot; F<sub>e</sub>    (total bolt load)

F<sub>m</sub> = F<sub>i</sub> &minus; (1&minus;C) &middot; n &middot; F<sub>e</sub>    (remaining clamp)

&sigma;<sub>b</sub> = F<sub>b</sub> / A<sub>t</sub>    (bolt tensile stress)</div>
  </div>

  <div class="eq-card">
    <div class="eq-title">5. SEPARATION CHECK</div>
    <div class="eq-desc">Joint separates when clamp force F<sub>m</sub> reaches zero. The safety factor against separation compares preload to the clamp-relieving portion of the external load.</div>
    <div class="eq-block" id="eq-sep">
n<sub>sep</sub> = F<sub>i</sub> / ((1 &minus; C) &middot; n &middot; F<sub>e</sub>)

Separation occurs when n<sub>sep</sub> &lt; 1.0</div>
  </div>

  <div class="eq-card">
    <div class="eq-title">6. PROOF LOAD (YIELD) CHECK</div>
    <div class="eq-desc">Checks that the total bolt stress under load does not exceed the bolt proof strength S<sub>p</sub>. Proof strength is the guaranteed no-permanent-deformation limit per ISO 898.</div>
    <div class="eq-block" id="eq-yield">
n<sub>y</sub> = S<sub>p</sub> / &sigma;<sub>b</sub> = S<sub>p</sub> / (F<sub>b</sub> / A<sub>t</sub>)

Bolt exceeds proof load when n<sub>y</sub> &lt; 1.0</div>
  </div>

  <div class="eq-card">
    <div class="eq-title">7. SHEAR / SLIP CHECK</div>
    <div class="eq-desc">For friction-grip joints, shear loads are carried by friction between clamped members. The friction capacity depends on the remaining clamp force under the applied axial load.</div>
    <div class="eq-block" id="eq-slip">
F<sub>friction</sub> = &mu; &middot; F<sub>m</sub> &middot; (number of shear planes)

n<sub>slip</sub> = F<sub>friction</sub> / F<sub>s</sub>

Joint slips when n<sub>slip</sub> &lt; 1.0</div>
  </div>

  <div class="eq-card" style="background:#f9f9f9;border-style:dashed">
    <div class="eq-desc" style="color:#888;font-size:10px">Reference: Shigley's Mechanical Engineering Design, 11th Ed, Chapter 8. Budynas &amp; Nisbett.</div>
  </div>

</div><!-- /right -->

</div><!-- /body -->

<!-- ═══ FOOTER ═══ -->
<div id="ftr">
  <span><b>Preload:</b> F<sub>i</sub> = %S<sub>p</sub> &middot; A<sub>t</sub></span>
  <span><b>Torque:</b> T = K &middot; d &middot; F<sub>i</sub></span>
  <span><b>Bolt load:</b> F<sub>b</sub> = F<sub>i</sub> + C&middot;n&middot;F<sub>e</sub></span>
  <span><b>Separation:</b> n<sub>sep</sub> = F<sub>i</sub> / ((1&minus;C)&middot;n&middot;F<sub>e</sub>)</span>
  <span><b>Ref:</b> Shigley 11th Ed, Ch 8</span>
</div>

<script>
"use strict";

/* ═══════════════════════════════════════════════════════════════
   BOLT DATABASE — Metric coarse & fine pitch
   Fields: [label, d_nom(mm), pitch(mm), At(mm^2)]
   At values from ISO 898 / Shigley Table 8-1
   ═══════════════════════════════════════════════════════════════ */
const BOLTS = [
  // Coarse
  ["M3 x 0.5",     3,  0.5,   5.03],
  ["M4 x 0.7",     4,  0.7,   8.78],
  ["M5 x 0.8",     5,  0.8,  14.2],
  ["M6 x 1",       6,  1.0,  20.1],
  ["M8 x 1.25",    8,  1.25, 36.6],
  ["M10 x 1.5",   10,  1.5,  58.0],
  ["M12 x 1.75",  12,  1.75, 84.3],
  ["M14 x 2",     14,  2.0, 115],
  ["M16 x 2",     16,  2.0, 157],
  ["M18 x 2.5",   18,  2.5, 192],
  ["M20 x 2.5",   20,  2.5, 245],
  ["M22 x 2.5",   22,  2.5, 303],
  ["M24 x 3",     24,  3.0, 353],
  ["M27 x 3",     27,  3.0, 459],
  ["M30 x 3.5",   30,  3.5, 561],
  ["M33 x 3.5",   33,  3.5, 694],
  ["M36 x 4",     36,  4.0, 817],
  // Fine pitch (common sizes)
  ["M8 x 1 fine",   8, 1.0,  39.2],
  ["M10 x 1.25 fine",10,1.25, 61.2],
  ["M12 x 1.25 fine",12,1.25, 92.1],
  ["M14 x 1.5 fine",14,1.5, 125],
  ["M16 x 1.5 fine",16,1.5, 167],
  ["M18 x 1.5 fine",18,1.5, 216],
  ["M20 x 1.5 fine",20,1.5, 272],
  ["M22 x 1.5 fine",22,1.5, 333],
  ["M24 x 2 fine",  24,2.0, 384],
  ["M30 x 2 fine",  30,2.0, 621],
  ["M36 x 3 fine",  36,3.0, 865],
];

/* Property classes: [Sp(MPa), Sy(MPa), Sut(MPa)] */
const CLASSES = {
  "4.6":  [225, 240, 400],
  "8.8":  [600, 640, 830],
  "10.9": [830, 940, 1040],
  "12.9": [970, 1100, 1220],
};

/* Clamped member material E values (GPa) */
const MAT_E = {
  steel: 207,
  aluminum: 71,
  cast_iron: 100,
  brass: 97,
  titanium: 114,
};

/* ═══ Populate bolt dropdown ═══ */
(function(){
  const sel = document.getElementById('in-bolt');
  BOLTS.forEach((b,i) => {
    const o = document.createElement('option');
    o.value = i; o.textContent = b[0];
    if(b[0]==='M10 x 1.5') o.selected = true;
    sel.appendChild(o);
  });
})();

/* ═══ Member list ═══ */
let members = [
  {t: 12, mat: 'steel'},
  {t: 12, mat: 'steel'},
];

function renderMembers(){
  const el = document.getElementById('members-list');
  el.innerHTML = '';
  members.forEach((m,i) => {
    const row = document.createElement('div');
    row.className = 'mrow';
    row.innerHTML = `<span class="lbl">${i+1}</span>
      <input type="number" value="${m.t}" step="any" min="0.1"
        onchange="members[${i}].t=parseFloat(this.value);updateGrip()">
      <span class="unit">mm</span>
      <select onchange="members[${i}].mat=this.value">
        ${Object.keys(MAT_E).map(k=>`<option value="${k}"${k===m.mat?' selected':''}>${k}</option>`).join('')}
      </select>`;
    el.appendChild(row);
  });
  updateGrip();
}

function addMember(){ members.push({t:10, mat:'steel'}); renderMembers(); }
function removeMember(){ if(members.length>1){ members.pop(); renderMembers(); } }

function updateGrip(){
  const grip = members.reduce((s,m) => s + (parseFloat(m.t)||0), 0);
  document.getElementById('in-grip').value = grip.toFixed(2);
}

/* ═══ Dropdown change handlers ═══ */
function boltChanged(){
  const b = BOLTS[document.getElementById('in-bolt').value];
  document.getElementById('in-d').value = b[1];
  document.getElementById('in-At').value = b[3];
  document.getElementById('in-pitch').value = b[2];
  classChanged();
}

function classChanged(){
  const cls = CLASSES[document.getElementById('in-class').value];
  document.getElementById('in-Sp').value = cls[0];
  document.getElementById('in-Sy').value = cls[1];
  document.getElementById('in-Sut').value = cls[2];
}

/* K factor custom toggle */
document.getElementById('in-K').addEventListener('change', function(){
  document.getElementById('row-Kcustom').style.display = this.value==='custom'?'flex':'none';
});

/* ═══ Tab switching ═══ */
function showTab(name){
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  document.getElementById('tab-detail').style.display = name==='detail'?'flex':'none';
  document.getElementById('tab-sweep').style.display = name==='sweep'?'flex':'none';
  event.target.classList.add('active');
  if(name==='detail' && cache) redrawAll();
}

/* ═══════════════════════════════════════════════════════════════
   ENGINEERING CALCULATIONS
   ═══════════════════════════════════════════════════════════════ */

function getK(){
  const sel = document.getElementById('in-K');
  if(sel.value === 'custom') return parseFloat(document.getElementById('in-Kcustom').value);
  return parseFloat(sel.value);
}

/* Bolt stiffness kb (stepped cylinder model)
   Shigley Eq 8-17:
   kb = Ad*At*E / (Ad*lt + At*ld)
   where ld = unthreaded shank length in grip, lt = threaded length in grip
   Ad = pi/4 * d^2
*/
function calcKb(d, At, pitch, grip, jointType){
  // Shigley Eq 8-17 with effective lengths per Fig 8-21:
  //   kb = Ad*At*E / (Ad*lt + At*ld)
  //
  // The bolt is modeled as two springs in series:
  //   - unthreaded shank portion (area Ad, length ld)
  //   - threaded portion (area At, length lt)
  //
  // Per Shigley, the effective total bolt length for stiffness is:
  //   l_eff = grip + 0.4d (head side) + 0.4d (nut side)
  // The 0.4d terms account for compliance in the head and nut,
  // which extend BEYOND the grip — they do not inflate the grip itself.
  //
  // ld and lt must partition this total effective length.

  const E = 207000; // bolt steel E in MPa (= N/mm^2)
  const Ad = Math.PI/4 * d*d;

  // Total effective bolt length
  const l_eff = grip + 0.4*d + 0.4*d;  // grip + head + nut compliance

  // Thread length on the bolt per ISO 898 / Shigley Table A-31
  const Lbolt = grip + 1.5*d; // estimated bolt length
  let LT; // total thread length on bolt
  if(Lbolt <= 125) LT = 2*d + 6;
  else if(Lbolt <= 200) LT = 2*d + 12;
  else LT = 2*d + 25;

  // Threaded length within the grip zone
  let lt_grip = LT - (Lbolt - grip);
  lt_grip = Math.max(0, Math.min(lt_grip, grip));
  const ld_grip = grip - lt_grip;

  // Effective lengths: shank side gets +0.4d (head), thread side gets +0.4d (nut)
  const ld_eff = ld_grip + 0.4*d;
  const lt_eff = lt_grip + 0.4*d;
  // Note: ld_eff + lt_eff = grip + 0.8d = l_eff (always consistent)

  if(Ad*lt_eff + At*ld_eff === 0) return {kb: E * At / grip, Ad, ld_eff, lt_eff, l_eff};

  const kb = (Ad * At * E) / (Ad * lt_eff + At * ld_eff);
  return {kb, Ad, ld_eff, lt_eff, l_eff};
}

/* Joint stiffness km (Shigley frustum cone method)
   Uses the simplified formula from Shigley Eq 8-22:
   km = 0.5774 * pi * E * d / (2 * ln(5 * (0.5774*l + 0.5*d) / (0.5774*l + 2.5*d)))
   For multi-material joints, use series combination of individual frustums.
*/
function calcKm(d, grip, membersArr){
  // Frustum half-angle alpha = 30 deg
  const alpha = 30 * Math.PI/180;
  const tanA = Math.tan(alpha); // 0.5774

  // Bearing diameter under bolt head / washer
  const D_bear = 1.5 * d; // washer OD approximation

  // For each member, compute frustum stiffness and combine in series
  // Each member acts as a frustum with thickness = member thickness
  // For simplicity, use Shigley's single-frustum formula per member:
  // k_i = (pi * E_i * d * tan(alpha)) /
  //        ln( ((2*t_i*tan(alpha) + D_bear - d)*(D_bear + d)) /
  //            ((2*t_i*tan(alpha) + D_bear + d)*(D_bear - d)) )

  let km_inv = 0;
  for(let i = 0; i < membersArr.length; i++){
    const t = membersArr[i].t;
    const E = MAT_E[membersArr[i].mat] * 1000; // GPa to MPa (N/mm^2)
    if(t <= 0 || E <= 0) continue;

    const num = (2*t*tanA + D_bear - d) * (D_bear + d);
    const den = (2*t*tanA + D_bear + d) * (D_bear - d);
    if(den <= 0 || num <= 0) continue;

    const ki = (Math.PI * E * d * tanA) / Math.log(num / den);
    km_inv += 1/ki;
  }

  if(km_inv === 0) return 1e12; // rigid fallback
  return 1/km_inv; // N/mm
}

/* Run single-point calculation. Returns results object or null. */
function calcJoint(boltIdx, classKey, Fe, Fs, nshear, loadN, K, pctSp, mu, membersArr, washer, jtype){
  const b = BOLTS[boltIdx];
  const cls = CLASSES[classKey];
  const d = b[1], pitch = b[2], At = b[3];
  const Sp = cls[0], Sy = cls[1], Sut = cls[2];

  const grip = membersArr.reduce((s,m) => s + m.t, 0);
  if(grip <= 0) return null;

  const kbObj = calcKb(d, At, pitch, grip, jtype);
  const kb = kbObj.kb, Ad = kbObj.Ad, ld_eff = kbObj.ld_eff, lt_eff = kbObj.lt_eff, l_eff = kbObj.l_eff;
  const km = calcKm(d, grip, membersArr);
  const C = kb / (kb + km);

  // Preload
  const Fi = (pctSp/100) * Sp * At; // N
  const T = K * d * Fi / 1000; // N*m (d in mm, so /1000)

  // Bolt load under external axial force
  // Load introduction factor n scales how much of Fe goes through the bolt
  const Fb = Fi + C * loadN * Fe;
  const Fm = Fi - (1-C) * loadN * Fe; // remaining clamp

  // Stresses
  const sigb = Fb / At; // MPa

  // Safety factors
  const n_sep = (Fe > 0) ? Fi / ((1-C) * loadN * Fe) : Infinity;
  const n_y = (sigb > 0) ? Sp / sigb : Infinity;  // proof strength per Shigley Ch 8

  // Shear/slip
  let n_slip = Infinity;
  if(Fs > 0){
    // Friction capacity = mu * remaining clamp force * number of shear planes
    // Use Fm (clamp remaining under axial load) for conservatism
    const clamp = Math.max(0, Fm);
    const friction_cap = mu * clamp * nshear;
    n_slip = friction_cap / Fs;
  }

  return {
    label: b[0], d, pitch, At, Ad, Sp, Sy, Sut,
    classKey, grip, ld_eff, lt_eff, l_eff,
    kb, km, C,
    Fi, T, Fe, Fs,
    Fb, Fm, sigb,
    n_sep, n_y, n_slip,
    K, pctSp, loadN, mu, nshear,
  };
}

/* ═══ Read inputs and calculate ═══ */
let cache = null;

function readInputs(){
  return {
    boltIdx: parseInt(document.getElementById('in-bolt').value),
    classKey: document.getElementById('in-class').value,
    Fe: parseFloat(document.getElementById('in-Fe').value) || 0,
    Fs: parseFloat(document.getElementById('in-Fs').value) || 0,
    nshear: parseInt(document.getElementById('in-nshear').value) || 1,
    loadN: parseFloat(document.getElementById('in-loadn').value) || 0.5,
    K: getK(),
    pctSp: parseFloat(document.getElementById('in-pct').value) || 75,
    mu: parseFloat(document.getElementById('in-mu').value) || 0.15,
    washer: document.getElementById('in-washer').value,
    jtype: document.getElementById('in-jtype').value,
    members: members.map(m => ({t: parseFloat(m.t)||0, mat: m.mat})),
  };
}

function calculate(){
  const inp = readInputs();
  const r = calcJoint(inp.boltIdx, inp.classKey, inp.Fe, inp.Fs, inp.nshear,
                       inp.loadN, inp.K, inp.pctSp, inp.mu, inp.members, inp.washer, inp.jtype);
  if(!r){ alert('Check inputs.'); return; }
  cache = r;
  displayResults(r);
  redrawAll();
}

function fmt(v, dec){
  if(v === Infinity || v === -Infinity) return '\u221e';
  if(isNaN(v)) return '\u2014';
  if(Math.abs(v) >= 1e6) return v.toExponential(2);
  return v.toFixed(dec !== undefined ? dec : 1);
}

function sfClass(v){
  if(v === Infinity) return 'sf-pass';
  if(v >= 1.5) return 'sf-pass';
  if(v >= 1.0) return 'sf-warn';
  return 'sf-fail';
}

function displayResults(r){
  document.getElementById('r-kb').textContent = fmt(r.kb, 0);
  document.getElementById('r-km').textContent = fmt(r.km, 0);
  document.getElementById('r-C').textContent = fmt(r.C, 4);

  document.getElementById('r-Fi').textContent = fmt(r.Fi, 0);
  document.getElementById('r-T').textContent = fmt(r.T, 1);

  document.getElementById('r-Fb').textContent = fmt(r.Fb, 0);
  document.getElementById('r-Fm').textContent = fmt(r.Fm, 0);
  document.getElementById('r-sigb').textContent = fmt(r.sigb, 1);

  const nsep = document.getElementById('r-nsep');
  nsep.textContent = fmt(r.n_sep, 2);
  nsep.className = 'oval ' + sfClass(r.n_sep);

  const ny = document.getElementById('r-ny');
  ny.textContent = fmt(r.n_y, 2);
  ny.className = 'oval ' + sfClass(r.n_y);

  const nslip = document.getElementById('r-nslip');
  if(r.Fs <= 0){
    nslip.textContent = 'N/A';
    nslip.className = 'oval';
  } else {
    nslip.textContent = fmt(r.n_slip, 2);
    nslip.className = 'oval ' + sfClass(r.n_slip);
  }

  updateEquations(r);
}

function updateEquations(r){
  const v = (x, dec) => '<span class="eq-val">' + fmt(x, dec) + '</span>';
  const res = (x, dec) => '<span class="eq-res">' + fmt(x, dec) + '</span>';

  const ld_grip = r.ld_eff - 0.4*r.d;
  const lt_grip = r.lt_eff - 0.4*r.d;
  document.getElementById('eq-kb').innerHTML =
    'A<sub>d</sub> = &pi;d&sup2;/4 = &pi;&middot;' + v(r.d,1) + '&sup2;/4 = ' + v(r.Ad,2) + ' mm&sup2;\n\n' +
    'Grip partitioning (must sum to grip):\n' +
    '  l<sub>d,grip</sub> = ' + v(ld_grip,2) + ' mm  (unthreaded shank in grip)\n' +
    '  l<sub>t,grip</sub> = ' + v(lt_grip,2) + ' mm  (threaded in grip)\n' +
    '  check: ' + v(ld_grip,2) + ' + ' + v(lt_grip,2) + ' = ' + v(ld_grip+lt_grip,2) + ' mm = grip &check;\n\n' +
    'Effective lengths (add 0.4d for head/nut):\n' +
    '  l<sub>d</sub> = ' + v(ld_grip,2) + ' + 0.4&middot;' + v(r.d,1) + ' = ' + v(r.ld_eff,2) + ' mm\n' +
    '  l<sub>t</sub> = ' + v(lt_grip,2) + ' + 0.4&middot;' + v(r.d,1) + ' = ' + v(r.lt_eff,2) + ' mm\n' +
    '  l<sub>eff</sub> = ' + v(r.ld_eff,2) + ' + ' + v(r.lt_eff,2) + ' = ' + v(r.l_eff,2) + ' mm\n\n' +
    'k<sub>b</sub> = (A<sub>d</sub>&middot;A<sub>t</sub>&middot;E) / (A<sub>d</sub>&middot;l<sub>t</sub> + A<sub>t</sub>&middot;l<sub>d</sub>)\n' +
    'k<sub>b</sub> = (' + v(r.Ad,1) + '&middot;' + v(r.At,1) + '&middot;207000) /\n' +
    '     (' + v(r.Ad,1) + '&middot;' + v(r.lt_eff,2) + ' + ' + v(r.At,1) + '&middot;' + v(r.ld_eff,2) + ')\n' +
    'k<sub>b</sub> = ' + res(r.kb, 0) + ' N/mm';

  // Recompute individual ki values for display
  const D_bear = 1.5 * r.d;
  const tanA = 0.5774;
  let kmLines = 'D = 1.5 &middot; ' + v(r.d,1) + ' = ' + v(D_bear, 1) + ' mm  (bearing dia.)\n' +
    '&alpha; = 30&deg;,  tan&alpha; = 0.5774\n';
  const kiValues = [];
  for(let i = 0; i < members.length; i++){
    const t = parseFloat(members[i].t) || 0;
    const mat = members[i].mat;
    const Ei = MAT_E[mat] * 1000;
    if(t <= 0 || Ei <= 0) continue;
    const num = (2*t*tanA + D_bear - r.d) * (D_bear + r.d);
    const den = (2*t*tanA + D_bear + r.d) * (D_bear - r.d);
    if(den <= 0 || num <= 0) continue;
    const ki = (Math.PI * Ei * r.d * tanA) / Math.log(num / den);
    kiValues.push(ki);
    kmLines += '\nMember ' + (i+1) + ': ' + mat + ', t=' + v(t,1) + ' mm, E=' + v(Ei/1000,0) + ' GPa\n';
    kmLines += '  k<sub>' + (i+1) + '</sub> = (&pi;&middot;' + v(Ei,0) + '&middot;' + v(r.d,1) + '&middot;0.5774) / ln(...)\n';
    kmLines += '  k<sub>' + (i+1) + '</sub> = ' + v(ki, 0) + ' N/mm\n';
  }
  if(kiValues.length > 1){
    kmLines += '\n1/k<sub>m</sub> = ' + kiValues.map((_,i) => '1/k<sub>'+(i+1)+'</sub>').join(' + ') + '\n';
    kmLines += '1/k<sub>m</sub> = ' + kiValues.map(ki => v(1/ki, 8)).join(' + ') + '\n';
  }
  kmLines += '\nk<sub>m</sub> = ' + res(r.km, 0) + ' N/mm';
  document.getElementById('eq-km').innerHTML = kmLines;

  document.getElementById('eq-preload').innerHTML =
    'C = k<sub>b</sub> / (k<sub>b</sub> + k<sub>m</sub>) = ' + v(r.kb,0) + ' / (' + v(r.kb,0) + ' + ' + v(r.km,0) + ')\n' +
    'C = ' + res(r.C, 4) + '\n\n' +
    'F<sub>i</sub> = ' + v(r.pctSp/100,2) + ' &middot; ' + v(r.Sp,0) + ' &middot; ' + v(r.At,1) + '\n' +
    'F<sub>i</sub> = ' + res(r.Fi, 0) + ' N\n\n' +
    'T = ' + v(r.K,2) + ' &middot; ' + v(r.d,1) + ' &middot; ' + v(r.Fi,0) + ' / 1000\n' +
    'T = ' + res(r.T, 1) + ' N&middot;m';

  document.getElementById('eq-loads').innerHTML =
    'F<sub>b</sub> = F<sub>i</sub> + C&middot;n&middot;F<sub>e</sub> = ' + v(r.Fi,0) + ' + ' + v(r.C,4) + '&middot;' + v(r.loadN,2) + '&middot;' + v(r.Fe,0) + '\n' +
    'F<sub>b</sub> = ' + res(r.Fb, 0) + ' N\n\n' +
    'F<sub>m</sub> = F<sub>i</sub> &minus; (1&minus;C)&middot;n&middot;F<sub>e</sub> = ' + v(r.Fi,0) + ' &minus; ' + v(1-r.C,4) + '&middot;' + v(r.loadN,2) + '&middot;' + v(r.Fe,0) + '\n' +
    'F<sub>m</sub> = ' + res(r.Fm, 0) + ' N\n\n' +
    '&sigma;<sub>b</sub> = F<sub>b</sub> / A<sub>t</sub> = ' + v(r.Fb,0) + ' / ' + v(r.At,1) + '\n' +
    '&sigma;<sub>b</sub> = ' + res(r.sigb, 1) + ' MPa';

  const nC = r.loadN, omc = 1 - r.C;
  document.getElementById('eq-sep').innerHTML =
    'n<sub>sep</sub> = F<sub>i</sub> / ((1 &minus; C) &middot; n &middot; F<sub>e</sub>)\n' +
    'n<sub>sep</sub> = ' + v(r.Fi,0) + ' / (' + v(omc,4) + ' &middot; ' + v(nC,2) + ' &middot; ' + v(r.Fe,0) + ')\n' +
    'n<sub>sep</sub> = ' + res(r.n_sep, 2) + (r.n_sep>=1.0 ? '  &check; OK' : '  &#10007; SEPARATION');

  document.getElementById('eq-yield').innerHTML =
    'n<sub>y</sub> = S<sub>p</sub> / &sigma;<sub>b</sub> = ' + v(r.Sp,0) + ' / ' + v(r.sigb,1) + '\n' +
    'n<sub>y</sub> = ' + res(r.n_y, 2) + (r.n_y>=1.0 ? '  &check; OK' : '  &#10007; EXCEEDS PROOF');

  if(r.Fs > 0){
    const Fm_clamp = Math.max(0, r.Fm);
    const Ffrict = r.mu * Fm_clamp * r.nshear;
    document.getElementById('eq-slip').innerHTML =
      'F<sub>friction</sub> = &mu; &middot; F<sub>m</sub> &middot; N<sub>planes</sub>\n' +
      'F<sub>friction</sub> = ' + v(r.mu,2) + ' &middot; ' + v(Fm_clamp,0) + ' &middot; ' + v(r.nshear,0) + ' = ' + v(Ffrict,0) + ' N\n\n' +
      'n<sub>slip</sub> = ' + v(Ffrict,0) + ' / ' + v(r.Fs,0) + '\n' +
      'n<sub>slip</sub> = ' + res(r.n_slip, 2) + (r.n_slip>=1.0 ? '  &check; OK' : '  &#10007; SLIP');
  } else {
    document.getElementById('eq-slip').innerHTML =
      'No shear load applied (F<sub>s</sub> = 0)\n' +
      'Shear/slip check not required.';
  }
}

/* ═══════════════════════════════════════════════════════════════
   SWEEP MODE
   ═══════════════════════════════════════════════════════════════ */
let sweepResults = [];

function doSweep(){
  const inp = readInputs();
  sweepResults = [];

  // Sweep coarse-pitch bolts M5 through M36 x all classes
  const coarseBolts = BOLTS.filter(b => !b[0].includes('fine') && b[1] >= 5);
  const classKeys = Object.keys(CLASSES);

  coarseBolts.forEach(b => {
    const idx = BOLTS.indexOf(b);
    classKeys.forEach(ck => {
      const r = calcJoint(idx, ck, inp.Fe, inp.Fs, inp.nshear,
                          inp.loadN, inp.K, inp.pctSp, inp.mu, inp.members, inp.washer, inp.jtype);
      if(r) sweepResults.push(r);
    });
  });

  renderSweepTable();
  showTab('sweep');
  // fix tab highlight
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.tab')[1].classList.add('active');
}

function renderSweepTable(){
  const tbody = document.getElementById('sweep-body');
  tbody.innerHTML = '';

  sweepResults.forEach((r, i) => {
    const pass_sep = r.n_sep >= 1.0;
    const pass_y = r.n_y >= 1.0;
    const pass_slip = r.Fs <= 0 || r.n_slip >= 1.0;
    const allPass = pass_sep && pass_y && pass_slip;

    const tr = document.createElement('tr');
    tr.onclick = () => selectSweepRow(i);
    tr.innerHTML = `
      <td>${r.label}</td>
      <td>${r.classKey}</td>
      <td>${fmt(r.At,1)}</td>
      <td>${fmt(r.Fi,0)}</td>
      <td>${fmt(r.T,1)}</td>
      <td>${fmt(r.C,3)}</td>
      <td class="${sfClass(r.n_sep)}">${fmt(r.n_sep,2)}</td>
      <td class="${sfClass(r.n_y)}">${fmt(r.n_y,2)}</td>
      <td class="${r.Fs<=0?'':sfClass(r.n_slip)}">${r.Fs<=0?'N/A':fmt(r.n_slip,2)}</td>
      <td>${allPass?'<span class="pass-tag">PASS</span>':'<span class="fail-tag">FAIL</span>'}</td>`;
    tbody.appendChild(tr);
  });
}

function selectSweepRow(idx){
  const r = sweepResults[idx];
  if(!r) return;

  // Highlight row
  document.querySelectorAll('#sweep-tbl tr').forEach(tr => tr.classList.remove('sel'));
  document.querySelectorAll('#sweep-tbl tbody tr')[idx].classList.add('sel');

  // Update left-panel bolt selection to match
  const bIdx = BOLTS.findIndex(b => b[0]===r.label);
  if(bIdx >= 0) document.getElementById('in-bolt').value = bIdx;
  document.getElementById('in-class').value = r.classKey;
  boltChanged();

  // Show results
  cache = r;
  displayResults(r);
}

/* ═══════════════════════════════════════════════════════════════
   CANVAS DRAWING
   ═══════════════════════════════════════════════════════════════ */
const CANVASES = ['cv-joint', 'cv-force'];

function sizeAll(){
  CANVASES.forEach(id => {
    const cv = document.getElementById(id);
    const wrap = cv.parentElement;
    const dpr = window.devicePixelRatio || 1;
    const w = wrap.clientWidth, h = wrap.clientHeight;
    if(cv.width !== Math.round(w*dpr) || cv.height !== Math.round(h*dpr)){
      cv.width = Math.round(w*dpr);
      cv.height = Math.round(h*dpr);
      cv.style.width = w + 'px';
      cv.style.height = h + 'px';
    }
  });
}

function redrawAll(){
  sizeAll();
  if(!cache) return;
  drawJoint(cache);
  drawForceTriangle(cache);
}

/* ── Joint Cross-Section Schematic ── */
function drawJoint(r){
  const cv = document.getElementById('cv-joint');
  const ctx = cv.getContext('2d');
  const dpr = window.devicePixelRatio || 1;
  const W = cv.width, H = cv.height;
  ctx.clearRect(0,0,W,H);
  ctx.save();
  ctx.scale(dpr, dpr);
  const w = W/dpr, h = H/dpr;

  const pad = 30;
  const cx = w/2, cy = h/2;

  // Scale: map bolt diameter to reasonable pixel size
  const d = r.d;
  const grip = r.grip;
  const maxDim = Math.max(d * 3, grip);
  const scale = Math.min((w - 2*pad) / (d*4), (h - 2*pad) / (grip * 1.3));

  const ds = d * scale; // bolt diameter in pixels
  const gs = grip * scale; // grip in pixels

  // Bolt head
  const headH = ds * 0.65;
  const headW = ds * 1.6;
  const boltTop = cy - gs/2 - headH;

  // Draw clamped members
  let yOff = cy - gs/2;
  const memberW = ds * 3;
  const memberColors = ['#e0e0e0','#d0d0d0','#c8c8c8','#c0c0c0','#b8b8b8'];
  const inp_members = members.map(m => ({t: parseFloat(m.t)||0, mat: m.mat}));

  inp_members.forEach((m, i) => {
    const ts = m.t * scale;
    ctx.fillStyle = memberColors[i % memberColors.length];
    ctx.strokeStyle = '#888';
    ctx.lineWidth = 1;
    ctx.fillRect(cx - memberW/2, yOff, memberW, ts);
    ctx.strokeRect(cx - memberW/2, yOff, memberW, ts);

    // Material label
    ctx.fillStyle = '#555';
    ctx.font = '10px Courier New';
    ctx.textAlign = 'left';
    ctx.fillText(m.mat + ' ' + m.t + 'mm', cx + memberW/2 + 6, yOff + ts/2 + 4);

    // Bolt hole (white)
    ctx.fillStyle = '#fff';
    ctx.fillRect(cx - ds*0.55/2, yOff, ds*0.55, ts);

    yOff += ts;
  });

  // Draw bolt shaft
  const shaftTop = cy - gs/2;
  const shaftBot = cy + gs/2;
  ctx.fillStyle = '#546e7a';
  ctx.fillRect(cx - ds*0.4/2, shaftTop - headH, ds*0.4, gs + headH + ds*0.5);

  // Thread hatching on lower portion
  const threadStart = shaftBot - gs * 0.4;
  ctx.strokeStyle = '#37474f';
  ctx.lineWidth = 0.5;
  for(let y = threadStart; y < shaftBot + ds*0.3; y += 3){
    ctx.beginPath();
    ctx.moveTo(cx - ds*0.4/2 - 1, y);
    ctx.lineTo(cx + ds*0.4/2 + 1, y);
    ctx.stroke();
  }

  // Bolt head
  ctx.fillStyle = '#455a64';
  ctx.fillRect(cx - headW/2, shaftTop - headH, headW, headH);
  ctx.strokeStyle = '#333';
  ctx.lineWidth = 1;
  ctx.strokeRect(cx - headW/2, shaftTop - headH, headW, headH);

  // Nut (if through-bolt)
  if(r.classKey){ // always draw nut for through-bolt
    const nutH = ds * 0.6;
    const nutW = headW;
    ctx.fillStyle = '#455a64';
    ctx.fillRect(cx - nutW/2, shaftBot, nutW, nutH);
    ctx.strokeStyle = '#333';
    ctx.strokeRect(cx - nutW/2, shaftBot, nutW, nutH);
  }

  // Dimension: grip length
  const dimX = cx - memberW/2 - 20;
  ctx.strokeStyle = '#1565c0';
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(dimX, cy - gs/2);
  ctx.lineTo(dimX, cy + gs/2);
  ctx.stroke();
  // Arrowheads
  [cy - gs/2, cy + gs/2].forEach((y, i) => {
    const dir = i === 0 ? 1 : -1;
    ctx.beginPath();
    ctx.moveTo(dimX, y);
    ctx.lineTo(dimX - 3, y + dir*6);
    ctx.lineTo(dimX + 3, y + dir*6);
    ctx.closePath();
    ctx.fillStyle = '#1565c0';
    ctx.fill();
  });
  ctx.fillStyle = '#1565c0';
  ctx.font = '11px Courier New';
  ctx.textAlign = 'right';
  ctx.save();
  ctx.translate(dimX - 6, cy);
  ctx.rotate(-Math.PI/2);
  ctx.fillText('l = ' + fmt(r.grip,1) + ' mm', 0, 0);
  ctx.restore();

  // Force arrow (Fe)
  if(r.Fe > 0){
    const arrX = cx + memberW/2 + 30;
    const arrY1 = cy + gs/2 + 20;
    const arrY2 = cy;
    ctx.strokeStyle = '#c0392b';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(arrX, arrY1);
    ctx.lineTo(arrX, arrY2);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(arrX, arrY2);
    ctx.lineTo(arrX - 5, arrY2 + 10);
    ctx.lineTo(arrX + 5, arrY2 + 10);
    ctx.closePath();
    ctx.fillStyle = '#c0392b';
    ctx.fill();
    ctx.fillStyle = '#c0392b';
    ctx.font = 'bold 11px Courier New';
    ctx.textAlign = 'left';
    ctx.fillText('Fe = ' + fmt(r.Fe,0) + ' N', arrX + 8, cy + 4);
  }

  // Title
  ctx.fillStyle = '#333';
  ctx.font = 'bold 11px Courier New';
  ctx.textAlign = 'center';
  ctx.fillText('JOINT CROSS-SECTION', w/2, 16);

  // Bolt label
  ctx.fillStyle = '#1565c0';
  ctx.font = '11px Courier New';
  ctx.textAlign = 'center';
  ctx.fillText(r.label + '  Class ' + r.classKey, w/2, h - 8);

  ctx.restore();
}

/* ── Force Triangle / Joint Diagram ── */
function drawForceTriangle(r){
  const cv = document.getElementById('cv-force');
  const ctx = cv.getContext('2d');
  const dpr = window.devicePixelRatio || 1;
  const W = cv.width, H = cv.height;
  ctx.clearRect(0,0,W,H);
  ctx.save();
  ctx.scale(dpr, dpr);
  const w = W/dpr, h = H/dpr;

  const pad = {l:60, r:30, t:28, b:30};
  const pw = w - pad.l - pad.r;
  const ph = h - pad.t - pad.b;

  // Title
  ctx.fillStyle = '#333';
  ctx.font = 'bold 11px Courier New';
  ctx.textAlign = 'center';
  ctx.fillText('FORCE DIAGRAM (F vs External Load)', w/2, 14);

  // Axes: x = external load (0 to Fe*1.5 or enough to show separation)
  // y = force (bolt force Fb, clamp force Fm)
  const Fe = r.Fe;
  const n = r.loadN;
  const C = r.C;
  const Fi = r.Fi;

  // X range: 0 to max(Fe*1.3, separation load * 1.1)
  const Fe_sep = (Fe > 0 && (1-C)*n > 0) ? Fi / ((1-C)*n) : Fe * 2;
  const xMax = Math.max(Fe * 1.3, Fe_sep * 1.1, 1000);

  // Y range: 0 to max bolt load * 1.2
  const Fb_max = Fi + C * n * xMax;
  const yMax = Math.max(Fb_max, Fi * 1.3);

  function px(fe){ return pad.l + (fe / xMax) * pw; }
  function py(f){ return pad.t + ph - (f / yMax) * ph; }

  // Grid
  ctx.strokeStyle = '#e0e0e0';
  ctx.lineWidth = 0.5;
  for(let i = 0; i <= 5; i++){
    const y = pad.t + ph * i / 5;
    ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(pad.l+pw, y); ctx.stroke();
    const x = pad.l + pw * i / 5;
    ctx.beginPath(); ctx.moveTo(x, pad.t); ctx.lineTo(x, pad.t+ph); ctx.stroke();
  }

  // Axes
  ctx.strokeStyle = '#333';
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(pad.l, pad.t);
  ctx.lineTo(pad.l, pad.t + ph);
  ctx.lineTo(pad.l + pw, pad.t + ph);
  ctx.stroke();

  // Axis labels
  ctx.fillStyle = '#555';
  ctx.font = '10px Courier New';
  ctx.textAlign = 'center';
  ctx.fillText('External Load Fe (N)', pad.l + pw/2, h - 4);
  ctx.save();
  ctx.translate(12, pad.t + ph/2);
  ctx.rotate(-Math.PI/2);
  ctx.fillText('Force (N)', 0, 0);
  ctx.restore();

  // Tick labels
  ctx.textAlign = 'center';
  ctx.font = '9px Courier New';
  for(let i = 0; i <= 5; i++){
    const feVal = xMax * i / 5;
    ctx.fillText(fmt(feVal, 0), px(feVal), pad.t + ph + 14);
  }
  ctx.textAlign = 'right';
  for(let i = 0; i <= 5; i++){
    const fVal = yMax * i / 5;
    ctx.fillText(fmt(fVal, 0), pad.l - 4, py(fVal) + 4);
  }

  // Separation region (shade red beyond Fe_sep)
  if(Fe_sep < xMax && Fe_sep > 0){
    ctx.fillStyle = 'rgba(192, 57, 43, 0.08)';
    ctx.fillRect(px(Fe_sep), pad.t, px(xMax) - px(Fe_sep), ph);

    // Separation line
    ctx.strokeStyle = '#c0392b';
    ctx.lineWidth = 1;
    ctx.setLineDash([4,3]);
    ctx.beginPath();
    ctx.moveTo(px(Fe_sep), pad.t);
    ctx.lineTo(px(Fe_sep), pad.t + ph);
    ctx.stroke();
    ctx.setLineDash([]);

    ctx.fillStyle = '#c0392b';
    ctx.font = '9px Courier New';
    ctx.textAlign = 'left';
    ctx.fillText('SEPARATION', px(Fe_sep) + 4, pad.t + 12);
  }

  // Bolt load line: Fb = Fi + C*n*Fe
  ctx.strokeStyle = '#1565c0';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(px(0), py(Fi));
  ctx.lineTo(px(xMax), py(Fi + C*n*xMax));
  ctx.stroke();

  // Clamp force line: Fm = Fi - (1-C)*n*Fe (until separation)
  ctx.strokeStyle = '#27ae60';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(px(0), py(Fi));
  const fe_zero = (1-C)*n > 0 ? Fi/((1-C)*n) : xMax;
  const feEnd = Math.min(fe_zero, xMax);
  ctx.lineTo(px(feEnd), py(Math.max(0, Fi - (1-C)*n*feEnd)));
  ctx.stroke();

  // If clamp goes to zero before xMax, draw dashed zero line
  if(fe_zero < xMax){
    ctx.strokeStyle = '#27ae60';
    ctx.lineWidth = 1;
    ctx.setLineDash([3,3]);
    ctx.beginPath();
    ctx.moveTo(px(fe_zero), py(0));
    ctx.lineTo(px(xMax), py(0));
    ctx.stroke();
    ctx.setLineDash([]);
  }

  // Preload line (dashed)
  ctx.strokeStyle = '#888';
  ctx.lineWidth = 1;
  ctx.setLineDash([4,4]);
  ctx.beginPath();
  ctx.moveTo(pad.l, py(Fi));
  ctx.lineTo(pad.l + pw, py(Fi));
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.fillStyle = '#888';
  ctx.font = '9px Courier New';
  ctx.textAlign = 'left';
  ctx.fillText('Fi', pad.l + 4, py(Fi) - 4);

  // Operating point marker
  if(Fe > 0){
    const Fb = Fi + C*n*Fe;
    const Fm = Math.max(0, Fi - (1-C)*n*Fe);

    // Bolt point
    ctx.fillStyle = '#1565c0';
    ctx.beginPath();
    ctx.arc(px(Fe), py(Fb), 5, 0, 2*Math.PI);
    ctx.fill();
    ctx.fillStyle = '#1565c0';
    ctx.font = 'bold 10px Courier New';
    ctx.textAlign = 'left';
    ctx.fillText('Fb=' + fmt(Fb,0), px(Fe) + 8, py(Fb) - 2);

    // Clamp point
    ctx.fillStyle = '#27ae60';
    ctx.beginPath();
    ctx.arc(px(Fe), py(Fm), 5, 0, 2*Math.PI);
    ctx.fill();
    ctx.fillText('Fm=' + fmt(Fm,0), px(Fe) + 8, py(Fm) + 12);

    // Vertical line at operating Fe
    ctx.strokeStyle = '#aaa';
    ctx.lineWidth = 0.5;
    ctx.setLineDash([2,2]);
    ctx.beginPath();
    ctx.moveTo(px(Fe), pad.t);
    ctx.lineTo(px(Fe), pad.t + ph);
    ctx.stroke();
    ctx.setLineDash([]);
  }

  // Legend
  const lx = pad.l + pw - 120, ly = pad.t + 10;
  ctx.font = '10px Courier New';
  ctx.lineWidth = 2;

  ctx.strokeStyle = '#1565c0';
  ctx.beginPath(); ctx.moveTo(lx, ly+4); ctx.lineTo(lx+20, ly+4); ctx.stroke();
  ctx.fillStyle = '#1565c0'; ctx.textAlign = 'left';
  ctx.fillText('Bolt Load', lx+24, ly+8);

  ctx.strokeStyle = '#27ae60';
  ctx.beginPath(); ctx.moveTo(lx, ly+18); ctx.lineTo(lx+20, ly+18); ctx.stroke();
  ctx.fillStyle = '#27ae60';
  ctx.fillText('Clamp Force', lx+24, ly+22);

  ctx.restore();
}

/* ═══ Copy to clipboard ═══ */
function copyResults(){
  if(!cache){alert('Run Calculate first.');return;}
  const r = cache;
  const lines = [
    r.label + ', Class ' + r.classKey + ', grip ' + fmt(r.grip,1) + 'mm',
    'Fi=' + fmt(r.Fi,0) + 'N, T=' + fmt(r.T,1) + 'Nm (K=' + fmt(r.K,2) + ')',
    'C=' + fmt(r.C,4) + ', n_sep=' + fmt(r.n_sep,2) + ', n_y=' + fmt(r.n_y,2) +
      (r.Fs > 0 ? ', n_slip=' + fmt(r.n_slip,2) : '') +
      (r.n_sep>=1.0 && r.n_y>=1.0 && (r.Fs<=0||r.n_slip>=1.0) ? ' OK' : ' *** CHECK ***'),
  ];
  navigator.clipboard.writeText(lines.join('\n')).then(() => {
    const btn = document.querySelector('.btnrow .btn:last-child');
    const orig = btn.innerHTML;
    btn.innerHTML = '&#10003;';
    setTimeout(() => btn.innerHTML = orig, 1200);
  });
}

/* ═══ Init ═══ */
renderMembers();
boltChanged();
window.addEventListener('resize', redrawAll);

</script>
</body></html>"""

# ──────────────────────────────────────────────────────────────────────
# Python HTTP server
# ──────────────────────────────────────────────────────────────────────

class _Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("", 0))
        return s.getsockname()[1]


def main() -> None:
    port = _free_port()
    url = f"http://127.0.0.1:{port}"

    server = http.server.HTTPServer(("127.0.0.1", port), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    print()
    print("  ╔══════════════════════════════════════╗")
    print("  ║     BOLTED JOINT ANALYZER            ║")
    print(f"  ║     {url:<33s}║")
    print("  ║     Press Ctrl-C to stop.            ║")
    print("  ╚══════════════════════════════════════╝")
    print()

    webbrowser.open(url)

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n  Stopping server.")
        server.shutdown()
        sys.exit(0)


if __name__ == "__main__":
    main()
