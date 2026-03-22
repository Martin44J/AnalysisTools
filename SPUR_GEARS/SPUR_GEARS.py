#!/usr/bin/env python3
"""
SPUR_GEARS.py
────────────────────────────────────────────────────────────────────────────────
Spur Gear Design Synthesis & Optimization Tool — browser-based GUI
  Sweeps standard diametral pitch series and tooth counts to find all
  feasible gear sets meeting ratio, center-distance, and AGMA safety-factor
  requirements.  Imperial units throughout.

Launch:  python3 SPUR_GEARS.py
Stops:   Ctrl-C in the terminal

Dependencies: Python stdlib only (http.server, webbrowser, threading, socket,
              json, os, math, subprocess, tempfile, shutil, sys, time)
All calculation and rendering logic lives in the embedded HTML/JS page.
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
import subprocess
import tempfile
import shutil
import math

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# ── Embedded single-page application ─────────────────────────────────────────
HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Spur Gear Design Tool</title>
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

/* ── Header ─────────────────────────────────────────────────────── */
#hdr {
  background: #1565c0;
  color: #fff;
  padding: 10px 16px;
  font-size: 13px;
  font-weight: bold;
  flex-shrink: 0;
  letter-spacing: 0.03em;
}

/* ── Body ───────────────────────────────────────────────────────── */
#body {
  display: flex;
  flex: 1;
  overflow: hidden;
  padding: 8px;
  gap: 8px;
  min-height: 0;
}

/* ── Left panel ─────────────────────────────────────────────────── */
#left {
  width: 340px;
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
  width: 168px;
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
.unit { font-size: 12px; color: #777; }

.srow {
  padding: 5px 10px 2px;
}
.srow label { font-size: 12px; color: #666; display: block; margin-bottom: 2px; }
.srow select {
  font-family: inherit;
  font-size: 12px;
  padding: 3px 5px;
  border: 1px solid #bbb;
  background: #f9f9f9;
  color: #111;
  width: 100%;
}

#opt-btn {
  display: block;
  margin: 12px 10px 2px;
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
#opt-btn:hover  { background: #0d47a1; }
#opt-btn:active { background: #08306e; }

#report-btn {
  display: block;
  margin: 5px 10px 2px;
  width: calc(100% - 20px);
  padding: 8px;
  background: #fff;
  color: #1565c0;
  border: 2px solid #1565c0;
  font-family: inherit;
  font-size: 13px;
  font-weight: bold;
  cursor: pointer;
  letter-spacing: 0.04em;
}
#report-btn:hover { background: #e8f0fe; }

#status-bar {
  margin: 6px 10px 0;
  font-size: 12px;
  color: #555;
  min-height: 16px;
}

/* ── Right panel ────────────────────────────────────────────────── */
#right {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
  min-height: 0;
}

/* ── Map canvas area ────────────────────────────────────────────── */
#map-wrap {
  flex: 0 0 55%;
  background: #fff;
  border: 1px solid #ccc;
  position: relative;
  min-height: 0;
}
#map-canvas {
  display: block;
  width: 100%;
  height: 100%;
}

/* ── Tooltip ────────────────────────────────────────────────────── */
#tooltip {
  position: absolute;
  display: none;
  background: rgba(255,255,255,0.97);
  border: 1px solid #aaa;
  padding: 6px 9px;
  font-size: 11px;
  font-family: 'Courier New', Courier, monospace;
  color: #222;
  pointer-events: none;
  white-space: pre;
  z-index: 10;
  box-shadow: 1px 1px 4px rgba(0,0,0,0.18);
}

/* ── Bottom results ─────────────────────────────────────────────── */
#results-wrap {
  flex: 1;
  display: flex;
  gap: 8px;
  min-height: 0;
  overflow: hidden;
}

/* ── Candidate table ────────────────────────────────────────────── */
#tbl-wrap {
  flex: 0 0 58%;
  background: #fff;
  border: 1px solid #ccc;
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
}
#tbl-header {
  display: grid;
  grid-template-columns: 36px 36px 44px 68px 58px 72px 52px 64px;
  background: #1565c0;
  color: #fff;
  font-size: 11px;
  font-weight: bold;
  padding: 4px 0;
  flex-shrink: 0;
}
#tbl-header span { padding: 0 4px; }
#tbl-body {
  overflow-y: auto;
  flex: 1;
  min-height: 0;
}
.trow {
  display: grid;
  grid-template-columns: 36px 36px 44px 68px 58px 72px 52px 64px;
  font-size: 11px;
  border-bottom: 1px solid #eee;
  cursor: pointer;
  padding: 2px 0;
}
.trow span { padding: 2px 4px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.trow:hover { filter: brightness(0.93); }
.trow.selected { outline: 2px solid #1565c0; outline-offset: -2px; }
.trow-green  { background: #e8f5e9; }
.trow-yellow { background: #fffde7; }
.trow-red    { background: #ffebee; }
#tbl-empty {
  font-size: 12px;
  color: #888;
  text-align: center;
  padding: 18px;
}

/* ── Detail card ────────────────────────────────────────────────── */
#detail-wrap {
  flex: 1;
  background: #fff;
  border: 1px solid #ccc;
  overflow-y: auto;
  padding: 8px 10px;
  min-height: 0;
  font-size: 12px;
}
#detail-wrap h4 {
  font-size: 12px;
  font-weight: bold;
  color: #1565c0;
  border-bottom: 1px solid #ddd;
  padding-bottom: 3px;
  margin-bottom: 5px;
  margin-top: 8px;
  letter-spacing: 0.04em;
}
#detail-wrap h4:first-child { margin-top: 0; }
.drow {
  display: flex;
  justify-content: space-between;
  padding: 2px 0;
  border-bottom: 1px dotted #eee;
}
.drow .dlabel { color: #444; }
.drow .dval   {
  font-weight: bold;
  color: #0d3c87;
  background: #dceeff;
  border: 1px solid #aac4e8;
  padding: 1px 6px;
  min-width: 90px;
  text-align: right;
}
.drow .dval.pass { background: #e8f5e9; color: #1b5e20; border-color: #a5d6a7; }
.drow .dval.fail { background: #ffebee; color: #b71c1c; border-color: #ef9a9a; }
#detail-placeholder {
  font-size: 12px;
  color: #999;
  padding: 12px 0;
  text-align: center;
}
</style>
</head>
<body>

<div id="hdr">SPUR GEAR DESIGN TOOL &mdash; SYNTHESIS &amp; OPTIMIZATION &nbsp;|&nbsp; Imperial Units</div>

<div id="body">

  <!-- ── Left Panel ───────────────────────────────────────────── -->
  <div id="left">

    <div class="sec">REQUIREMENTS</div>

    <div class="irow">
      <label>Power (hp)</label>
      <input type="number" id="inp-hp" value="5" min="0.01" step="0.1">
      <span class="unit">hp</span>
    </div>
    <div class="irow">
      <label>Pinion Speed (rpm)</label>
      <input type="number" id="inp-rpm" value="1750" min="1" step="10">
      <span class="unit">rpm</span>
    </div>
    <div class="irow">
      <label>Target Gear Ratio</label>
      <input type="number" id="inp-ratio" value="3.0" min="1" step="0.1">
    </div>
    <div class="irow">
      <label>Ratio Tolerance (%)</label>
      <input type="number" id="inp-rtol" value="2.0" min="0" max="20" step="0.5">
      <span class="unit">%</span>
    </div>
    <div class="irow">
      <label>Center Dist Min (in)</label>
      <input type="number" id="inp-cmin" value="2.0" min="0" step="0.25">
      <span class="unit">in</span>
    </div>
    <div class="irow">
      <label>Center Dist Max (in)</label>
      <input type="number" id="inp-cmax" value="5.0" min="0" step="0.25">
      <span class="unit">in</span>
    </div>

    <div class="sec">GEOMETRY</div>

    <div class="srow">
      <label>Pressure Angle</label>
      <select id="inp-pa">
        <option value="14.5">14.5&deg;</option>
        <option value="20" selected>20&deg;</option>
        <option value="25">25&deg;</option>
      </select>
    </div>
    <div class="irow">
      <label>Face Width (in)</label>
      <input type="number" id="inp-fw" value="1.0" min="0.1" step="0.125">
      <span class="unit">in</span>
    </div>

    <div class="sec">MATERIALS</div>

    <div class="srow">
      <label>Pinion Material</label>
      <select id="inp-mat1">
        <option value="0">Steel &mdash; Grade 1 (TH 180 HB)</option>
        <option value="1">Steel &mdash; Grade 1 (TH 240 HB)</option>
        <option value="2" selected>Steel &mdash; Grade 1 (TH 300 HB)</option>
        <option value="3">Steel &mdash; Grade 2 (carburized)</option>
        <option value="4">Cast Iron &mdash; Grade 20</option>
        <option value="5">Cast Iron &mdash; Grade 40</option>
        <option value="6">Bronze (AGMA 2C)</option>
      </select>
    </div>
    <div class="srow">
      <label>Gear Material</label>
      <select id="inp-mat2">
        <option value="0">Steel &mdash; Grade 1 (TH 180 HB)</option>
        <option value="1" selected>Steel &mdash; Grade 1 (TH 240 HB)</option>
        <option value="2">Steel &mdash; Grade 1 (TH 300 HB)</option>
        <option value="3">Steel &mdash; Grade 2 (carburized)</option>
        <option value="4">Cast Iron &mdash; Grade 20</option>
        <option value="5">Cast Iron &mdash; Grade 40</option>
        <option value="6">Bronze (AGMA 2C)</option>
      </select>
    </div>

    <div class="sec">AGMA FACTORS</div>

    <div class="irow">
      <label>Overload Factor Ko</label>
      <input type="number" id="inp-ko" value="1.25" min="1" step="0.05">
    </div>
    <div class="irow">
      <label>Load Dist Factor Km</label>
      <input type="number" id="inp-km" value="1.3" min="1" step="0.05">
    </div>
    <div class="irow">
      <label>AGMA Quality Qv (6-12)</label>
      <input type="number" id="inp-qv" value="8" min="6" max="12" step="1">
    </div>
    <div class="irow">
      <label>Req'd Bending SF</label>
      <input type="number" id="inp-sfb" value="1.5" min="1" step="0.1">
    </div>
    <div class="irow">
      <label>Req'd Contact SF</label>
      <input type="number" id="inp-sfc" value="1.2" min="1" step="0.1">
    </div>

    <button id="opt-btn" onclick="runOptimize()">&#9654; OPTIMIZE</button>
    <button id="report-btn" onclick="exportReport()">EXPORT REPORT</button>
    <div id="status-bar">&mdash; ready &mdash;</div>

  </div><!-- /left -->

  <!-- ── Right Panel ──────────────────────────────────────────── -->
  <div id="right">

    <!-- Map -->
    <div id="map-wrap">
      <canvas id="map-canvas"></canvas>
      <div id="tooltip"></div>
    </div>

    <!-- Bottom results -->
    <div id="results-wrap">

      <!-- Table -->
      <div id="tbl-wrap">
        <div id="tbl-header">
          <span>Pd</span>
          <span>N1</span>
          <span>N2</span>
          <span>Act. Ratio</span>
          <span>C (in)</span>
          <span>Eff. (%)</span>
          <span>SF_b</span>
          <span>SF_c</span>
        </div>
        <div id="tbl-body">
          <div id="tbl-empty">Press OPTIMIZE to run</div>
        </div>
      </div>

      <!-- Detail card -->
      <div id="detail-wrap">
        <div id="detail-placeholder">Select a candidate to view details</div>
      </div>

    </div><!-- /results-wrap -->
  </div><!-- /right -->

</div><!-- /body -->

<script>
'use strict';

// ── Material database ─────────────────────────────────────────────────────────
const MATERIALS = [
  { name: 'Steel — Grade 1 (TH 180 HB)', St: 25000,  Sc: 85000,  E: 30e6, nu: 0.3  },
  { name: 'Steel — Grade 1 (TH 240 HB)', St: 32500,  Sc: 105000, E: 30e6, nu: 0.3  },
  { name: 'Steel — Grade 1 (TH 300 HB)', St: 40000,  Sc: 120000, E: 30e6, nu: 0.3  },
  { name: 'Steel — Grade 2 (carburized)', St: 65000,  Sc: 225000, E: 30e6, nu: 0.3  },
  { name: 'Cast Iron — Grade 20',         St: 8500,   Sc: 50000,  E: 19e6, nu: 0.26 },
  { name: 'Cast Iron — Grade 40',         St: 13000,  Sc: 65000,  E: 22e6, nu: 0.26 },
  { name: 'Bronze (AGMA 2C)',             St: 23000,  Sc: 30000,  E: 17e6, nu: 0.34 },
];

const PD_SERIES = [2, 3, 4, 5, 6, 8, 10, 12, 16, 20];

// ── State ─────────────────────────────────────────────────────────────────────
let allCandidates = [];
let selectedIdx   = -1;

// ── Helpers ───────────────────────────────────────────────────────────────────
function gv(id) { return parseFloat(document.getElementById(id).value); }
function gi(id) { return parseInt(document.getElementById(id).value, 10); }

function jFactor(N, phi) {
  const lnN = Math.log(N);
  let J;
  if (phi === 14.5) {
    J = 0.27 * lnN - 0.12;
    J = Math.max(0.18, Math.min(0.38, J));
  } else if (phi === 25) {
    J = 0.36 * lnN - 0.18;
    J = Math.max(0.26, Math.min(0.54, J));
  } else {
    // 20 degrees (default)
    J = 0.32 * lnN - 0.154;
    J = Math.max(0.22, Math.min(0.48, J));
  }
  return J;
}

function kvFactor(V, Qv) {
  const B = 0.25 * Math.pow(12 - Qv, 2/3);
  const A = 50 + 56 * (1 - B);
  const Vt_max = Math.pow(A + (Qv - 3), 2);
  if (V > Vt_max) return null; // exceeds quality limit
  return Math.pow((A + Math.sqrt(V)) / A, B);
}

function contactRatio(d1, d2, C, phi_deg, Pd) {
  const phi = phi_deg * Math.PI / 180;
  const r1  = d1 / 2;
  const r2  = d2 / 2;
  const a   = 1 / Pd;  // addendum
  const ra1 = r1 + a;
  const ra2 = r2 + a;
  const rb1 = r1 * Math.cos(phi);
  const rb2 = r2 * Math.cos(phi);
  const num = Math.sqrt(ra1*ra1 - rb1*rb1) + Math.sqrt(ra2*ra2 - rb2*rb2) - C * Math.sin(phi);
  const den = (Math.PI / Pd) * Math.cos(phi);
  return num / den;
}

function meshEfficiency(N1, N2, phi_deg) {
  const mu   = 0.06;
  const phi  = phi_deg * Math.PI / 180;
  let   eta  = 1 - mu * Math.PI * (1/N1 + 1/N2) / Math.tan(phi);
  return Math.max(0.90, Math.min(0.9999, eta));
}

// ── Optimization engine ───────────────────────────────────────────────────────
function runOptimize() {
  document.getElementById('status-bar').textContent = 'Optimizing...';
  document.getElementById('status-bar').style.color = '#555';

  const H    = gv('inp-hp');
  const n1   = gv('inp-rpm');
  const mG_t = gv('inp-ratio');
  const rtol = gv('inp-rtol') / 100;
  const Cmin = gv('inp-cmin');
  const Cmax = gv('inp-cmax');
  const phi  = gv('inp-pa');
  const F    = gv('inp-fw');
  const Ko   = gv('inp-ko');
  const Km   = gv('inp-km');
  const Qv   = gi('inp-qv');
  const sfb_req = gv('inp-sfb');
  const sfc_req = gv('inp-sfc');

  const mat1 = MATERIALS[gi('inp-mat1')];
  const mat2 = MATERIALS[gi('inp-mat2')];

  // min teeth by pressure angle
  let N1min;
  if (phi === 14.5) N1min = 32;
  else if (phi === 25) N1min = 13;
  else N1min = 17;

  const Cp = Math.sqrt(1 / (Math.PI * ((1 - mat1.nu*mat1.nu)/mat1.E + (1 - mat2.nu*mat2.nu)/mat2.E)));
  const phi_rad = phi * Math.PI / 180;

  const candidates = [];

  for (const Pd of PD_SERIES) {
    for (let N1 = N1min; N1 <= 80; N1++) {
      const N2 = Math.round(N1 * mG_t);
      if (N2 < N1min) continue;
      const actualRatio = N2 / N1;
      if (Math.abs(actualRatio - mG_t) / mG_t > rtol) continue;

      const d1 = N1 / Pd;
      const d2 = N2 / Pd;
      const C  = (d1 + d2) / 2;
      if (C < Cmin || C > Cmax) continue;

      // Pitch line velocity
      const V = Math.PI * d1 * n1 / 12; // fpm

      // Dynamic factor
      const Kv = kvFactor(V, Qv);
      if (Kv === null) continue; // exceeds velocity limit for Qv

      // Tangential force
      const Wt = 33000 * H / V;

      // Size factor
      const J1 = jFactor(N1, phi);
      const J2 = jFactor(N2, phi);
      const Y1 = J1; // Lewis form factor approximation via J
      const Ks1 = Math.max(1.0, 1.192 * Math.pow(F * Math.sqrt(J1) / Pd, 0.0535));
      const Ks2 = Math.max(1.0, 1.192 * Math.pow(F * Math.sqrt(J2) / Pd, 0.0535));
      // Use pinion Ks (governs bending)
      const Ks = Ks1;

      // Bending stress (pinion governs)
      const sig_b = Wt * Pd * Ko * Kv * Ks * Km / (F * J1);
      const SF_bend = mat1.St / sig_b;

      // Contact stress geometry factor I
      const mG = actualRatio;
      const I = (Math.sin(phi_rad) * Math.cos(phi_rad) / 2) * (mG / (mG + 1));

      // Contact stress
      const sig_c = Cp * Math.sqrt(Wt * Ko * Kv * Ks * Km / (d1 * F * I));
      // Gear governs for contact (lower Sc)
      const Sc_gov = Math.min(mat1.Sc, mat2.Sc);
      const SF_contact = Sc_gov / sig_c;

      const passes_bend    = SF_bend    >= sfb_req;
      const passes_contact = SF_contact >= sfc_req;

      const eta = meshEfficiency(N1, N2, phi);
      const mp  = contactRatio(d1, d2, C, phi, Pd);

      // Derived geometry
      const addendum  = 1 / Pd;
      const dedendum  = 1.25 / Pd;
      const wholeDepth = addendum + dedendum;
      const od1 = d1 + 2 * addendum;
      const od2 = d2 + 2 * addendum;
      const rd1 = d1 - 2 * dedendum;
      const rd2 = d2 - 2 * dedendum;
      const bd1 = d1 * Math.cos(phi_rad);
      const bd2 = d2 * Math.cos(phi_rad);
      const circPitch = Math.PI / Pd;
      const Wr = Wt * Math.tan(phi_rad);
      const Wn = Wt / Math.cos(phi_rad);

      candidates.push({
        Pd, N1, N2, actualRatio, d1, d2, C, F, phi,
        od1, od2, rd1, rd2, bd1, bd2,
        addendum, dedendum, wholeDepth, circPitch,
        V, Wt, Wr, Wn, Kv, Ks,
        J1, J2, sig_b, SF_bend,
        Cp, I, sig_c, SF_contact,
        passes_bend, passes_contact,
        eta, mp,
        mat1, mat2, Ko, Km, Qv,
        sfb_req, sfc_req
      });
    }
  }

  // Sort: passing both first (by eta desc), then partial, then failing
  candidates.sort((a, b) => {
    const scoreA = (a.passes_bend && a.passes_contact) ? 2 : (a.passes_bend || a.passes_contact) ? 1 : 0;
    const scoreB = (b.passes_bend && b.passes_contact) ? 2 : (b.passes_bend || b.passes_contact) ? 1 : 0;
    if (scoreB !== scoreA) return scoreB - scoreA;
    return b.eta - a.eta;
  });

  allCandidates = candidates;
  selectedIdx = candidates.length > 0 ? 0 : -1;

  // Update status
  const nPass = candidates.filter(c => c.passes_bend && c.passes_contact).length;
  const sb = document.getElementById('status-bar');
  if (candidates.length === 0) {
    sb.textContent = 'No candidates found — check inputs.';
    sb.style.color = '#c62828';
  } else if (nPass === 0) {
    sb.textContent = `${candidates.length} candidates found (0 passing) — relax constraints`;
    sb.style.color = '#c62828';
  } else {
    sb.textContent = `${candidates.length} candidates found (${nPass} passing)`;
    sb.style.color = '#1b5e20';
  }

  renderTable();
  drawMap();
  if (selectedIdx >= 0) renderDetail(allCandidates[selectedIdx]);
}

// ── Table rendering ───────────────────────────────────────────────────────────
function rowColor(c) {
  if (c.passes_bend && c.passes_contact) return 'trow-green';
  if (c.passes_bend || c.passes_contact) return 'trow-yellow';
  return 'trow-red';
}

function bestIdx() {
  // Best = highest eta among all-green
  let bi = -1, bestEta = -1;
  allCandidates.forEach((c, i) => {
    if (c.passes_bend && c.passes_contact && c.eta > bestEta) {
      bestEta = c.eta; bi = i;
    }
  });
  return bi;
}

function renderTable() {
  const body = document.getElementById('tbl-body');
  body.innerHTML = '';
  if (allCandidates.length === 0) {
    body.innerHTML = '<div id="tbl-empty">No candidates — adjust parameters</div>';
    return;
  }
  const bi = bestIdx();
  allCandidates.forEach((c, i) => {
    const row = document.createElement('div');
    row.className = 'trow ' + rowColor(c) + (i === selectedIdx ? ' selected' : '');
    row.dataset.idx = i;
    const star = (i === bi) ? '&#9733;' : '';
    row.innerHTML =
      `<span>${star}${c.Pd}</span>` +
      `<span>${c.N1}</span>` +
      `<span>${c.N2}</span>` +
      `<span>${c.actualRatio.toFixed(3)}</span>` +
      `<span>${c.C.toFixed(3)}</span>` +
      `<span>${(c.eta * 100).toFixed(2)}</span>` +
      `<span>${c.SF_bend.toFixed(2)}</span>` +
      `<span>${c.SF_contact.toFixed(2)}</span>`;
    row.addEventListener('click', () => selectCandidate(i));
    body.appendChild(row);
  });
}

function selectCandidate(i) {
  selectedIdx = i;
  // Update row highlights
  document.querySelectorAll('.trow').forEach(r => {
    r.classList.toggle('selected', parseInt(r.dataset.idx) === i);
  });
  renderDetail(allCandidates[i]);
  drawMap();
}

// ── Detail card ───────────────────────────────────────────────────────────────
function drow(label, val, cls='') {
  return `<div class="drow"><span class="dlabel">${label}</span><span class="dval ${cls}">${val}</span></div>`;
}

function renderDetail(c) {
  const wrap = document.getElementById('detail-wrap');
  const sfbPass = c.SF_bend    >= c.sfb_req ? 'pass' : 'fail';
  const sfcPass = c.SF_contact >= c.sfc_req ? 'pass' : 'fail';
  const mpFlag  = c.mp < 1.2 ? ' ⚠' : '';

  wrap.innerHTML =
    '<h4>GEOMETRY</h4>' +
    drow('Diametral Pitch Pd', c.Pd + ' in⁻¹') +
    drow('Pinion teeth N1', c.N1) +
    drow('Gear teeth N2', c.N2) +
    drow('Actual ratio', c.actualRatio.toFixed(4)) +
    drow('Pitch dia — pinion d1', c.d1.toFixed(4) + ' in') +
    drow('Pitch dia — gear d2', c.d2.toFixed(4) + ' in') +
    drow('Center distance C', c.C.toFixed(4) + ' in') +
    drow('Outside dia — pinion', c.od1.toFixed(4) + ' in') +
    drow('Outside dia — gear', c.od2.toFixed(4) + ' in') +
    drow('Root dia — pinion', c.rd1.toFixed(4) + ' in') +
    drow('Root dia — gear', c.rd2.toFixed(4) + ' in') +
    drow('Base circle — pinion', c.bd1.toFixed(4) + ' in') +
    drow('Base circle — gear', c.bd2.toFixed(4) + ' in') +
    drow('Circular pitch', c.circPitch.toFixed(4) + ' in') +
    drow('Addendum a', c.addendum.toFixed(4) + ' in') +
    drow('Dedendum b', c.dedendum.toFixed(4) + ' in') +
    drow('Whole depth ht', c.wholeDepth.toFixed(4) + ' in') +
    drow('Contact ratio mp', c.mp.toFixed(3) + mpFlag) +

    '<h4>LOADING &amp; DYNAMICS</h4>' +
    drow('Pitch line vel V', c.V.toFixed(1) + ' fpm') +
    drow('Tangential force Wt', c.Wt.toFixed(1) + ' lbf') +
    drow('Radial force Wr', c.Wr.toFixed(1) + ' lbf') +
    drow('Normal force Wn', c.Wn.toFixed(1) + ' lbf') +
    drow('Dynamic factor Kv', c.Kv.toFixed(4)) +
    drow('Size factor Ks', c.Ks.toFixed(4)) +
    drow('J factor (pinion)', c.J1.toFixed(4)) +

    '<h4>AGMA BENDING (pinion governs)</h4>' +
    drow('Bending stress \u03c3_b', c.sig_b.toFixed(0) + ' psi') +
    drow('Allow. bend stress Sat', c.mat1.St.toFixed(0) + ' psi') +
    drow('Bending SF (actual)', c.SF_bend.toFixed(3), sfbPass) +
    drow('Req\u2019d bending SF', c.sfb_req.toFixed(2)) +

    '<h4>AGMA CONTACT</h4>' +
    drow('Contact stress \u03c3_c', c.sig_c.toFixed(0) + ' psi') +
    drow('Allow. contact Sac', Math.min(c.mat1.Sc, c.mat2.Sc).toFixed(0) + ' psi') +
    drow('Contact SF (actual)', c.SF_contact.toFixed(3), sfcPass) +
    drow('Req\u2019d contact SF', c.sfc_req.toFixed(2)) +
    drow('Elastic coeff Cp', c.Cp.toFixed(1) + ' psi\u00bd') +
    drow('Geometry factor I', c.I.toFixed(4)) +

    '<h4>EFFICIENCY</h4>' +
    drow('Mesh efficiency \u03b7', (c.eta * 100).toFixed(3) + ' %') +
    '<div style="font-size:11px;color:#888;padding:3px 0;">' +
    '\u03b7 = 1 \u2212 \u03bc\u03c0(1/N1+1/N2)/tan(\u03d5) &mdash; sliding loss approx., \u03bc=0.06' +
    '</div>';
}

// ── Canvas / Map ──────────────────────────────────────────────────────────────
function sizeCanvas() {
  const cv   = document.getElementById('map-canvas');
  const wrap = document.getElementById('map-wrap');
  const dpr  = window.devicePixelRatio || 1;
  const w    = wrap.clientWidth;
  const h    = wrap.clientHeight;
  if (cv.width  !== Math.round(w * dpr) ||
      cv.height !== Math.round(h * dpr)) {
    cv.width  = Math.round(w * dpr);
    cv.height = Math.round(h * dpr);
    cv.style.width  = w + 'px';
    cv.style.height = h + 'px';
  }
}

function drawMap() {
  sizeCanvas();
  const cv  = document.getElementById('map-canvas');
  const ctx = cv.getContext('2d');
  const dpr = window.devicePixelRatio || 1;
  const W   = cv.width, H = cv.height;

  ctx.clearRect(0, 0, W, H);
  ctx.fillStyle = '#fff';
  ctx.fillRect(0, 0, W, H);
  ctx.save();
  ctx.scale(dpr, dpr);
  const w = W / dpr, h = H / dpr;

  const pad = { t: 34, r: 24, b: 44, l: 58 };
  const pw  = w - pad.l - pad.r;
  const ph  = h - pad.t - pad.b;

  // Title
  ctx.fillStyle = '#222';
  ctx.font = "bold 12px 'Courier New'";
  ctx.textAlign = 'center';
  ctx.fillText('DESIGN SPACE MAP \u2014 efficiency vs center distance', w / 2, 18);

  if (allCandidates.length === 0) {
    ctx.fillStyle = '#aaa';
    ctx.font = "13px 'Courier New'";
    ctx.fillText('Press OPTIMIZE to run', w / 2, h / 2);
    ctx.restore();
    return;
  }

  // Data ranges
  const Cs   = allCandidates.map(c => c.C);
  const etas = allCandidates.map(c => c.eta * 100);
  let xMin = Math.min(...Cs),   xMax = Math.max(...Cs);
  let yMin = Math.min(...etas), yMax = Math.max(...etas);
  const xPad = (xMax - xMin) * 0.12 || 0.5;
  const yPad = (yMax - yMin) * 0.12 || 0.5;
  xMin -= xPad; xMax += xPad;
  yMin -= yPad; yMax += yPad;

  const px = v => pad.l + (v - xMin) / (xMax - xMin) * pw;
  const py = v => pad.t + ph - (v - yMin) / (yMax - yMin) * ph;

  // Grid
  ctx.strokeStyle = '#e0e0e0';
  ctx.lineWidth   = 0.8;
  ctx.setLineDash([3, 4]);
  const nX = 6, nY = 5;
  for (let i = 0; i <= nY; i++) {
    const yv = yMin + i * (yMax - yMin) / nY;
    const yp = py(yv);
    ctx.beginPath(); ctx.moveTo(pad.l, yp); ctx.lineTo(pad.l + pw, yp); ctx.stroke();
  }
  for (let i = 0; i <= nX; i++) {
    const xv = xMin + i * (xMax - xMin) / nX;
    const xp = px(xv);
    ctx.beginPath(); ctx.moveTo(xp, pad.t); ctx.lineTo(xp, pad.t + ph); ctx.stroke();
  }
  ctx.setLineDash([]);

  // Axes
  ctx.strokeStyle = '#444';
  ctx.lineWidth   = 1.2;
  ctx.beginPath();
  ctx.moveTo(pad.l, pad.t); ctx.lineTo(pad.l, pad.t + ph); ctx.lineTo(pad.l + pw, pad.t + ph);
  ctx.stroke();

  // X tick labels
  ctx.fillStyle   = '#333';
  ctx.font        = "10px 'Courier New'";
  ctx.textAlign   = 'center';
  for (let i = 0; i <= nX; i++) {
    const xv = xMin + i * (xMax - xMin) / nX;
    const xp = px(xv);
    ctx.fillText(xv.toFixed(2), xp, pad.t + ph + 14);
  }
  ctx.fillStyle   = '#333';
  ctx.font        = "11px 'Courier New'";
  ctx.textAlign   = 'center';
  ctx.fillText('Center Distance C (in)', pad.l + pw / 2, h - 4);

  // Y tick labels
  ctx.textAlign = 'right';
  ctx.font      = "10px 'Courier New'";
  for (let i = 0; i <= nY; i++) {
    const yv = yMin + i * (yMax - yMin) / nY;
    const yp = py(yv);
    ctx.fillText(yv.toFixed(2), pad.l - 5, yp + 3);
  }
  // Y axis label (rotated)
  ctx.save();
  ctx.translate(12, pad.t + ph / 2);
  ctx.rotate(-Math.PI / 2);
  ctx.textAlign = 'center';
  ctx.font      = "11px 'Courier New'";
  ctx.fillStyle = '#333';
  ctx.fillText('Mesh Efficiency (%)', 0, 0);
  ctx.restore();

  // Find best
  const bi = bestIdx();

  // Draw dots
  allCandidates.forEach((c, i) => {
    const xp = px(c.C);
    const yp = py(c.eta * 100);
    const isSelected = i === selectedIdx;
    const isBest     = i === bi;

    // Dot color
    let fillColor;
    if (c.passes_bend && c.passes_contact) fillColor = '#43a047';
    else if (c.passes_bend || c.passes_contact) fillColor = '#f9a825';
    else fillColor = '#c62828';

    const r = isBest ? 8 : 5;

    // Gold ring for best
    if (isBest) {
      ctx.beginPath();
      ctx.arc(xp, yp, r + 4, 0, 2 * Math.PI);
      ctx.fillStyle = '#ffd600';
      ctx.fill();
    }

    // Blue ring for selected
    if (isSelected) {
      ctx.beginPath();
      ctx.arc(xp, yp, r + 3, 0, 2 * Math.PI);
      ctx.fillStyle = '#1565c0';
      ctx.fill();
    }

    ctx.beginPath();
    ctx.arc(xp, yp, r, 0, 2 * Math.PI);
    ctx.fillStyle = fillColor;
    ctx.fill();
  });

  // Legend
  const lx = pad.l + pw - 5, ly = pad.t + 10;
  const legendItems = [
    { color: '#43a047', label: 'Pass both SF' },
    { color: '#f9a825', label: 'Pass one SF'  },
    { color: '#c62828', label: 'Fail both SF' },
    { color: '#ffd600', label: 'Best (highest \u03b7)' },
  ];
  ctx.textAlign = 'right';
  ctx.font = "10px 'Courier New'";
  legendItems.forEach((item, i) => {
    const iy = ly + i * 14;
    ctx.beginPath();
    ctx.arc(lx - 50, iy, 4, 0, 2 * Math.PI);
    ctx.fillStyle = item.color;
    ctx.fill();
    ctx.fillStyle = '#333';
    ctx.fillText(item.label, lx, iy + 3);
  });

  ctx.restore();
}

// ── Tooltip & click on map ────────────────────────────────────────────────────
(function() {
  const cv      = document.getElementById('map-canvas');
  const tooltip = document.getElementById('tooltip');
  const pad     = { t: 34, r: 24, b: 44, l: 58 };

  function hitTest(ex, ey) {
    if (allCandidates.length === 0) return -1;
    const rect = cv.getBoundingClientRect();
    const mx   = ex - rect.left;
    const my   = ey - rect.top;
    const w    = cv.clientWidth, h = cv.clientHeight;
    const pw   = w - pad.l - pad.r, ph = h - pad.t - pad.b;

    const Cs   = allCandidates.map(c => c.C);
    const etas = allCandidates.map(c => c.eta * 100);
    let xMin = Math.min(...Cs),   xMax = Math.max(...Cs);
    let yMin = Math.min(...etas), yMax = Math.max(...etas);
    const xPad = (xMax - xMin) * 0.12 || 0.5;
    const yPad = (yMax - yMin) * 0.12 || 0.5;
    xMin -= xPad; xMax += xPad;
    yMin -= yPad; yMax += yPad;

    const px = v => pad.l + (v - xMin) / (xMax - xMin) * pw;
    const py = v => pad.t + ph - (v - yMin) / (yMax - yMin) * ph;

    let best = -1, bestDist = 12;
    allCandidates.forEach((c, i) => {
      const dx = mx - px(c.C);
      const dy = my - py(c.eta * 100);
      const d  = Math.sqrt(dx*dx + dy*dy);
      if (d < bestDist) { bestDist = d; best = i; }
    });
    return best;
  }

  cv.addEventListener('mousemove', e => {
    const i = hitTest(e.clientX, e.clientY);
    if (i < 0) { tooltip.style.display = 'none'; return; }
    const c = allCandidates[i];
    const rect = cv.getBoundingClientRect();
    let tx = e.clientX - rect.left + 12;
    let ty = e.clientY - rect.top  + 12;
    // keep inside canvas
    if (tx + 200 > cv.clientWidth)  tx = e.clientX - rect.left - 210;
    if (ty + 130 > cv.clientHeight) ty = e.clientY - rect.top  - 130;
    tooltip.style.left    = tx + 'px';
    tooltip.style.top     = ty + 'px';
    tooltip.style.display = 'block';
    tooltip.textContent   =
      `Pd=${c.Pd}  N1\u00d7N2=${c.N1}\u00d7${c.N2}\n` +
      `C=${c.C.toFixed(3)} in\n` +
      `Ratio=${c.actualRatio.toFixed(4)}\n` +
      `Eff=${(c.eta*100).toFixed(3)}%\n` +
      `SF_bend=${c.SF_bend.toFixed(3)}\n` +
      `SF_cont=${c.SF_contact.toFixed(3)}`;
  });

  cv.addEventListener('mouseleave', () => { tooltip.style.display = 'none'; });

  cv.addEventListener('click', e => {
    const i = hitTest(e.clientX, e.clientY);
    if (i >= 0) selectCandidate(i);
  });
})();

// ── Report export ─────────────────────────────────────────────────────────────
function exportReport() {
  const idx = selectedIdx >= 0 ? selectedIdx : bestIdx();
  if (idx < 0) {
    alert('Run OPTIMIZE first.');
    return;
  }
  const c = allCandidates[idx];

  const lines = [];
  const hr = '='.repeat(72);
  const hr2 = '-'.repeat(72);

  lines.push(hr);
  lines.push('  SPUR GEAR DESIGN SYNTHESIS & OPTIMIZATION REPORT');
  lines.push('  Generated by SPUR_GEARS.py  —  Imperial Units');
  lines.push(hr);
  lines.push('');

  lines.push('  DESIGN INPUTS');
  lines.push(hr2);
  lines.push(`  Power                    : ${gv('inp-hp')} hp`);
  lines.push(`  Pinion speed             : ${gv('inp-rpm')} rpm`);
  lines.push(`  Target gear ratio        : ${gv('inp-ratio')}`);
  lines.push(`  Ratio tolerance          : ${gv('inp-rtol')} %`);
  lines.push(`  Center dist range        : ${gv('inp-cmin')} to ${gv('inp-cmax')} in`);
  lines.push(`  Pressure angle           : ${gv('inp-pa')} deg`);
  lines.push(`  Face width F             : ${gv('inp-fw')} in`);
  lines.push(`  Pinion material          : ${c.mat1.name}`);
  lines.push(`  Gear material            : ${c.mat2.name}`);
  lines.push(`  Overload factor Ko       : ${c.Ko}`);
  lines.push(`  Load dist factor Km      : ${c.Km}`);
  lines.push(`  AGMA quality number Qv   : ${c.Qv}`);
  lines.push(`  Req'd bending SF         : ${c.sfb_req}`);
  lines.push(`  Req'd contact SF         : ${c.sfc_req}`);
  lines.push('');

  lines.push('  SELECTED GEAR SET');
  lines.push(hr2);
  lines.push('  GEOMETRY');
  lines.push(`  Diametral pitch Pd       : ${c.Pd} in^-1`);
  lines.push(`  Pinion teeth N1          : ${c.N1}`);
  lines.push(`  Gear teeth N2            : ${c.N2}`);
  lines.push(`  Actual ratio             : ${c.actualRatio.toFixed(4)}`);
  lines.push(`  Pitch dia pinion d1      : ${c.d1.toFixed(4)} in`);
  lines.push(`  Pitch dia gear d2        : ${c.d2.toFixed(4)} in`);
  lines.push(`  Center distance C        : ${c.C.toFixed(4)} in`);
  lines.push(`  Outside dia pinion       : ${c.od1.toFixed(4)} in`);
  lines.push(`  Outside dia gear         : ${c.od2.toFixed(4)} in`);
  lines.push(`  Root dia pinion          : ${c.rd1.toFixed(4)} in`);
  lines.push(`  Root dia gear            : ${c.rd2.toFixed(4)} in`);
  lines.push(`  Base circle pinion       : ${c.bd1.toFixed(4)} in`);
  lines.push(`  Base circle gear         : ${c.bd2.toFixed(4)} in`);
  lines.push(`  Circular pitch           : ${c.circPitch.toFixed(4)} in`);
  lines.push(`  Addendum a               : ${c.addendum.toFixed(4)} in`);
  lines.push(`  Dedendum b               : ${c.dedendum.toFixed(4)} in`);
  lines.push(`  Whole depth ht           : ${c.wholeDepth.toFixed(4)} in`);
  lines.push(`  Contact ratio mp         : ${c.mp.toFixed(4)}${c.mp < 1.2 ? '  *** BELOW 1.2 ***' : ''}`);
  lines.push('');

  lines.push('  LOADING & DYNAMICS');
  lines.push(`  Pitch line velocity V    : ${c.V.toFixed(2)} fpm`);
  lines.push(`  Tangential force Wt      : ${c.Wt.toFixed(2)} lbf`);
  lines.push(`  Radial force Wr          : ${c.Wr.toFixed(2)} lbf`);
  lines.push(`  Normal force Wn          : ${c.Wn.toFixed(2)} lbf`);
  lines.push(`  Dynamic factor Kv        : ${c.Kv.toFixed(5)}`);
  lines.push(`  Size factor Ks           : ${c.Ks.toFixed(5)}`);
  lines.push(`  J factor (pinion)        : ${c.J1.toFixed(5)}`);
  lines.push(`  J factor (gear)          : ${c.J2.toFixed(5)}`);
  lines.push('');

  lines.push('  AGMA BENDING (pinion governs)');
  lines.push(`  Bending stress sig_b     : ${c.sig_b.toFixed(1)} psi`);
  lines.push(`  Allow bending stress Sat : ${c.mat1.St.toFixed(0)} psi`);
  lines.push(`  Actual bending SF        : ${c.SF_bend.toFixed(4)}`);
  lines.push(`  Required bending SF      : ${c.sfb_req.toFixed(2)}`);
  lines.push(`  BENDING STATUS           : ${c.passes_bend ? 'PASS' : 'FAIL'}`);
  lines.push('');

  lines.push('  AGMA CONTACT');
  lines.push(`  Contact stress sig_c     : ${c.sig_c.toFixed(1)} psi`);
  lines.push(`  Allow contact stress Sac : ${Math.min(c.mat1.Sc, c.mat2.Sc).toFixed(0)} psi`);
  lines.push(`  Elastic coeff Cp         : ${c.Cp.toFixed(2)} psi^0.5`);
  lines.push(`  Geometry factor I        : ${c.I.toFixed(5)}`);
  lines.push(`  Actual contact SF        : ${c.SF_contact.toFixed(4)}`);
  lines.push(`  Required contact SF      : ${c.sfc_req.toFixed(2)}`);
  lines.push(`  CONTACT STATUS           : ${c.passes_contact ? 'PASS' : 'FAIL'}`);
  lines.push('');

  lines.push('  EFFICIENCY');
  lines.push(`  Mesh efficiency eta      : ${(c.eta * 100).toFixed(4)} %`);
  lines.push('  Formula: eta = 1 - mu*pi*(1/N1+1/N2)/tan(phi)');
  lines.push('           mu = 0.06 (well-lubricated sliding loss approximation)');
  lines.push('');

  lines.push('  OPTIMIZATION SUMMARY');
  lines.push(hr2);
  const nPass = allCandidates.filter(x => x.passes_bend && x.passes_contact).length;
  lines.push(`  Total candidates found   : ${allCandidates.length}`);
  lines.push(`  Passing candidates       : ${nPass}`);
  lines.push('');
  lines.push(hr);

  const reportText = lines.join('\n');

  fetch('/report', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text: reportText })
  })
  .then(r => r.json())
  .then(d => {
    if (!d.ok) alert('Report error: ' + d.error);
  })
  .catch(err => alert('Report request failed: ' + err));
}

// ── Resize ────────────────────────────────────────────────────────────────────
window.addEventListener('resize', () => {
  sizeCanvas();
  drawMap();
});

// ── Init ──────────────────────────────────────────────────────────────────────
window.addEventListener('load', () => {
  sizeCanvas();
  drawMap();
});
</script>
</body>
</html>
"""


# ── Report handler ────────────────────────────────────────────────────────────
def generate_report(data: dict) -> str:
    """Save the plain-text report to a temp file and open it."""
    text = data.get('text', '')
    tmp_dir  = tempfile.mkdtemp()
    tmp_path = os.path.join(tmp_dir, 'spur_gear_report.txt')
    with open(tmp_path, 'w', encoding='utf-8') as f:
        f.write(text)

    # Open with OS default app
    if sys.platform.startswith('darwin'):
        subprocess.Popen(['open', tmp_path])
    elif sys.platform.startswith('win'):
        os.startfile(tmp_path)
    else:
        subprocess.Popen(['xdg-open', tmp_path])

    return tmp_path


# ── HTTP server ───────────────────────────────────────────────────────────────
class _Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = HTML.encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
        self.send_header('Pragma', 'no-cache')
        self.send_header('Expires', '0')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path == '/report':
            try:
                length = int(self.headers.get('Content-Length', 0))
                body   = self.rfile.read(length)
                data   = json.loads(body)
                path   = generate_report(data)
                resp   = json.dumps({'ok': True, 'path': path}).encode()
                self.send_response(200)
            except Exception as exc:
                resp = json.dumps({'ok': False, 'error': str(exc)}).encode()
                self.send_response(500)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *_):
        pass  # suppress per-request logs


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

    print(f'  Spur Gear Design Tool')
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
