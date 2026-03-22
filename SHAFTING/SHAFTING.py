#!/usr/bin/env python3
"""
SHAFTING.py
────────────────────────────────────────────────────────────────────────────────
Shaft Analysis Tool — browser-based GUI
  3D loading (Fy, Fz, Fx/thrust), stepped diameter, stress concentrations,
  Goodman fatigue check, yield check.

Launch:  python3 SHAFTING.py
Stops:   Ctrl-C in the terminal

Dependencies: Python stdlib only
────────────────────────────────────────────────────────────────────────────────
"""

import http.server
import webbrowser
import threading
import socket
import time
import sys
import json
import os
import math

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Shaft Analysis</title>
<style>
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

body {
  font-family: 'Courier New', Courier, monospace;
  background: #f0f0f0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

#hdr {
  background: #1565c0;
  color: #fff;
  padding: 10px 16px;
  font-size: 13px;
  font-weight: bold;
  flex-shrink: 0;
  letter-spacing: 0.03em;
}

#body {
  display: flex;
  flex: 1;
  overflow: hidden;
  padding: 8px;
  gap: 8px;
  min-height: 0;
}

/* ── Left panel ────────────────────────────────────────────── */
#left {
  width: 390px;
  flex-shrink: 0;
  background: #fff;
  border: 1px solid #ccc;
  overflow-y: auto;
  padding-bottom: 14px;
}

.sec {
  background: #1976d2;
  color: #fff;
  font-size: 12px;
  font-weight: bold;
  padding: 4px 10px;
  margin-top: 10px;
  letter-spacing: 0.06em;
}

.irow {
  display: flex;
  align-items: center;
  padding: 4px 10px;
  gap: 4px;
}
.irow label {
  font-size: 12px;
  color: #222;
  width: 160px;
  flex-shrink: 0;
}
.irow input[type=number] {
  font-family: inherit;
  font-size: 13px;
  width: 80px;
  padding: 3px 5px;
  border: 1px solid #bbb;
  background: #f9f9f9;
  color: #111;
}
.irow input[type=number]:focus { outline: 2px solid #1565c0; }
.unit { font-size: 11px; color: #777; }

.srow { padding: 4px 10px; display: flex; align-items: center; gap: 6px; }
.srow label { font-size: 12px; color: #222; width: 160px; flex-shrink: 0; }
.srow select {
  font-family: inherit; font-size: 12px;
  padding: 3px 5px; border: 1px solid #bbb;
  background: #f9f9f9; color: #111; width: 160px;
}

/* ── Segment table ─────────────────────────────────────────── */
.tbl-wrap { padding: 4px 10px; overflow-x: auto; }
.seg-tbl {
  border-collapse: collapse;
  font-size: 12px;
  width: 100%;
}
.seg-tbl th {
  background: #e8f0fe;
  color: #1565c0;
  padding: 3px 5px;
  border: 1px solid #ccc;
  font-size: 11px;
  text-align: center;
}
.seg-tbl td {
  border: 1px solid #ddd;
  padding: 2px 3px;
  text-align: center;
}
.tinp {
  font-family: 'Courier New', Courier, monospace;
  font-size: 12px;
  width: 52px;
  padding: 2px 3px;
  border: 1px solid #bbb;
  background: #f9f9f9;
  text-align: right;
}
.tinp:focus { outline: 2px solid #1565c0; }
.seg-num { font-size: 11px; color: #888; width: 18px; }

/* ── Load cards ────────────────────────────────────────────── */
#load-cards { padding: 4px 10px; display: flex; flex-direction: column; gap: 6px; }
.load-card {
  border: 1px solid #ccc;
  background: #fafafa;
  padding: 6px 8px;
}
.lc-hdr {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-bottom: 5px;
}
.lc-pos {
  font-family: 'Courier New', Courier, monospace;
  font-size: 12px;
  width: 60px;
  padding: 2px 4px;
  border: 1px solid #bbb;
  background: #e8f0fe;
  text-align: right;
}
.lc-src {
  font-family: 'Courier New', Courier, monospace;
  font-size: 12px;
  flex: 1;
  padding: 2px 4px;
  border: 1px solid #bbb;
  background: #f9f9f9;
}
.lc-grid {
  display: grid;
  grid-template-columns: 32px 58px 34px  32px 58px 34px;
  gap: 2px 4px;
  align-items: center;
}
.lg-lab { font-size: 11px; color: #555; text-align: right; }
.lg-inp {
  font-family: 'Courier New', Courier, monospace;
  font-size: 12px;
  width: 100%;
  padding: 2px 3px;
  border: 1px solid #bbb;
  background: #f9f9f9;
  text-align: right;
}
.lg-inp:focus { outline: 2px solid #1565c0; }

/* ── Buttons ───────────────────────────────────────────────── */
.add-btn {
  display: block;
  margin: 4px 10px;
  padding: 5px 10px;
  background: #e8f0fe;
  color: #1565c0;
  border: 1px solid #90caf9;
  font-family: inherit;
  font-size: 12px;
  cursor: pointer;
}
.add-btn:hover { background: #bbdefb; }

.rm-btn {
  background: #ffebee;
  color: #c62828;
  border: 1px solid #ef9a9a;
  font-family: inherit;
  font-size: 12px;
  padding: 1px 6px;
  cursor: pointer;
}
.rm-btn:hover { background: #ffcdd2; }

#calc-btn {
  display: block;
  margin: 10px 10px 2px;
  width: calc(100% - 20px);
  padding: 9px;
  background: #1565c0;
  color: #fff;
  border: none;
  font-family: inherit;
  font-size: 14px;
  font-weight: bold;
  cursor: pointer;
  letter-spacing: 0.04em;
}
#calc-btn:hover  { background: #0d47a1; }

/* ── Endurance toggle ──────────────────────────────────────── */
.se-toggle { padding: 4px 10px; display: flex; gap: 0; }
.se-toggle button {
  font-family: inherit; font-size: 12px; padding: 4px 12px;
  border: 1px solid #90caf9; background: #e8f0fe; color: #1565c0; cursor: pointer;
}
.se-toggle button.active { background: #1565c0; color: #fff; }
#se-guided, #se-override { display: none; }
#se-guided.show, #se-override.show { display: block; }

/* ── Results ───────────────────────────────────────────────── */
.orow {
  display: flex; align-items: center;
  padding: 4px 10px; gap: 4px;
}
.orow label { font-size: 12px; color: #222; width: 160px; flex-shrink: 0; }
.oval {
  font-family: inherit; font-size: 13px; font-weight: bold;
  width: 80px; padding: 3px 6px;
  background: #dceeff; color: #0d3c87;
  border: 1px solid #aac4e8; text-align: right;
}
.oval.warn { background: #fff3e0; color: #e65100; border-color: #ffb74d; }
.oval.fail { background: #ffebee; color: #b71c1c; border-color: #ef9a9a; }

/* ── Thrust radio ──────────────────────────────────────────── */
.rrow { padding: 4px 10px; font-size: 12px; display: flex; align-items: center; gap: 10px; }
.rrow label { color: #222; }

/* ── Right panel ───────────────────────────────────────────── */
#right {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 6px;
  overflow-y: auto;
  min-width: 0;
}
.cvwrap {
  background: #fff;
  border: 1px solid #ccc;
  flex-shrink: 0;
  position: relative;
}
.cvwrap canvas { display: block; width: 100%; }
/* canvas heights set by JS */
</style>
</head>
<body>

<div id="hdr">SHAFT ANALYSIS &#9632; 3D Loading &#183; Goodman Fatigue &#183; Yield Check &nbsp;|&nbsp; Units: mm · N · N·mm · MPa</div>

<div id="body">

<!-- ══ LEFT PANEL ═══════════════════════════════════════════ -->
<div id="left">

  <div class="sec">SHAFT SEGMENTS &nbsp;<span style="font-weight:normal;font-size:10px">(Kt/Kts = shoulder at left end of segment)</span></div>
  <div class="tbl-wrap">
    <table class="seg-tbl">
      <thead>
        <tr>
          <th>#</th><th>d (mm)</th><th>L (mm)</th>
          <th>Kt</th><th>Kts</th><th></th>
        </tr>
      </thead>
      <tbody id="seg-body"></tbody>
    </table>
  </div>
  <button class="add-btn" onclick="addSeg()">+ Add Segment</button>

  <div class="sec">BEARINGS</div>
  <div class="irow"><label>Bearing A &nbsp; position x</label><input type="number" id="xA" value="0" step="any"><span class="unit">mm</span></div>
  <div class="irow"><label>Bearing B &nbsp; position x</label><input type="number" id="xB" value="600" step="any"><span class="unit">mm</span></div>
  <div class="rrow">
    <label>Thrust bearing:</label>
    <label><input type="radio" name="thrust" value="A" checked> A</label>
    <label><input type="radio" name="thrust" value="B"> B</label>
  </div>

  <div class="sec">APPLIED LOADS</div>
  <div id="load-cards"></div>
  <button class="add-btn" onclick="addLoad()">+ Add Load</button>

  <div class="sec">MATERIAL</div>
  <div class="irow"><label>Ultimate Strength  Sut</label><input type="number" id="Sut" value="620" step="any"><span class="unit">MPa</span></div>
  <div class="irow"><label>Yield Strength  Sy</label><input type="number" id="Sy" value="440" step="any"><span class="unit">MPa</span></div>

  <div class="sec">ENDURANCE LIMIT</div>
  <div class="se-toggle">
    <button id="btn-guided" class="active" onclick="setSeMode('guided')">Guided (Marin)</button>
    <button id="btn-override" onclick="setSeMode('override')">Override Se</button>
  </div>
  <div id="se-guided" class="show">
    <div class="srow">
      <label>Surface finish</label>
      <select id="surf-sel">
        <option value="ground">Ground</option>
        <option value="machined" selected>Machined / Cold-drawn</option>
        <option value="hotrolled">Hot-rolled</option>
        <option value="forged">As-forged</option>
      </select>
    </div>
    <div class="srow">
      <label>Reliability</label>
      <select id="rel-sel">
        <option value="1.000">50%</option>
        <option value="0.897">90%</option>
        <option value="0.868">95%</option>
        <option value="0.814" selected>99%</option>
        <option value="0.753">99.9%</option>
        <option value="0.702">99.99%</option>
      </select>
    </div>
  </div>
  <div id="se-override">
    <div class="irow"><label>Endurance limit  Se</label><input type="number" id="Se-val" value="200" step="any"><span class="unit">MPa</span></div>
  </div>

  <button id="calc-btn" onclick="calculate()">&#9658;&nbsp;&nbsp;CALCULATE</button>

  <div class="sec">SUMMARY RESULTS</div>
  <div class="orow"><label>Min Fatigue SF  n<sub>f</sub></label><span class="oval" id="r-nf">—</span></div>
  <div class="orow"><label>@ position x</label><span class="oval" id="r-crit-x">—</span><span class="unit">mm</span></div>
  <div class="orow"><label>Max Moment  M</label><span class="oval" id="r-Mmax">—</span><span class="unit">N·mm</span></div>
  <div class="orow"><label>Max Torque  T</label><span class="oval" id="r-Tmax">—</span><span class="unit">N·mm</span></div>
  <div class="orow"><label>Bearing A reaction</label><span class="oval" id="r-RA">—</span><span class="unit">N</span></div>
  <div class="orow"><label>Bearing B reaction</label><span class="oval" id="r-RB">—</span><span class="unit">N</span></div>

</div>

<!-- ══ RIGHT PANEL ══════════════════════════════════════════ -->
<div id="right">
  <div class="cvwrap"><canvas id="cv-shaft"></canvas></div>
  <div class="cvwrap"><canvas id="cv-M"></canvas></div>
  <div class="cvwrap"><canvas id="cv-T"></canvas></div>
  <div class="cvwrap"><canvas id="cv-nf"></canvas></div>
</div>

</div><!-- #body -->

<script>
// ══════════════════════════════════════════════════════════════
//  STATE
// ══════════════════════════════════════════════════════════════
let segCounter = 0, loadCounter = 0;
let segIds = [], loadIds = [];

// ══════════════════════════════════════════════════════════════
//  SEGMENT TABLE
// ══════════════════════════════════════════════════════════════
function addSeg(d=50, L=300, Kt=1.5, Kts=1.3) {
  segCounter++;
  const id = segCounter;
  const tbody = document.getElementById('seg-body');
  const isFirst = tbody.rows.length === 0;
  const tr = document.createElement('tr');
  tr.id = 'seg-' + id;
  const ktStyle = isFirst ? 'opacity:0.35;pointer-events:none' : '';
  tr.innerHTML =
    `<td class="seg-num">${tbody.rows.length + 1}</td>` +
    `<td><input class="tinp" type="number" id="sd-${id}" value="${d}" step="any" min="1"></td>` +
    `<td><input class="tinp" type="number" id="sL-${id}" value="${L}" step="any" min="0.1"></td>` +
    `<td><input class="tinp" type="number" id="sKt-${id}" value="${isFirst?'1.0':Kt}" step="any" min="1" style="${ktStyle}"></td>` +
    `<td><input class="tinp" type="number" id="sKs-${id}" value="${isFirst?'1.0':Kts}" step="any" min="1" style="${ktStyle}"></td>` +
    `<td><button class="rm-btn" onclick="removeSeg(${id})">×</button></td>`;
  tbody.appendChild(tr);
  segIds.push(id);
}

function removeSeg(id) {
  document.getElementById('seg-'+id)?.remove();
  segIds = segIds.filter(x => x !== id);
  renumberSegs();
}

function renumberSegs() {
  document.querySelectorAll('#seg-body tr').forEach((tr, i) => {
    tr.querySelector('.seg-num').textContent = i + 1;
    const kt  = tr.querySelector('[id^="sKt-"]');
    const kts = tr.querySelector('[id^="sKs-"]');
    const dis = i === 0 ? 'opacity:0.35;pointer-events:none' : '';
    kt.style.cssText  = dis;
    kts.style.cssText = dis;
  });
}

function getSegments() {
  return Array.from(document.querySelectorAll('#seg-body tr')).map((tr, i) => {
    const id = tr.id.replace('seg-','');
    return {
      d:   +document.getElementById('sd-'+id).value  || 50,
      L:   +document.getElementById('sL-'+id).value  || 100,
      Kt:  i===0 ? 1.0 : (+document.getElementById('sKt-'+id).value || 1.0),
      Kts: i===0 ? 1.0 : (+document.getElementById('sKs-'+id).value || 1.0),
    };
  });
}

// ══════════════════════════════════════════════════════════════
//  LOAD CARDS
// ══════════════════════════════════════════════════════════════
function addLoad(pos=250, src='', Fy=0, Fz=0, Fx=0, T=0, Kt=1.0, Kts=1.0) {
  loadCounter++;
  const id = loadCounter;
  const div = document.createElement('div');
  div.className = 'load-card';
  div.id = 'load-' + id;
  div.innerHTML =
    `<div class="lc-hdr">` +
      `<input class="lc-pos" type="number" id="lp-${id}" value="${pos}" step="any" title="Position (mm from left end)">` +
      `<span class="unit">mm</span>` +
      `<input class="lc-src" type="text" id="ls-${id}" value="${src}" placeholder="Source label">` +
      `<button class="rm-btn" onclick="removeLoad(${id})">×</button>` +
    `</div>` +
    `<div class="lc-grid">` +
      `<span class="lg-lab">Fy</span><input class="lg-inp" type="number" id="lFy-${id}" value="${Fy}" step="any"><span class="unit">N</span>` +
      `<span class="lg-lab">Fz</span><input class="lg-inp" type="number" id="lFz-${id}" value="${Fz}" step="any"><span class="unit">N</span>` +
      `<span class="lg-lab">Fx</span><input class="lg-inp" type="number" id="lFx-${id}" value="${Fx}" step="any"><span class="unit">N</span>` +
      `<span class="lg-lab">T</span> <input class="lg-inp" type="number" id="lT-${id}"  value="${T}"  step="any"><span class="unit">N·mm</span>` +
      `<span class="lg-lab">Kt</span><input class="lg-inp" type="number" id="lKt-${id}" value="${Kt}" step="any" min="1"><span class="unit" style="color:#aaa">—</span>` +
      `<span class="lg-lab">Kts</span><input class="lg-inp" type="number" id="lKs-${id}" value="${Kts}" step="any" min="1"><span class="unit" style="color:#aaa">—</span>` +
    `</div>`;
  document.getElementById('load-cards').appendChild(div);
  loadIds.push(id);
}

function removeLoad(id) {
  document.getElementById('load-'+id)?.remove();
  loadIds = loadIds.filter(x => x !== id);
}

function getLoads() {
  return loadIds.map(id => ({
    x:   +document.getElementById('lp-'+id).value  || 0,
    src:  document.getElementById('ls-'+id).value,
    Fy:  +document.getElementById('lFy-'+id).value || 0,
    Fz:  +document.getElementById('lFz-'+id).value || 0,
    Fx:  +document.getElementById('lFx-'+id).value || 0,
    T:   +document.getElementById('lT-'+id).value  || 0,
    Kt:  +document.getElementById('lKt-'+id).value || 1.0,
    Kts: +document.getElementById('lKs-'+id).value || 1.0,
  }));
}

// ══════════════════════════════════════════════════════════════
//  ENDURANCE TOGGLE
// ══════════════════════════════════════════════════════════════
function setSeMode(mode) {
  document.getElementById('se-guided').className   = mode==='guided'   ? 'show' : '';
  document.getElementById('se-override').className = mode==='override' ? 'show' : '';
  document.getElementById('btn-guided').className   = mode==='guided'   ? 'active' : '';
  document.getElementById('btn-override').className = mode==='override' ? 'active' : '';
}

// ══════════════════════════════════════════════════════════════
//  MARIN FACTORS
// ══════════════════════════════════════════════════════════════
const SURF = {
  ground:    {a:1.58,  b:-0.085},
  machined:  {a:4.51,  b:-0.265},
  hotrolled: {a:57.7,  b:-0.718},
  forged:    {a:272.0, b:-0.995},
};

function ka(Sut) {
  const s = SURF[document.getElementById('surf-sel').value] || SURF.machined;
  return Math.min(1.0, s.a * Math.pow(Sut, s.b));
}

function kb(d) {  // d in mm
  if (d <= 2.79)  return 1.0;
  if (d <= 51)    return Math.min(1.0, 1.24 * Math.pow(d, -0.107));
  if (d <= 254)   return Math.min(1.0, 1.51 * Math.pow(d, -0.157));
  return 0.6;
}

function ke() {
  return parseFloat(document.getElementById('rel-sel').value) || 0.814;
}

function getSe(Sut, d) {
  const guided = document.getElementById('btn-guided').classList.contains('active');
  if (!guided) return parseFloat(document.getElementById('Se-val').value) || 200;
  const Seprime = Math.min(0.5 * Sut, 700);
  return ka(Sut) * kb(d) * ke() * Seprime;
}

// ══════════════════════════════════════════════════════════════
//  GEOMETRY HELPERS
// ══════════════════════════════════════════════════════════════
function buildCumX(segs) {
  const cx = [0];
  for (const s of segs) cx.push(cx[cx.length-1] + s.L);
  return cx;
}

function diamAt(x, segs, cumX) {
  for (let i = 0; i < segs.length; i++) {
    if (x <= cumX[i+1] + 1e-9) return segs[i].d;
  }
  return segs[segs.length-1].d;
}

// At boundary cumX[i] (right side of step): use segs[i].Kt, segs[i].Kts
// At load point: use load.Kt, load.Kts
// The function returns the MAXIMUM Kt/Kts applicable at position x
function ktAt(x, segs, cumX, loads) {
  let Kt = 1.0, Kts = 1.0;
  // Shoulder at left end of each segment (i>=1)
  for (let i = 1; i < segs.length; i++) {
    if (Math.abs(x - cumX[i]) < 0.5) {
      Kt  = Math.max(Kt,  segs[i].Kt);
      Kts = Math.max(Kts, segs[i].Kts);
    }
  }
  // Load point keyways
  for (const ld of loads) {
    if (Math.abs(x - ld.x) < 0.5) {
      Kt  = Math.max(Kt,  ld.Kt);
      Kts = Math.max(Kts, ld.Kts);
    }
  }
  return {Kt, Kts};
}

// ══════════════════════════════════════════════════════════════
//  MAIN CALCULATION
// ══════════════════════════════════════════════════════════════
function calculate() {
  const segs  = getSegments();
  const loads = getLoads();
  if (segs.length === 0) { alert('Add at least one shaft segment.'); return; }

  const cumX  = buildCumX(segs);
  const Ltot  = cumX[cumX.length - 1];

  const xA     = parseFloat(document.getElementById('xA').value) || 0;
  const xB     = parseFloat(document.getElementById('xB').value) || Ltot;
  const thrustA = document.querySelector('input[name="thrust"]:checked').value === 'A';
  const Sut    = parseFloat(document.getElementById('Sut').value) || 620;
  const Sy     = parseFloat(document.getElementById('Sy').value)  || 440;

  if (Math.abs(xB - xA) < 1e-6) { alert('Bearing A and B must be at different positions.'); return; }

  // ── Bearing reactions ──────────────────────────────────────
  // Y-plane: moments about A → RBy; then RAy from force sum
  let sumFy = 0, momFy = 0;
  let sumFz = 0, momFz = 0;
  let sumFx = 0;
  for (const ld of loads) {
    sumFy += ld.Fy; momFy += ld.Fy * (ld.x - xA);
    sumFz += ld.Fz; momFz += ld.Fz * (ld.x - xA);
    sumFx += ld.Fx;
  }
  const RBy = -momFy / (xB - xA);
  const RAy = -sumFy - RBy;
  const RBz = -momFz / (xB - xA);
  const RAz = -sumFz - RBz;
  const RAx = thrustA ? -sumFx : 0;
  const RBx = thrustA ? 0 : -sumFx;

  // Resultant radial reactions (for display)
  const RA_rad = Math.sqrt(RAy*RAy + RAz*RAz);
  const RB_rad = Math.sqrt(RBy*RBy + RBz*RBz);

  // ── Build evaluation x-array ──────────────────────────────
  const critX = new Set();
  critX.add(0); critX.add(Ltot);
  critX.add(xA); critX.add(xB);
  cumX.forEach(v => critX.add(v));
  loads.forEach(ld => { critX.add(ld.x); critX.add(ld.x - 0.01); critX.add(ld.x + 0.01); });

  const N = 400;
  const xArr = [];
  for (let i = 0; i <= N; i++) xArr.push((i / N) * Ltot);
  critX.forEach(v => { if (v >= 0 && v <= Ltot) xArr.push(v); });
  xArr.sort((a,b) => a - b);

  // Remove near-duplicates
  const xClean = [xArr[0]];
  for (let i = 1; i < xArr.length; i++) {
    if (xArr[i] - xClean[xClean.length-1] > 1e-4) xClean.push(xArr[i]);
  }

  // ── Evaluate at each x ────────────────────────────────────
  // Forces active to the LEFT of x (using Heaviside H(x > xi)):
  // N(x) from forces to the left
  function evalAt(x) {
    // Y-plane bending moment (Mz) and shear (Vy)
    let Mz = 0, Vy = 0;
    if (x > xA) { Mz += RAy * (x - xA); Vy += RAy; }
    if (x > xB) { Mz += RBy * (x - xB); Vy += RBy; }
    for (const ld of loads) {
      if (x > ld.x) { Mz += ld.Fy * (x - ld.x); Vy += ld.Fy; }
    }

    // Z-plane bending moment (My) and shear (Vz)
    let My = 0, Vz = 0;
    if (x > xA) { My += RAz * (x - xA); Vz += RAz; }
    if (x > xB) { My += RBz * (x - xB); Vz += RBz; }
    for (const ld of loads) {
      if (x > ld.x) { My += ld.Fz * (x - ld.x); Vz += ld.Fz; }
    }

    // Resultant bending moment
    const M = Math.sqrt(My*My + Mz*Mz);

    // Torque (running sum from left)
    let T = 0;
    for (const ld of loads) {
      if (x > ld.x) T += ld.T;
    }

    // Axial force
    let Nx = 0;
    if (x > xA) Nx += RAx;
    if (x > xB) Nx += RBx;
    for (const ld of loads) {
      if (x > ld.x) Nx += ld.Fx;
    }

    return { M, T, Nx, Vy, Vz, My, Mz };
  }

  const Marr = [], Tarr = [], nfArr = [];

  for (const x of xClean) {
    const { M, T, Nx } = evalAt(x);
    const d   = diamAt(x, segs, cumX);
    const {Kt, Kts} = ktAt(x, segs, cumX, loads);
    const Se  = getSe(Sut, d);

    const d3  = Math.PI * d * d * d;
    const d2  = Math.PI * d * d / 4;

    // Alternating bending stress (fully reversed, rotating shaft)
    const sigma_a = Kt * 32 * M / d3;

    // Mean torsional shear stress
    const tau_m   = Kts * 16 * Math.abs(T) / d3;

    // Mean axial stress
    const sigma_m_ax = Nx / d2;  // can be +/-

    // Von Mises
    const sa_vm = sigma_a;                               // no alternating torsion
    const sm_vm = Math.sqrt(sigma_m_ax*sigma_m_ax + 3*tau_m*tau_m);

    // Goodman fatigue SF
    let nf = Infinity;
    if (sa_vm > 1e-9 || sm_vm > 1e-9) {
      const denom = sa_vm / Se + sm_vm / Sut;
      nf = denom > 1e-12 ? 1 / denom : Infinity;
    }

    Marr.push(M);
    Tarr.push(T);
    nfArr.push(Math.min(nf, 20));
  }

  // ── Critical point summary (only at critical x positions) ──
  const critList = [];
  const critXSorted = [...critX].filter(v => v >= 0 && v <= Ltot).sort((a,b) => a-b);
  for (const x of critXSorted) {
    const { M, T, Nx } = evalAt(x);
    const d   = diamAt(x, segs, cumX);
    const {Kt, Kts} = ktAt(x, segs, cumX, loads);
    const Se  = getSe(Sut, d);
    const d3  = Math.PI * d * d * d;
    const d2  = Math.PI * d * d / 4;
    const sigma_a    = Kt * 32 * M / d3;
    const tau_m      = Kts * 16 * Math.abs(T) / d3;
    const sigma_m_ax = Nx / d2;
    const sa_vm = sigma_a;
    const sm_vm = Math.sqrt(sigma_m_ax*sigma_m_ax + 3*tau_m*tau_m);
    let nf = Infinity;
    if (sa_vm > 1e-9 || sm_vm > 1e-9) {
      const denom = sa_vm / Se + sm_vm / Sut;
      nf = denom > 1e-12 ? 1 / denom : Infinity;
    }
    critList.push({ x, nf, M, T, d, Se, sigma_a, tau_m, sigma_m_ax });
  }

  // Find governing (minimum finite SF)
  let minNf = Infinity, critXnf = 0;
  for (const c of critList) {
    if (isFinite(c.nf) && c.nf < minNf) { minNf = c.nf; critXnf = c.x; }
  }
  const critXgov = critXnf;

  const maxM = Math.max(...Marr);
  const maxT = Math.max(...Tarr.map(Math.abs));

  // ── Update summary display ─────────────────────────────────
  function setOval(id, val, decimals=2) {
    const el = document.getElementById(id);
    const v  = isFinite(val) ? val.toFixed(decimals) : '∞';
    el.textContent = v;
    el.className = 'oval';
    if (isFinite(val)) {
      if (val < 1.0) el.className = 'oval fail';
      else if (val < 1.5) el.className = 'oval warn';
    }
  }

  setOval('r-nf', minNf);
  document.getElementById('r-crit-x').textContent  = critXgov.toFixed(1);
  document.getElementById('r-Mmax').textContent     = maxM.toFixed(0);
  document.getElementById('r-Tmax').textContent     = maxT.toFixed(0);
  document.getElementById('r-RA').textContent       = RA_rad.toFixed(1);
  document.getElementById('r-RB').textContent       = RB_rad.toFixed(1);

  // ── Draw plots ─────────────────────────────────────────────
  resizeCanvases();
  drawSchematic(segs, cumX, xA, xB, thrustA, loads, RAy, RAz, RBy, RBz);
  drawPlot('cv-M',  xClean, Marr, '#c0392b', 'RESULTANT BENDING MOMENT  M', 'N·mm', false);
  drawPlot('cv-T',  xClean, Tarr, '#7b1fa2', 'TORQUE  T', 'N·mm', true);
  drawSFPlot('cv-nf', xClean, nfArr, 'FATIGUE SAFETY FACTOR  n\u2099 (Goodman)');
}

// ══════════════════════════════════════════════════════════════
//  CANVAS RESIZE
// ══════════════════════════════════════════════════════════════
const CV_HEIGHTS = { 'cv-shaft': 260, 'cv-M': 145, 'cv-T': 130, 'cv-nf': 155 };
function resizeCanvases() {
  for (const [id, h] of Object.entries(CV_HEIGHTS)) {
    const cv = document.getElementById(id);
    if (!cv) continue;
    cv.style.height = h + 'px';
    cv.width  = cv.parentElement.clientWidth;
    cv.height = h;
  }
}
window.addEventListener('resize', () => { /* redraw if cache available */ });

// ══════════════════════════════════════════════════════════════
//  SHAFT SCHEMATIC
// ══════════════════════════════════════════════════════════════
function drawSchematic(segs, cumX, xA, xB, thrustA, loads, RAy, RAz, RBy, RBz) {
  const cv  = document.getElementById('cv-shaft');
  const ctx = cv.getContext('2d');
  const W = cv.width, H = cv.height;
  ctx.clearRect(0, 0, W, H);

  const Ltot = cumX[cumX.length - 1];

  // ── Fixed layout zones (px from top) ──────────────────────
  const TITLE_BOT = 16;   // title text baseline
  const ANNOT_TOP = 18;   // force annotation zone starts
  const ANNOT_BOT = 120;  // force annotation zone ends (80px tall zone)
  const SHAFT_TOP = ANNOT_BOT + 2;
  const SHAFT_BOT = H - 50;  // bearing symbols + axis below here
  const AXIS_Y    = H - 26;  // dimension tick line
  const ML = 56, MR = 16;
  const plotW = W - ML - MR;

  const shaftZoneH = SHAFT_BOT - SHAFT_TOP;
  const maxDiam = Math.max(...segs.map(s => s.d));
  const maxHalf = Math.min(shaftZoneH * 0.48, 36);
  const dScale  = maxHalf / (maxDiam / 2);
  const axisY   = SHAFT_TOP + shaftZoneH / 2;
  const xScale  = plotW / Ltot;

  function sx(xmm) { return ML + xmm * xScale; }
  function dAt(xmm) {
    for (let i = 0; i < segs.length; i++) {
      if (xmm <= cumX[i+1] + 1e-9) return segs[i].d;
    }
    return segs[segs.length-1].d;
  }
  function fN(v) {
    const a = Math.abs(v);
    if (a === 0) return '0';
    if (a >= 1e6) return (v/1e6).toFixed(2)+'M';
    if (a >= 1e3) return (v/1e3).toFixed(1)+'k';
    return v.toFixed(0);
  }

  // ── 1. Title ───────────────────────────────────────────────
  ctx.fillStyle = '#333'; ctx.font = 'bold 11px Courier New'; ctx.textAlign = 'left';
  ctx.fillText('SHAFT SCHEMATIC', ML, TITLE_BOT);

  // ── 2. Shaft outline ───────────────────────────────────────
  ctx.fillStyle = '#90a4ae'; ctx.strokeStyle = '#37474f'; ctx.lineWidth = 1;
  for (let i = 0; i < segs.length; i++) {
    const x0 = sx(cumX[i]), x1 = sx(cumX[i+1]);
    const ht  = segs[i].d * dScale;
    const yt  = axisY - ht/2;
    ctx.fillRect(x0, yt, x1-x0, ht);
    ctx.strokeRect(x0, yt, x1-x0, ht);
  }
  // Centre-line
  ctx.save(); ctx.setLineDash([6,4]);
  ctx.strokeStyle = '#bbb'; ctx.lineWidth = 0.8;
  ctx.beginPath(); ctx.moveTo(ML, axisY); ctx.lineTo(ML+plotW, axisY); ctx.stroke();
  ctx.restore();

  // ── 3. Bearing symbols ─────────────────────────────────────
  function drawBrg(xmm, isThrust, label) {
    if (xmm < 0 || xmm > Ltot) return;
    const bx  = sx(xmm);
    const bot = axisY + dAt(xmm)/2 * dScale;
    const sz  = 8;
    ctx.fillStyle = '#1565c0';
    ctx.beginPath(); ctx.moveTo(bx, bot); ctx.lineTo(bx-sz, bot+sz*1.6); ctx.lineTo(bx+sz, bot+sz*1.6); ctx.closePath(); ctx.fill();
    ctx.strokeStyle = '#1565c0'; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(bx-sz*1.5, bot+sz*1.6); ctx.lineTo(bx+sz*1.5, bot+sz*1.6); ctx.stroke();
    if (isThrust) {
      ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.moveTo(bx-sz*1.5, bot+sz*1.6+4); ctx.lineTo(bx+sz*1.5, bot+sz*1.6+4); ctx.stroke();
    }
    ctx.fillStyle = '#1565c0'; ctx.font = 'bold 10px Courier New'; ctx.textAlign = 'center';
    ctx.fillText(label, bx, bot+sz*1.6+(isThrust?15:12));
  }
  drawBrg(xA, thrustA,  'A');
  drawBrg(xB, !thrustA, 'B');

  // ── 4. X-axis ──────────────────────────────────────────────
  ctx.strokeStyle = '#888'; ctx.lineWidth = 0.8;
  ctx.beginPath(); ctx.moveTo(ML, AXIS_Y); ctx.lineTo(ML+plotW, AXIS_Y); ctx.stroke();
  ctx.fillStyle = '#555'; ctx.font = '10px Courier New'; ctx.textAlign = 'center';
  const nT = Math.min(8, Math.floor(plotW/60));
  for (let i = 0; i <= nT; i++) {
    const xv = (i/nT)*Ltot, xp = sx(xv);
    ctx.strokeStyle = '#888'; ctx.lineWidth = 0.8;
    ctx.beginPath(); ctx.moveTo(xp, AXIS_Y); ctx.lineTo(xp, AXIS_Y+4); ctx.stroke();
    ctx.fillStyle = '#555'; ctx.fillText(xv.toFixed(0), xp, AXIS_Y+13);
  }
  ctx.fillStyle = '#888'; ctx.font = '10px Courier New'; ctx.textAlign = 'center';
  ctx.fillText('x (mm)', ML+plotW/2, H-2);

  // ── 5. Force annotation cards — drawn LAST so always on top ─
  loads.forEach((ld, idx) => {
    if (ld.x < 0 || ld.x > Ltot) return;
    const lx = sx(ld.x);
    const shaftTopPx = axisY - dAt(ld.x)/2 * dScale;

    // Vertical dashed leader from annotation zone down to shaft top
    ctx.save(); ctx.setLineDash([3,3]);
    ctx.strokeStyle = '#e65100'; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(lx, ANNOT_BOT); ctx.lineTo(lx, shaftTopPx); ctx.stroke();
    ctx.restore();

    // Fy arrow on shaft surface
    const up = ld.Fy >= 0;
    ctx.strokeStyle = '#e65100'; ctx.fillStyle = '#e65100'; ctx.lineWidth = 1.8;
    ctx.beginPath(); ctx.moveTo(lx, shaftTopPx); ctx.lineTo(lx, shaftTopPx-16); ctx.stroke();
    const tipY = up ? shaftTopPx-16 : shaftTopPx;
    const d8   = up ? -1 : 1;
    ctx.beginPath(); ctx.moveTo(lx,tipY); ctx.lineTo(lx-4,tipY+d8*8); ctx.lineTo(lx+4,tipY+d8*8); ctx.closePath(); ctx.fill();

    // White pill background for annotation block
    const rows = [
      { g: ld.Fy>=0?'↑':'↓', c:'#c62828', lbl:'Fy', v: fN(ld.Fy)+' N'   },
      { g: ld.Fz>=0?'⊙':'⊗', c:'#1565c0', lbl:'Fz', v: fN(ld.Fz)+' N'   },
      { g: ld.Fx>=0?'→':'←', c:'#2e7d32', lbl:'Fx', v: fN(ld.Fx)+' N'   },
      { g: '↻',              c:'#6a1b9a', lbl:'T',  v: fN(ld.T)+' N·mm' },
    ];
    const src = (ld.src || ('L'+(idx+1))).slice(0, 14);
    const cardW = 90, lineH = 11;
    const cardH = 8 + lineH + rows.length * lineH;
    const cardX = Math.max(ML, Math.min(ML+plotW-cardW, lx - cardW/2));
    const cardY = ANNOT_TOP;

    // white card
    ctx.fillStyle = 'rgba(255,255,255,0.95)';
    ctx.strokeStyle = '#e65100';
    ctx.lineWidth = 1;
    ctx.beginPath(); ctx.roundRect(cardX, cardY, cardW, cardH, 3); ctx.fill(); ctx.stroke();

    // source name header
    ctx.fillStyle = '#bf360c'; ctx.font = 'bold 10px Courier New'; ctx.textAlign = 'center';
    ctx.fillText(src, cardX + cardW/2, cardY + 10);

    // force rows
    rows.forEach((r, i) => {
      const ry = cardY + 10 + lineH + i * lineH;
      ctx.font = '9px Courier New'; ctx.textAlign = 'left';
      ctx.fillStyle = r.c; ctx.fillText(r.g, cardX+5, ry);
      ctx.fillStyle = '#555'; ctx.fillText(r.lbl+':', cardX+16, ry);
      ctx.fillStyle = '#111'; ctx.fillText(r.v, cardX+34, ry);
    });
  });

  // ── 6. Coordinate indicator (left margin, at shaft centre) ─
  const ox = 28, oy = axisY, aL = 18;
  ctx.lineWidth = 1.8; ctx.font = 'bold 10px Courier New';
  // x →
  ctx.strokeStyle='#2e7d32'; ctx.fillStyle='#2e7d32';
  ctx.beginPath(); ctx.moveTo(ox,oy); ctx.lineTo(ox+aL,oy); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(ox+aL,oy); ctx.lineTo(ox+aL-5,oy-3); ctx.lineTo(ox+aL-5,oy+3); ctx.closePath(); ctx.fill();
  ctx.textAlign='left'; ctx.fillText('x', ox+aL+2, oy+4);
  // y ↑
  ctx.strokeStyle='#b71c1c'; ctx.fillStyle='#b71c1c';
  ctx.beginPath(); ctx.moveTo(ox,oy); ctx.lineTo(ox,oy-aL); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(ox,oy-aL); ctx.lineTo(ox-3,oy-aL+5); ctx.lineTo(ox+3,oy-aL+5); ctx.closePath(); ctx.fill();
  ctx.textAlign='center'; ctx.fillText('y', ox, oy-aL-3);
  // z ⊙
  ctx.strokeStyle='#0d47a1'; ctx.fillStyle='#0d47a1';
  ctx.beginPath(); ctx.arc(ox,oy,6,0,Math.PI*2); ctx.stroke();
  ctx.beginPath(); ctx.arc(ox,oy,2,0,Math.PI*2); ctx.fill();
  ctx.textAlign='center'; ctx.fillText('z', ox, oy+18);
}

// ══════════════════════════════════════════════════════════════
//  STANDARD LINE PLOT
// ══════════════════════════════════════════════════════════════
function drawPlot(id, xArr, yArr, color, title, yLabel, showZero) {
  const cv = document.getElementById(id);
  const ctx = cv.getContext('2d');
  const W = cv.width, H = cv.height;
  ctx.clearRect(0, 0, W, H);

  const ML=58, MR=14, MT=22, MB=30;
  const pW = W-ML-MR, pH = H-MT-MB;
  if (pW < 10 || pH < 10) return;

  const xMin = xArr[0], xMax = xArr[xArr.length-1];
  let yMin = Math.min(...yArr), yMax = Math.max(...yArr);
  if (showZero) { yMin = Math.min(yMin, 0); yMax = Math.max(yMax, 0); }
  if (Math.abs(yMax - yMin) < 1e-9) { yMin -= 1; yMax += 1; }
  const yPad = (yMax - yMin) * 0.1;
  yMin -= yPad; yMax += yPad;

  function px(x) { return ML + (x - xMin) / (xMax - xMin) * pW; }
  function py(y) { return MT + (1 - (y - yMin) / (yMax - yMin)) * pH; }

  // Background
  ctx.fillStyle = '#fafafa';
  ctx.fillRect(ML, MT, pW, pH);

  // Zero line
  if (showZero && yMin < 0 && yMax > 0) {
    ctx.strokeStyle = '#bbb'; ctx.lineWidth = 0.8;
    ctx.setLineDash([4,3]);
    ctx.beginPath(); ctx.moveTo(ML, py(0)); ctx.lineTo(ML+pW, py(0)); ctx.stroke();
    ctx.setLineDash([]);
  }

  // Grid lines (horizontal)
  const nTicks = 4;
  ctx.strokeStyle = '#e0e0e0'; ctx.lineWidth = 0.6;
  ctx.fillStyle = '#666'; ctx.font = '10px Courier New'; ctx.textAlign = 'right';
  for (let i = 0; i <= nTicks; i++) {
    const yv = yMin + (yMax - yMin) * i / nTicks;
    const yp = py(yv);
    ctx.beginPath(); ctx.moveTo(ML, yp); ctx.lineTo(ML+pW, yp); ctx.stroke();
    ctx.fillText(fmtVal(yv), ML - 4, yp + 3);
  }

  // X axis ticks
  ctx.fillStyle = '#666'; ctx.font = '10px Courier New'; ctx.textAlign = 'center';
  for (let i = 0; i <= 5; i++) {
    const xv = xMin + (xMax - xMin) * i / 5;
    const xp = px(xv);
    ctx.fillText(xv.toFixed(0), xp, MT + pH + 14);
  }

  // Axes
  ctx.strokeStyle = '#888'; ctx.lineWidth = 1;
  ctx.strokeRect(ML, MT, pW, pH);

  // Data line + fill
  ctx.save();
  ctx.beginPath(); ctx.rect(ML, MT, pW, pH); ctx.clip();

  const y0 = py(Math.max(yMin, Math.min(yMax, 0)));
  ctx.beginPath();
  ctx.moveTo(px(xArr[0]), py(yArr[0]));
  for (let i = 1; i < xArr.length; i++) ctx.lineTo(px(xArr[i]), py(yArr[i]));
  ctx.lineTo(px(xArr[xArr.length-1]), y0);
  ctx.lineTo(px(xArr[0]), y0);
  ctx.closePath();
  ctx.fillStyle = color + '22';
  ctx.fill();

  ctx.beginPath();
  ctx.moveTo(px(xArr[0]), py(yArr[0]));
  for (let i = 1; i < xArr.length; i++) ctx.lineTo(px(xArr[i]), py(yArr[i]));
  ctx.strokeStyle = color; ctx.lineWidth = 1.8; ctx.stroke();
  ctx.restore();

  // Title and axis labels
  ctx.fillStyle = '#333'; ctx.font = 'bold 11px Courier New'; ctx.textAlign = 'left';
  ctx.fillText(title, ML, MT - 7);
  ctx.fillStyle = '#777'; ctx.font = '10px Courier New'; ctx.textAlign = 'center';
  ctx.fillText('x (mm)', ML + pW/2, H - 2);
  ctx.save(); ctx.translate(12, MT + pH/2); ctx.rotate(-Math.PI/2);
  ctx.fillText(yLabel, 0, 0); ctx.restore();
}

// ══════════════════════════════════════════════════════════════
//  SAFETY FACTOR PLOT (with danger zones)
// ══════════════════════════════════════════════════════════════
function drawSFPlot(id, xArr, sfArr, title) {
  const cv = document.getElementById(id);
  const ctx = cv.getContext('2d');
  const W = cv.width, H = cv.height;
  ctx.clearRect(0, 0, W, H);

  const ML=44, MR=14, MT=22, MB=30;
  const pW = W-ML-MR, pH = H-MT-MB;
  if (pW < 10 || pH < 10) return;

  const xMin = xArr[0], xMax = xArr[xArr.length-1];
  const yMin = 0, yMax = Math.min(Math.max(...sfArr) * 1.15, 10);

  function px(x) { return ML + (x - xMin) / (xMax - xMin) * pW; }
  function py(y) { return MT + (1 - (y - yMin) / (yMax - yMin)) * pH; }
  function pyc(y) { return Math.max(MT, Math.min(MT+pH, py(y))); }

  // Background zones
  const y1  = pyc(1.0), y15 = pyc(1.5);
  ctx.fillStyle = '#ffebee'; ctx.fillRect(ML, y1, pW, MT+pH - y1);   // < 1
  ctx.fillStyle = '#fff8e1'; ctx.fillRect(ML, y15, pW, y1 - y15);    // 1–1.5
  ctx.fillStyle = '#f1f8e9'; ctx.fillRect(ML, MT, pW, y15 - MT);     // > 1.5

  // Reference lines
  ctx.setLineDash([5,3]);
  ctx.lineWidth = 1;
  ctx.strokeStyle = '#ef5350';
  ctx.beginPath(); ctx.moveTo(ML, py(1.0)); ctx.lineTo(ML+pW, py(1.0)); ctx.stroke();
  ctx.strokeStyle = '#fb8c00';
  ctx.beginPath(); ctx.moveTo(ML, py(1.5)); ctx.lineTo(ML+pW, py(1.5)); ctx.stroke();
  ctx.setLineDash([]);

  // Grid
  ctx.fillStyle = '#777'; ctx.font = '10px Courier New'; ctx.textAlign = 'right';
  const ticks = [0,1,1.5,2,3,4,5];
  ticks.forEach(tv => {
    if (tv <= yMax) {
      ctx.strokeStyle = '#ddd'; ctx.lineWidth = 0.5;
      ctx.beginPath(); ctx.moveTo(ML, py(tv)); ctx.lineTo(ML+pW, py(tv)); ctx.stroke();
      ctx.fillStyle = '#555';
      ctx.fillText(tv.toFixed(tv%1===0?0:1), ML-3, py(tv)+3);
    }
  });

  // X ticks
  ctx.fillStyle = '#666'; ctx.font = '10px Courier New'; ctx.textAlign = 'center';
  for (let i = 0; i <= 5; i++) {
    const xv = xMin + (xMax - xMin) * i / 5;
    ctx.fillText(xv.toFixed(0), px(xv), MT+pH+14);
  }

  // Border
  ctx.strokeStyle = '#888'; ctx.lineWidth = 1;
  ctx.strokeRect(ML, MT, pW, pH);

  // SF line (colored by zone)
  ctx.save(); ctx.beginPath(); ctx.rect(ML, MT, pW, pH); ctx.clip();
  for (let i = 1; i < xArr.length; i++) {
    const v = sfArr[i];
    const col = v < 1.0 ? '#ef5350' : v < 1.5 ? '#fb8c00' : '#43a047';
    ctx.strokeStyle = col; ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(px(xArr[i-1]), pyc(sfArr[i-1]));
    ctx.lineTo(px(xArr[i]),   pyc(v));
    ctx.stroke();
  }
  ctx.restore();

  // Title
  ctx.fillStyle = '#333'; ctx.font = 'bold 11px Courier New'; ctx.textAlign = 'left';
  ctx.fillText(title, ML, MT-7);
  ctx.fillStyle = '#777'; ctx.font = '10px Courier New'; ctx.textAlign = 'center';
  ctx.fillText('x (mm)', ML+pW/2, H-2);
  // Zone labels
  ctx.font = '9px Courier New'; ctx.textAlign = 'right';
  if (py(1.0) > MT+8) { ctx.fillStyle = '#ef5350'; ctx.fillText('n=1', ML+pW-2, py(1.0)-3); }
  if (py(1.5) > MT+8) { ctx.fillStyle = '#fb8c00'; ctx.fillText('n=1.5', ML+pW-2, py(1.5)-3); }
}

// ══════════════════════════════════════════════════════════════
//  HELPERS
// ══════════════════════════════════════════════════════════════
function fmtVal(v) {
  const a = Math.abs(v);
  if (a === 0)      return '0';
  if (a >= 1e6)     return (v/1e6).toFixed(1)+'M';
  if (a >= 1e3)     return (v/1e3).toFixed(1)+'k';
  if (a >= 100)     return v.toFixed(0);
  if (a >= 10)      return v.toFixed(1);
  return v.toFixed(2);
}

// ══════════════════════════════════════════════════════════════
//  INIT — default example
// ══════════════════════════════════════════════════════════════
window.addEventListener('load', () => {
  resizeCanvases();
  // Default: uniform 50mm shaft, 600mm long
  addSeg(50, 600, 1.0, 1.0);
  // Gear at 200mm
  addLoad(200, 'Gear 1', 8000, 2912, 500, 200000, 1.6, 1.3);
  // Pulley at 400mm
  addLoad(400, 'Pulley 1', -6000, 0, 0, -200000, 1.6, 1.3);
});
</script>
</body>
</html>
"""

# ── HTTP server ────────────────────────────────────────────────────────────────
class _Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = HTML.encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('', 0))
        return s.getsockname()[1]


def main() -> None:
    port   = _free_port()
    url    = f'http://127.0.0.1:{port}'
    server = http.server.HTTPServer(('127.0.0.1', port), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    print(f'  Shaft Analysis')
    print(f'  Running at  {url}')
    print(f'  Press Ctrl-C to stop.\n')
    webbrowser.open(url)

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print('\n  Stopping server.')
        server.shutdown()
        sys.exit(0)


if __name__ == '__main__':
    main()
