#!/usr/bin/env python3
"""
SIMPLY_SUPPORTED_BEAMS.py
────────────────────────────────────────────────────────────────────────────────
Simply Supported Beam Analysis Tool — browser-based GUI
  Supports: one pin (resists vertical force, no moment) and one roller
  (resists vertical force only).  Both supports at user-defined locations;
  overhanging beams supported.  All applied loads are vertical.

Launch:  python3 SIMPLY_SUPPORTED_BEAMS.py
Stops:   Ctrl-C in the terminal

Dependencies: Python stdlib only (http.server, webbrowser, threading, socket)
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
<title>Simply Supported Beam Analysis</title>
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

/* ── Header ────────────────────────────────────────────────────── */
#hdr {
  background: #1565c0;
  color: #fff;
  padding: 10px 16px;
  font-size: 13px;
  font-weight: bold;
  flex-shrink: 0;
  letter-spacing: 0.03em;
}

/* ── Body ──────────────────────────────────────────────────────── */
#body {
  display: flex;
  flex: 1;
  overflow: hidden;
  padding: 8px;
  gap: 8px;
  min-height: 0;
}

/* ── Left panel ────────────────────────────────────────────────── */
#left {
  width: 320px;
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
  width: 148px;
  flex-shrink: 0;
}
.irow input[type=number] {
  font-family: inherit;
  font-size: 13px;
  width: 72px;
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
  font-size: 13px;
  padding: 3px 5px;
  border: 1px solid #bbb;
  background: #f9f9f9;
  color: #111;
  width: 170px;
}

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
#calc-btn:active { background: #08306e; }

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

/* ── Report modal ───────────────────────────────────────────── */
#rpt-modal {
  display: none;
  position: fixed;
  top: 0; left: 0;
  width: 100%; height: 100%;
  background: rgba(0,0,0,0.45);
  z-index: 1000;
  align-items: center;
  justify-content: center;
}
#rpt-box {
  background: #fff;
  border: 2px solid #1565c0;
  padding: 20px 24px;
  width: 360px;
  font-family: 'Courier New', Courier, monospace;
}
#rpt-box h3 { font-size: 13px; color: #1565c0; letter-spacing: 0.06em; margin-bottom: 14px; }
.rpt-field { margin-bottom: 10px; }
.rpt-field label { display: block; font-size: 11px; color: #555; margin-bottom: 3px; }
.rpt-field input {
  font-family: inherit; font-size: 13px; width: 100%;
  padding: 4px 6px; border: 1px solid #bbb; background: #f9f9f9; color: #111;
}
#rpt-btns { display: flex; gap: 8px; margin-top: 14px; }
#rpt-submit {
  flex: 1; padding: 8px; background: #1565c0; color: #fff;
  border: none; font-family: inherit; font-size: 13px; font-weight: bold; cursor: pointer;
}
#rpt-submit:hover { background: #0d47a1; }
#rpt-submit:disabled { background: #90a4ae; cursor: default; }
#rpt-cancel {
  padding: 8px 14px; background: #eee; color: #333;
  border: 1px solid #bbb; font-family: inherit; font-size: 13px; cursor: pointer;
}
#rpt-status { font-size: 11px; margin-top: 8px; color: #555; min-height: 16px; }

.orow {
  display: flex;
  align-items: center;
  padding: 4px 10px;
  gap: 4px;
}
.orow label {
  font-size: 12px;
  color: #222;
  width: 148px;
  flex-shrink: 0;
}
.oval {
  font-family: inherit;
  font-size: 13px;
  font-weight: bold;
  width: 88px;
  padding: 3px 6px;
  background: #dceeff;
  color: #0d3c87;
  border: 1px solid #aac4e8;
  text-align: right;
}

/* ── Cross-section card selector ───────────────────────────────── */
.sect-label { font-size: 12px; color: #666; padding: 6px 10px 3px; display: block; }
.sect-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 6px;
  padding: 4px 10px 6px;
}
.sect-card {
  border: 2px solid #ddd;
  background: #fafafa;
  cursor: pointer;
  padding: 6px 4px 5px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}
.sect-card:hover { border-color: #90caf9; background: #f0f7ff; }
.sect-card.active { border-color: #1565c0; background: #e8f0fe; }
.sect-card svg { display: block; }
.sect-card span { font-size: 11px; color: #444; font-weight: bold; }
.sect-card.active span { color: #1565c0; }
/* ── Section dimension diagram ──────────────────────────────────── */
.sect-diag { padding: 2px 8px 4px; }
.sect-diag svg { display: block; width: 100%; height: auto; }

/* ── Distributed load table ─────────────────────────────────────── */
.dist-wrap { padding: 4px 10px 6px; }
.dist-hdr {
  display: grid;
  grid-template-columns: 50px 50px 58px 58px 22px;
  gap: 3px;
  font-size: 11px;
  color: #333;
  padding-bottom: 3px;
  text-align: center;
}
.dist-row {
  display: grid;
  grid-template-columns: 50px 50px 58px 58px 22px;
  gap: 3px;
  margin-bottom: 3px;
  align-items: center;
}
.dist-inp {
  font-family: inherit;
  font-size: 13px;
  width: 100%;
  padding: 3px 4px;
  border: 1px solid #bbb;
  background: #f9f9f9;
  color: #111;
  text-align: center;
}
.dist-rm {
  background: #c62828;
  color: white;
  border: none;
  cursor: pointer;
  font-size: 13px;
  font-weight: bold;
  width: 22px;
  height: 22px;
  line-height: 1;
  padding: 0;
}
.dist-add {
  margin-top: 4px;
  font-family: inherit;
  font-size: 11px;
  background: #e8f0fe;
  color: #1565c0;
  border: 1px solid #90caf9;
  cursor: pointer;
  padding: 4px 0;
  width: 100%;
}
.dist-note { font-size: 11px; color: #555; margin-top: 3px; }

/* ── Point load table ───────────────────────────────────────────── */
.pt-wrap { padding: 4px 10px 6px; }
.pt-hdr {
  display: grid;
  grid-template-columns: 90px 90px 22px;
  gap: 3px;
  font-size: 11px;
  color: #333;
  padding-bottom: 3px;
  text-align: center;
}
.pt-row {
  display: grid;
  grid-template-columns: 90px 90px 22px;
  gap: 3px;
  margin-bottom: 3px;
  align-items: center;
}
.pt-inp {
  font-family: inherit;
  font-size: 13px;
  width: 100%;
  padding: 3px 4px;
  border: 1px solid #bbb;
  background: #f9f9f9;
  color: #111;
  text-align: center;
}
.pt-add {
  margin-top: 4px;
  font-family: inherit;
  font-size: 11px;
  background: #e8f0fe;
  color: #1565c0;
  border: 1px solid #90caf9;
  cursor: pointer;
  padding: 4px 0;
  width: 100%;
}
.pt-note { font-size: 11px; color: #555; margin-top: 3px; }

/* ── Right panel ───────────────────────────────────────────────── */
#right {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 0;
  min-height: 0;
}

.cvwrap {
  flex: 1;
  position: relative;
  background: #fff;
  border: 1px solid #ccc;
  min-height: 0;
}
#wrap-schem { flex: 1.5; }

.cvwrap canvas {
  position: absolute;
  top: 0; left: 0;
  width: 100%; height: 100%;
}

/* ── Footer ────────────────────────────────────────────────────── */
#ftr {
  background: #fff;
  border: 1px solid #ccc;
  padding: 5px 14px;
  display: flex;
  gap: 16px;
  flex-shrink: 0;
  margin: 0 8px 8px;
  align-items: flex-start;
  flex-wrap: wrap;
}
.fcol h4 { font-size: 11px; color: #1565c0; font-weight: bold; margin-bottom: 2px; letter-spacing: 0.05em; }
.fcol p  { font-size: 11px; color: #555; line-height: 1.5; }
.fsep    { width: 1px; background: #ddd; align-self: stretch; }
</style>
</head>
<body>

<div id="hdr">&#9632; SIMPLY SUPPORTED BEAM ANALYSIS &nbsp;&middot;&nbsp; Pin + Roller &nbsp;&middot;&nbsp; Arbitrary Support Locations</div>

<div id="body">

  <!-- ── LEFT PANEL ──────────────────────────────────────────── -->
  <div id="left">

    <div class="sec">POINT LOADS</div>
    <div class="pt-wrap">
      <div class="pt-hdr"><span>x (m)</span><span>P (N)</span><span></span></div>
      <div id="pt-rows"></div>
      <button class="pt-add" onclick="addPointLoad()">+ Add Point Load</button>
      <div class="pt-note">P positive = downward &nbsp;&middot;&nbsp; 0 &le; x &le; L</div>
    </div>

    <div class="sec">BEAM GEOMETRY</div>
    <div class="irow"><label>Length  L</label><input type="number" id="L" value="2.0" step="any"><span class="unit">m</span></div>
    <div class="irow"><label>Pin location  x&#8346;</label><input type="number" id="x-pin" value="0.0" step="any"><span class="unit">m</span></div>
    <div class="irow"><label>Roller location  x&#8322;</label><input type="number" id="x-rol" value="2.0" step="any"><span class="unit">m</span></div>

    <span class="sect-label">Cross-Section Type</span>
    <div class="sect-grid">
      <div class="sect-card active" onclick="selectSect(this,'rect')">
        <svg viewBox="0 0 70 48" width="70" height="48"><rect x="8" y="8" width="54" height="32" fill="#78909c" stroke="#37474f" stroke-width="2"/></svg>
        <span>Rectangular</span>
      </div>
      <div class="sect-card" onclick="selectSect(this,'circ')">
        <svg viewBox="0 0 70 48" width="70" height="48"><circle cx="35" cy="24" r="20" fill="#78909c" stroke="#37474f" stroke-width="2"/></svg>
        <span>Circular</span>
      </div>
      <div class="sect-card" onclick="selectSect(this,'ibeam')">
        <svg viewBox="0 0 70 52" width="70" height="52">
          <rect x="7"  y="6"  width="56" height="10" fill="#78909c" stroke="#37474f" stroke-width="1.5"/>
          <rect x="28" y="16" width="14" height="20" fill="#78909c" stroke="#37474f" stroke-width="1.5"/>
          <rect x="7"  y="36" width="56" height="10" fill="#78909c" stroke="#37474f" stroke-width="1.5"/>
        </svg>
        <span>I-Beam</span>
      </div>
      <div class="sect-card" onclick="selectSect(this,'tube')">
        <svg viewBox="0 0 70 52" width="70" height="52">
          <rect x="7"  y="6"  width="56" height="40" fill="#78909c" stroke="#37474f" stroke-width="1.5"/>
          <rect x="15" y="14" width="40" height="24" fill="white"/>
        </svg>
        <span>Rect Tube</span>
      </div>
      <div class="sect-card" onclick="selectSect(this,'custom')" style="grid-column:1/-1">
        <svg viewBox="0 0 120 36" width="120" height="36">
          <path d="M14,6 L50,6 L58,18 L50,30 L14,30 L6,18 Z" fill="#78909c" stroke="#37474f" stroke-width="1.5"/>
          <line x1="4" y1="18" x2="70" y2="18" stroke="#37474f" stroke-width="1" stroke-dasharray="4,3"/>
          <text x="80" y="14" font-family="Courier New" font-size="11" font-weight="bold" fill="#37474f">I</text>
          <text x="80" y="27" font-family="Courier New" font-size="11" font-weight="bold" fill="#37474f">c</text>
        </svg>
        <span>Custom I &amp; c</span>
      </div>
    </div>

    <!-- ── Dimension diagrams (one shown at a time) ── -->
    <div id="diag-rect" class="sect-diag">
      <svg viewBox="0 0 255 118" xmlns="http://www.w3.org/2000/svg">
        <rect x="68" y="24" width="118" height="78" fill="#cfd8dc" stroke="#37474f" stroke-width="2"/>
        <line x1="68"  y1="12" x2="186" y2="12" stroke="#1565c0" stroke-width="1.3"/>
        <line x1="68"  y1="8"  x2="68"  y2="24" stroke="#888" stroke-width="0.8" stroke-dasharray="3,2"/>
        <line x1="186" y1="8"  x2="186" y2="24" stroke="#888" stroke-width="0.8" stroke-dasharray="3,2"/>
        <line x1="68"  y1="8"  x2="68"  y2="16" stroke="#1565c0" stroke-width="2"/>
        <line x1="186" y1="8"  x2="186" y2="16" stroke="#1565c0" stroke-width="2"/>
        <text x="127" y="10" text-anchor="middle" font-family="Courier New" font-size="13" font-weight="bold" fill="#1565c0">b</text>
        <line x1="202" y1="24"  x2="202" y2="102" stroke="#1565c0" stroke-width="1.3"/>
        <line x1="186" y1="24"  x2="206" y2="24"  stroke="#888" stroke-width="0.8" stroke-dasharray="3,2"/>
        <line x1="186" y1="102" x2="206" y2="102" stroke="#888" stroke-width="0.8" stroke-dasharray="3,2"/>
        <line x1="198" y1="24"  x2="206" y2="24"  stroke="#1565c0" stroke-width="2"/>
        <line x1="198" y1="102" x2="206" y2="102" stroke="#1565c0" stroke-width="2"/>
        <text x="213" y="67" text-anchor="start" font-family="Courier New" font-size="13" font-weight="bold" fill="#1565c0">h</text>
        <text x="127" y="114" text-anchor="middle" font-family="Courier New" font-size="9" fill="#666">I = bh³/12  ·  c = h/2</text>
      </svg>
    </div>
    <div id="diag-circ" class="sect-diag" style="display:none">
      <svg viewBox="0 0 200 118" xmlns="http://www.w3.org/2000/svg">
        <circle cx="100" cy="57" r="48" fill="#cfd8dc" stroke="#37474f" stroke-width="2"/>
        <line x1="52" y1="57" x2="148" y2="57" stroke="#37474f" stroke-width="1" stroke-dasharray="5,3"/>
        <line x1="52"  y1="76" x2="148" y2="76" stroke="#1565c0" stroke-width="1.3"/>
        <line x1="52"  y1="57" x2="52"  y2="79" stroke="#888" stroke-width="0.8" stroke-dasharray="3,2"/>
        <line x1="148" y1="57" x2="148" y2="79" stroke="#888" stroke-width="0.8" stroke-dasharray="3,2"/>
        <line x1="52"  y1="72" x2="52"  y2="80" stroke="#1565c0" stroke-width="2"/>
        <line x1="148" y1="72" x2="148" y2="80" stroke="#1565c0" stroke-width="2"/>
        <text x="100" y="94" text-anchor="middle" font-family="Courier New" font-size="13" font-weight="bold" fill="#1565c0">d</text>
        <text x="100" y="112" text-anchor="middle" font-family="Courier New" font-size="9" fill="#666">I = πd⁴/64  ·  c = d/2</text>
      </svg>
    </div>
    <div id="diag-ibeam" class="sect-diag" style="display:none">
      <svg viewBox="0 0 255 158" xmlns="http://www.w3.org/2000/svg">
        <rect x="55"  y="24"  width="126" height="12" fill="#cfd8dc" stroke="#37474f" stroke-width="1.5"/>
        <rect x="110" y="36"  width="16"  height="84" fill="#cfd8dc" stroke="#37474f" stroke-width="1.5"/>
        <rect x="55"  y="120" width="126" height="12" fill="#cfd8dc" stroke="#37474f" stroke-width="1.5"/>
        <line x1="55"  y1="12" x2="181" y2="12" stroke="#1565c0" stroke-width="1.3"/>
        <line x1="55"  y1="8"  x2="55"  y2="24" stroke="#888" stroke-width="0.8" stroke-dasharray="3,2"/>
        <line x1="181" y1="8"  x2="181" y2="24" stroke="#888" stroke-width="0.8" stroke-dasharray="3,2"/>
        <line x1="55"  y1="8"  x2="55"  y2="16" stroke="#1565c0" stroke-width="2"/>
        <line x1="181" y1="8"  x2="181" y2="16" stroke="#1565c0" stroke-width="2"/>
        <text x="118" y="10" text-anchor="middle" font-family="Courier New" font-size="12" font-weight="bold" fill="#1565c0">bf</text>
        <line x1="198" y1="24"  x2="198" y2="132" stroke="#1565c0" stroke-width="1.3"/>
        <line x1="181" y1="24"  x2="202" y2="24"  stroke="#888" stroke-width="0.8" stroke-dasharray="3,2"/>
        <line x1="181" y1="132" x2="202" y2="132" stroke="#888" stroke-width="0.8" stroke-dasharray="3,2"/>
        <line x1="194" y1="24"  x2="202" y2="24"  stroke="#1565c0" stroke-width="2"/>
        <line x1="194" y1="132" x2="202" y2="132" stroke="#1565c0" stroke-width="2"/>
        <text x="208" y="82" text-anchor="start" font-family="Courier New" font-size="13" font-weight="bold" fill="#1565c0">d</text>
        <line x1="190" y1="24"  x2="190" y2="36"  stroke="#1565c0" stroke-width="1.3"/>
        <line x1="181" y1="24"  x2="193" y2="24"  stroke="#888" stroke-width="0.8" stroke-dasharray="3,2"/>
        <line x1="181" y1="36"  x2="193" y2="36"  stroke="#888" stroke-width="0.8" stroke-dasharray="3,2"/>
        <line x1="186" y1="24"  x2="194" y2="24"  stroke="#1565c0" stroke-width="2"/>
        <line x1="186" y1="36"  x2="194" y2="36"  stroke="#1565c0" stroke-width="2"/>
        <text x="196" y="33" text-anchor="start" font-family="Courier New" font-size="11" font-weight="bold" fill="#1565c0">tf</text>
        <line x1="110" y1="90" x2="126" y2="90" stroke="#1565c0" stroke-width="1.3"/>
        <line x1="110" y1="86" x2="110" y2="94" stroke="#1565c0" stroke-width="2"/>
        <line x1="126" y1="86" x2="126" y2="94" stroke="#1565c0" stroke-width="2"/>
        <text x="118" y="108" text-anchor="middle" font-family="Courier New" font-size="11" font-weight="bold" fill="#1565c0">tw</text>
        <text x="118" y="150" text-anchor="middle" font-family="Courier New" font-size="9" fill="#666">I = bf·d³/12 − (bf−tw)·(d−2tf)³/12  ·  c = d/2</text>
      </svg>
    </div>
    <div id="diag-tube" class="sect-diag" style="display:none">
      <svg viewBox="0 0 255 118" xmlns="http://www.w3.org/2000/svg">
        <rect x="65"  y="16"  width="126" height="84" fill="#cfd8dc" stroke="#37474f" stroke-width="2"/>
        <rect x="78"  y="29"  width="100" height="58" fill="white"   stroke="#37474f" stroke-width="1.5"/>
        <line x1="65"  y1="5"  x2="191" y2="5"  stroke="#1565c0" stroke-width="1.3"/>
        <line x1="65"  y1="1"  x2="65"  y2="16" stroke="#888" stroke-width="0.8" stroke-dasharray="3,2"/>
        <line x1="191" y1="1"  x2="191" y2="16" stroke="#888" stroke-width="0.8" stroke-dasharray="3,2"/>
        <line x1="65"  y1="1"  x2="65"  y2="9"  stroke="#1565c0" stroke-width="2"/>
        <line x1="191" y1="1"  x2="191" y2="9"  stroke="#1565c0" stroke-width="2"/>
        <text x="128" y="4" text-anchor="middle" font-family="Courier New" font-size="13" font-weight="bold" fill="#1565c0">b</text>
        <line x1="206" y1="16"  x2="206" y2="100" stroke="#1565c0" stroke-width="1.3"/>
        <line x1="191" y1="16"  x2="210" y2="16"  stroke="#888" stroke-width="0.8" stroke-dasharray="3,2"/>
        <line x1="191" y1="100" x2="210" y2="100" stroke="#888" stroke-width="0.8" stroke-dasharray="3,2"/>
        <line x1="202" y1="16"  x2="210" y2="16"  stroke="#1565c0" stroke-width="2"/>
        <line x1="202" y1="100" x2="210" y2="100" stroke="#1565c0" stroke-width="2"/>
        <text x="217" y="62" text-anchor="start" font-family="Courier New" font-size="13" font-weight="bold" fill="#1565c0">h</text>
        <line x1="65"  y1="42" x2="78"  y2="42" stroke="#1565c0" stroke-width="1.3"/>
        <line x1="65"  y1="38" x2="65"  y2="46" stroke="#1565c0" stroke-width="2"/>
        <line x1="78"  y1="38" x2="78"  y2="46" stroke="#1565c0" stroke-width="2"/>
        <text x="71"  y="58" text-anchor="middle" font-family="Courier New" font-size="13" font-weight="bold" fill="#1565c0">t</text>
        <text x="128" y="113" text-anchor="middle" font-family="Courier New" font-size="9" fill="#666">I = bh³/12 − (b−2t)(h−2t)³/12  ·  c = h/2</text>
      </svg>
    </div>

    <!-- ── Input fields ── -->
    <div id="d-rect">
      <div class="irow"><label>Width  b</label><input type="number" id="b" value="0.05" step="any"><span class="unit">m</span></div>
      <div class="irow"><label>Height  h</label><input type="number" id="h" value="0.10" step="any"><span class="unit">m</span></div>
    </div>
    <div id="d-circ" style="display:none">
      <div class="irow"><label>Diameter  d</label><input type="number" id="circ-d" value="0.08" step="any"><span class="unit">m</span></div>
    </div>
    <div id="d-ibeam" style="display:none">
      <div class="irow"><label>Total Depth  d</label><input type="number" id="ib-d"  value="0.200" step="any"><span class="unit">m</span></div>
      <div class="irow"><label>Flange Width  bf</label><input type="number" id="ib-bf" value="0.100" step="any"><span class="unit">m</span></div>
      <div class="irow"><label>Flange Thick  tf</label><input type="number" id="ib-tf" value="0.010" step="any"><span class="unit">m</span></div>
      <div class="irow"><label>Web Thick  tw</label><input type="number" id="ib-tw" value="0.006" step="any"><span class="unit">m</span></div>
    </div>
    <div id="d-tube" style="display:none">
      <div class="irow"><label>Outer Width  b</label><input type="number" id="tb-b" value="0.100" step="any"><span class="unit">m</span></div>
      <div class="irow"><label>Outer Height  h</label><input type="number" id="tb-h" value="0.100" step="any"><span class="unit">m</span></div>
      <div class="irow"><label>Wall Thick  t</label><input type="number" id="tb-t" value="0.006" step="any"><span class="unit">m</span></div>
    </div>
    <div id="diag-custom" class="sect-diag" style="display:none">
      <svg viewBox="0 0 255 108" xmlns="http://www.w3.org/2000/svg">
        <path d="M50,16 L160,16 L178,54 L160,92 L50,92 L32,54 Z" fill="#cfd8dc" stroke="#37474f" stroke-width="2"/>
        <line x1="20" y1="54" x2="195" y2="54" stroke="#37474f" stroke-width="1" stroke-dasharray="6,4"/>
        <text x="18" y="50" font-family="Courier New" font-size="9" fill="#888">NA</text>
        <line x1="190" y1="16" x2="190" y2="54" stroke="#1565c0" stroke-width="1.3"/>
        <line x1="186" y1="16" x2="194" y2="16" stroke="#1565c0" stroke-width="2"/>
        <line x1="186" y1="54" x2="194" y2="54" stroke="#1565c0" stroke-width="2"/>
        <text x="197" y="38" font-family="Courier New" font-size="13" font-weight="bold" fill="#1565c0">c</text>
        <text x="105" y="60" text-anchor="middle" font-family="Courier New" font-size="16" font-weight="bold" fill="#1565c0">I</text>
        <text x="127" y="104" text-anchor="middle" font-family="Courier New" font-size="9" fill="#666">Enter I and c directly — any cross-section</text>
      </svg>
    </div>
    <div id="d-custom" style="display:none">
      <div class="irow"><label>Mom. of Inertia  I</label><input type="number" id="cust-I" value="4.167e-6" step="any"><span class="unit">m⁴</span></div>
      <div class="irow"><label>Neutral Axis  c</label><input type="number" id="cust-c" value="0.05" step="any"><span class="unit">m</span></div>
    </div>

    <div class="sec">DISTRIBUTED LOAD</div>
    <div class="dist-wrap">
      <div class="dist-hdr">
        <span>x&#8321; (m)</span><span>x&#8322; (m)</span>
        <span>w&#8321; (N/m)</span><span>w&#8322; (N/m)</span><span></span>
      </div>
      <div id="dist-rows"></div>
      <button class="dist-add" onclick="addSegment()">+ Add Segment</button>
      <div class="dist-note">w positive = downward &nbsp;·&nbsp; linear per segment &nbsp;·&nbsp; gaps = 0</div>
    </div>

    <div class="sec">MATERIAL</div>
    <div class="irow"><label>Elastic Mod  E</label><input type="number" id="E" value="200" step="any"><span class="unit">GPa</span></div>
    <div class="irow"><label>Yield Strength</label><input type="number" id="Sy" value="250" step="any"><span class="unit">MPa</span></div>

    <button id="calc-btn" onclick="calculate()">&#9658;&nbsp;&nbsp;CALCULATE</button>
    <button id="report-btn" onclick="openReportModal()">&#128196;&nbsp;&nbsp;GENERATE REPORT</button>

    <div class="sec">RESULTS</div>
    <div class="orow"><label>Pin Reaction  R&#8346;</label>    <span class="oval" id="r-Rp">—</span><span class="unit">N</span></div>
    <div class="orow"><label>Roller Reaction  R&#8322;</label> <span class="oval" id="r-Rr">—</span><span class="unit">N</span></div>
    <div class="orow"><label>Max Shear  V</label>              <span class="oval" id="r-V">—</span><span class="unit">N</span></div>
    <div class="orow"><label>Max Moment  M</label>             <span class="oval" id="r-M">—</span><span class="unit">N·m</span></div>
    <div class="orow"><label>M&#8321;&#8321;&#8321; location  x</label>        <span class="oval" id="r-Mx">—</span><span class="unit">m</span></div>
    <div class="orow"><label>Peak Stress  &sigma;</label>      <span class="oval" id="r-s">—</span><span class="unit">MPa</span></div>
    <div class="orow"><label>Max Deflection  &delta;</label>   <span class="oval" id="r-d">—</span><span class="unit">mm</span></div>
    <div class="orow"><label>Safety Factor</label>             <span class="oval" id="r-sf">—</span><span class="unit"></span></div>
    <div class="orow"><label>Moment of Inertia  I</label>      <span class="oval" id="r-I">—</span><span class="unit">m&#8308;</span></div>
    <div class="orow"><label>Neutral Axis  c</label>           <span class="oval" id="r-c">—</span><span class="unit">m</span></div>

  </div>

  <!-- ── RIGHT PANEL ─────────────────────────────────────────── -->
  <div id="right">
    <div class="cvwrap" id="wrap-schem"><canvas id="cv-schem"></canvas></div>
    <div class="cvwrap"><canvas id="cv-V"></canvas></div>
    <div class="cvwrap"><canvas id="cv-M"></canvas></div>
    <div class="cvwrap"><canvas id="cv-d"></canvas></div>
  </div>

</div>

<!-- ── FOOTER ──────────────────────────────────────────────────── -->
<div id="ftr">
  <div class="fcol">
    <h4>EQUATIONS</h4>
    <p>V(x) = R&#8346;&middot;H(x&minus;x&#8346;) + R&#8322;&middot;H(x&minus;x&#8322;) &minus; &Sigma;P<sub>i</sub>&middot;H(x&minus;a<sub>i</sub>) &minus; &int;<sub>0</sub><sup>x</sup> w(&xi;) d&xi;
       &nbsp;|&nbsp; M(x) = &int;<sub>0</sub><sup>x</sup> V(&xi;) d&xi;
       &nbsp;|&nbsp; &sigma;<sub>max</sub> = M<sub>max</sub>&middot;c / I
       &nbsp;|&nbsp; EI&delta;''(x) = M(x), &delta;(x&#8346;) = &delta;(x&#8322;) = 0</p>
  </div>
  <div class="fsep"></div>
  <div class="fcol">
    <h4>SECTION PROPERTIES</h4>
    <p>Rectangular: I = bh&sup3;/12, c = h/2 &nbsp;|&nbsp; Circular: I = &pi;d&#8308;/64, c = d/2</p>
  </div>
  <div class="fsep"></div>
  <div class="fcol">
    <h4>REFERENCES</h4>
    <p>Shigley's MED 10e, Table A-9 &nbsp;&middot;&nbsp;
       Beer &amp; Johnston, Mechanics of Materials 7e &nbsp;&middot;&nbsp;
       Timoshenko, Strength of Materials Pt.1</p>
  </div>
</div>

<!-- ── REPORT MODAL ──────────────────────────────────────────── -->
<div id="rpt-modal">
  <div id="rpt-box">
    <h3>&#9632; GENERATE LaTeX REPORT</h3>
    <div class="rpt-field">
      <label>BEAM ID &mdash; becomes filename (e.g. SSB-001)</label>
      <input type="text" id="rpt-beamid" placeholder="SSB-001" maxlength="60">
    </div>
    <div class="rpt-field">
      <label>PROJECT NAME</label>
      <input type="text" id="rpt-project" placeholder="e.g. Workshop Frame" maxlength="80">
    </div>
    <div class="rpt-field">
      <label>DATE</label>
      <input type="text" id="rpt-date" placeholder="YYYY-MM-DD" maxlength="20">
    </div>
    <div id="rpt-status"></div>
    <div id="rpt-btns">
      <button id="rpt-submit" onclick="submitReport()">&#9658; GENERATE PDF</button>
      <button id="rpt-cancel" onclick="closeReportModal()">Cancel</button>
    </div>
  </div>
</div>
"""

HTML += r"""
<script>
'use strict';

// ── Point load table ──────────────────────────────────────────────────────────
let _ptId = 0;
let _ptIds = [];

function addPointLoad(x='', P='') {
  const id = _ptId++;
  _ptIds.push(id);
  const row = document.createElement('div');
  row.className = 'pt-row';
  row.id = 'pt-' + id;
  row.innerHTML =
    `<input type="number" class="pt-inp" id="ptx-${id}" value="${x}" placeholder="x" step="any">` +
    `<input type="number" class="pt-inp" id="ptP-${id}" value="${P}" placeholder="0" step="any">` +
    `<button class="dist-rm" onclick="removePointLoad(${id})" title="Remove">&times;</button>`;
  document.getElementById('pt-rows').appendChild(row);
}

function removePointLoad(id) {
  const el = document.getElementById('pt-' + id);
  if (el) el.remove();
  _ptIds = _ptIds.filter(i => i !== id);
}

function getPointLoads() {
  const loads = [];
  for (const id of _ptIds) {
    const ex = document.getElementById('ptx-' + id);
    if (!ex) continue;
    const xv = ex.value.trim();
    const Pv = document.getElementById('ptP-' + id).value.trim();
    const a  = xv === '' ? null : parseFloat(xv);
    const Pval = Pv === '' ? 0 : parseFloat(Pv);
    if (a !== null && isFinite(a) && isFinite(Pval))
      loads.push({ a, P: Pval });
  }
  return loads;
}

// ── Section card selector ─────────────────────────────────────────────────────
let currentSect = 'rect';
const SECTS = ['rect','circ','ibeam','tube','custom'];

function selectSect(card, sect) {
  currentSect = sect;
  document.querySelectorAll('.sect-card').forEach(c => c.classList.remove('active'));
  card.classList.add('active');
  SECTS.forEach(s => {
    document.getElementById('d-'    + s).style.display = s === sect ? '' : 'none';
    document.getElementById('diag-' + s).style.display = s === sect ? '' : 'none';
  });
}

// ── Distributed load table ────────────────────────────────────────────────────
let _segId = 0;
let _segIds = [];

function addSegment(x1='', x2='', w1='', w2='') {
  const id = _segId++;
  _segIds.push(id);
  const row = document.createElement('div');
  row.className = 'dist-row';
  row.id = 'seg-' + id;
  row.innerHTML =
    `<input type="number" class="dist-inp" id="sx1-${id}" value="${x1}" placeholder="0" step="any">` +
    `<input type="number" class="dist-inp" id="sx2-${id}" value="${x2}" placeholder="L" step="any">` +
    `<input type="number" class="dist-inp" id="sw1-${id}" value="${w1}" placeholder="0" step="any">` +
    `<input type="number" class="dist-inp" id="sw2-${id}" value="${w2}" placeholder="0" step="any">` +
    `<button class="dist-rm" onclick="removeSegment(${id})" title="Remove">&times;</button>`;
  document.getElementById('dist-rows').appendChild(row);
}

function removeSegment(id) {
  const el = document.getElementById('seg-' + id);
  if (el) el.remove();
  _segIds = _segIds.filter(i => i !== id);
}

function getSegments() {
  const segs = [];
  for (const id of _segIds) {
    const e1 = document.getElementById('sx1-' + id);
    if (!e1) continue;
    const x1v = e1.value.trim();
    const x1 = x1v === '' ? 0 : parseFloat(x1v);
    const x2 = parseFloat(document.getElementById('sx2-' + id).value);
    const w1v = document.getElementById('sw1-' + id).value.trim();
    const w2v = document.getElementById('sw2-' + id).value.trim();
    const w1 = w1v === '' ? 0 : parseFloat(w1v);
    const w2 = w2v === '' ? 0 : parseFloat(w2v);
    if (isFinite(x1) && isFinite(x2) && isFinite(w1) && isFinite(w2) && x2 > x1)
      segs.push({ x1, x2, w1, w2 });
  }
  return segs;
}

function wAtX(xi, segs) {
  for (const s of segs) {
    if (xi >= s.x1 && xi <= s.x2) {
      const t = (s.x2 > s.x1) ? (xi - s.x1) / (s.x2 - s.x1) : 0;
      return s.w1 + t * (s.w2 - s.w1);
    }
  }
  return 0;
}

// ── Canvas sizing ─────────────────────────────────────────────────────────────
const CANVASES = ['cv-schem','cv-V','cv-M','cv-d'];

function sizeAll() {
  CANVASES.forEach(id => {
    const cv = document.getElementById(id);
    const wrap = cv.parentElement;
    const dpr = window.devicePixelRatio || 1;
    const w = wrap.clientWidth;
    const h = wrap.clientHeight;
    if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) {
      cv.width  = Math.round(w * dpr);
      cv.height = Math.round(h * dpr);
      cv.style.width  = w + 'px';
      cv.style.height = h + 'px';
    }
  });
}

// ── Last calculation cache ────────────────────────────────────────────────────
let cache = null;

function redrawAll() {
  sizeAll();
  if (cache) {
    drawSchematic(cache.L, cache.x_pin, cache.x_rol, cache.R_pin, cache.R_rol,
                  cache.ptLoads, cache.segs);
    drawPlot('cv-V', cache.x, cache.V,   '#1565c0',
             'Shear Force Diagram   V(x)', 'V  (N)', false);
    drawPlot('cv-M', cache.x, cache.M,   '#c0392b',
             'Bending Moment Diagram   M(x)', 'M  (N\u00b7m)', false);
    drawPlot('cv-d', cache.x, cache.dmm, '#27ae60',
             'Deflection   \u03b4(x)  [y-axis inverted \u2192 downward positive]',
             '\u03b4  (mm)', true);
  } else {
    drawSchematic(2.0, 0.0, 2.0, null, null, [], []);
    clearPlot('cv-V', 'Shear Force Diagram   V(x)');
    clearPlot('cv-M', 'Bending Moment Diagram   M(x)');
    clearPlot('cv-d', 'Deflection   \u03b4(x)');
  }
}

// ── Calculate ─────────────────────────────────────────────────────────────────
function calculate() {
  const L     = parseFloat(document.getElementById('L').value);
  const x_pin = parseFloat(document.getElementById('x-pin').value);
  const x_rol = parseFloat(document.getElementById('x-rol').value);
  const E     = parseFloat(document.getElementById('E').value)  * 1e9;
  const Sy    = parseFloat(document.getElementById('Sy').value) * 1e6;

  if (!(L > 0))                                    { alert('Length L must be > 0.'); return; }
  if (!isFinite(x_pin)||x_pin < 0||x_pin > L)     { alert('Pin location must be between 0 and L.'); return; }
  if (!isFinite(x_rol) ||x_rol < 0||x_rol  > L)   { alert('Roller location must be between 0 and L.'); return; }
  if (Math.abs(x_pin - x_rol) < 1e-9 * L)         { alert('Pin and roller must be at different locations.'); return; }
  if (!(E > 0))                                    { alert('Elastic modulus E must be > 0.'); return; }

  const ptLoads = getPointLoads().filter(pl => pl.a >= 0 && pl.a <= L);

  let I, c;
  if (currentSect === 'rect') {
    const b = parseFloat(document.getElementById('b').value);
    const h = parseFloat(document.getElementById('h').value);
    if (!(b > 0 && h > 0)) { alert('Rectangular: b and h must be > 0.'); return; }
    I = b * Math.pow(h, 3) / 12;  c = h / 2;
  } else if (currentSect === 'circ') {
    const dia = parseFloat(document.getElementById('circ-d').value);
    if (!(dia > 0)) { alert('Circular: diameter d must be > 0.'); return; }
    I = Math.PI * Math.pow(dia, 4) / 64;  c = dia / 2;
  } else if (currentSect === 'ibeam') {
    const depth = parseFloat(document.getElementById('ib-d').value);
    const bf    = parseFloat(document.getElementById('ib-bf').value);
    const tf    = parseFloat(document.getElementById('ib-tf').value);
    const tw    = parseFloat(document.getElementById('ib-tw').value);
    if (!(depth > 0 && bf > 0 && tf > 0 && tw > 0)) { alert('I-Beam: all dimensions must be > 0.'); return; }
    const hw = depth - 2 * tf;
    if (!(hw > 0)) { alert('I-Beam: web height (d - 2*tf) must be > 0.'); return; }
    if (!(tw < bf)) { alert('I-Beam: tw must be less than bf.'); return; }
    I = (bf * Math.pow(depth,3)/12) - ((bf-tw) * Math.pow(hw,3)/12);  c = depth/2;
  } else if (currentSect === 'tube') {
    const b = parseFloat(document.getElementById('tb-b').value);
    const h = parseFloat(document.getElementById('tb-h').value);
    const t = parseFloat(document.getElementById('tb-t').value);
    if (!(b > 0 && h > 0 && t > 0)) { alert('Rect Tube: b, h, and t must be > 0.'); return; }
    if (!(2*t < b && 2*t < h)) { alert('Rect Tube: wall thickness t is too large.'); return; }
    I = (b*Math.pow(h,3)/12) - ((b-2*t)*Math.pow(h-2*t,3)/12);  c = h/2;
  } else {
    I = parseFloat(document.getElementById('cust-I').value);
    c = parseFloat(document.getElementById('cust-c').value);
    if (!(I > 0)) { alert('Custom: I must be > 0.'); return; }
    if (!(c > 0)) { alert('Custom: c must be > 0.'); return; }
  }

  // ── Sample grid ────────────────────────────────────────────────────────────
  const N  = 400;
  const x  = Array.from({length: N}, (_, i) => (i / (N - 1)) * L);
  const segs = getSegments();
  const wArr = x.map(xi => wAtX(xi, segs));

  // ── Reactions: moment equilibrium about pin ────────────────────────────────
  let totalLoad = 0, momentAboutPin = 0;
  for (const pl of ptLoads) {
    totalLoad      += pl.P;
    momentAboutPin += pl.P * (pl.a - x_pin);
  }
  for (let i = 0; i < N - 1; i++) {
    const dx    = x[i+1] - x[i];
    const w_avg = 0.5 * (wArr[i] + wArr[i+1]);
    const x_avg = 0.5 * (x[i]   + x[i+1]);
    totalLoad      += w_avg * dx;
    momentAboutPin += w_avg * dx * (x_avg - x_pin);
  }
  const R_rol = momentAboutPin / (x_rol - x_pin);
  const R_pin = totalLoad - R_rol;

  // ── Cumulative distributed load W[i] = integral_0^x[i] w dxi ─────────────
  const W = new Array(N).fill(0);
  for (let i = 1; i < N; i++)
    W[i] = W[i-1] + 0.5*(wArr[i-1]+wArr[i])*(x[i]-x[i-1]);

  // ── Shear V(x) left-to-right ──────────────────────────────────────────────
  const V = x.map((xi, i) => {
    let v = 0;
    if (xi >= x_pin) v += R_pin;
    if (xi >= x_rol) v += R_rol;
    v -= ptLoads.reduce((s, pl) => pl.a <= xi ? s + pl.P : s, 0);
    v -= W[i];
    return v;
  });

  // ── Moment M(x) = integral_0^x V dxi (M[0] = 0, free end) ────────────────
  const M = new Array(N).fill(0);
  for (let k = 1; k < N; k++)
    M[k] = M[k-1] + 0.5*(V[k-1]+V[k])*(x[k]-x[k-1]);

  // ── Deflection: EI*delta(x) = F(x) + C1*x + C2 ───────────────────────────
  // F(x) = integral_0^x (x-xi)*M(xi) dxi = x*CumM - CumxM
  const CumM  = new Array(N).fill(0);
  const CumxM = new Array(N).fill(0);
  for (let k = 1; k < N; k++) {
    const dx = x[k]-x[k-1];
    CumM[k]  = CumM[k-1]  + 0.5*(M[k-1]        + M[k])        * dx;
    CumxM[k] = CumxM[k-1] + 0.5*(M[k-1]*x[k-1] + M[k]*x[k])  * dx;
  }
  const F = x.map((xi, k) => xi*CumM[k] - CumxM[k]);

  function interpAt(arr, pos) {
    if (pos <= x[0])   return arr[0];
    if (pos >= x[N-1]) return arr[N-1];
    const idx = x.findIndex(xi => xi >= pos);
    const t = (pos - x[idx-1]) / (x[idx] - x[idx-1]);
    return arr[idx-1] + t*(arr[idx]-arr[idx-1]);
  }
  const F_pin = interpAt(F, x_pin);
  const F_rol = interpAt(F, x_rol);
  const C1 = -(F_rol - F_pin) / (x_rol - x_pin);
  const C2 = -F_pin - C1 * x_pin;
  const dmm = x.map((xi, k) => (F[k] + C1*xi + C2) / E / I * 1000);

  // ── Peak values ────────────────────────────────────────────────────────────
  const V_max = Math.max(...V.map(Math.abs));
  let M_max = 0, x_Mmax = 0;
  M.forEach((mv, k) => { if (Math.abs(mv) > M_max) { M_max = Math.abs(mv); x_Mmax = x[k]; } });
  const sig_max = M_max * c / I;
  const d_max   = Math.max(...dmm.map(v => Math.abs(v)));
  const SF      = sig_max !== 0 ? Sy / sig_max : Infinity;

  // ── Update outputs ─────────────────────────────────────────────────────────
  function f(v, dec) {
    if (!isFinite(v)) return '\u221e';
    return v.toLocaleString('en-US',{minimumFractionDigits:dec,maximumFractionDigits:dec});
  }
  document.getElementById('r-Rp').textContent = f(R_pin, 2);
  document.getElementById('r-Rr').textContent = f(R_rol, 2);
  document.getElementById('r-V' ).textContent = f(V_max, 2);
  document.getElementById('r-M' ).textContent = f(M_max, 2);
  document.getElementById('r-Mx').textContent = f(x_Mmax, 4);
  document.getElementById('r-s' ).textContent = f(sig_max/1e6, 4);
  document.getElementById('r-d' ).textContent = f(d_max, 4);
  document.getElementById('r-sf').textContent = f(SF, 3);
  document.getElementById('r-I' ).textContent = I.toExponential(4);
  document.getElementById('r-c' ).textContent = f(c, 5);

  cache = { L, x_pin, x_rol, ptLoads, segs, x, V, M, dmm,
            R_pin, R_rol, V_max, M_max, x_Mmax,
            I, c, sig_max_Pa: sig_max, d_max_mm: d_max, SF };
  redrawAll();
}

// ── Schematic ─────────────────────────────────────────────────────────────────
function drawSchematic(L, x_pin, x_rol, R_pin, R_rol, ptLoads, segs) {
  const cv  = document.getElementById('cv-schem');
  const ctx = cv.getContext('2d');
  const W = cv.width, H = cv.height;
  const dpr = window.devicePixelRatio || 1;
  ctx.clearRect(0,0,W,H);
  ctx.fillStyle='#ffffff'; ctx.fillRect(0,0,W,H);
  if (W<20||H<20) return;
  ctx.save(); ctx.scale(dpr,dpr);
  const w=W/dpr, h=H/dpr;

  const beamY    = h * 0.45;
  const beamHalf = Math.min(h*0.07, 14);
  const bx0      = w * 0.10;
  const bx1      = w * 0.90;
  const bLen     = bx1 - bx0;
  const toCanX   = xi => bx0 + (xi/L)*bLen;
  const triH     = Math.min(h*0.13, 26);
  const triW     = Math.min(h*0.085, 17);

  // Title
  ctx.fillStyle='#111';
  ctx.font=`bold ${Math.round(h*0.075)}px 'Courier New'`;
  ctx.textAlign='center';
  ctx.fillText('Simply Supported Beam  \u00b7  x = 0 at Left End', w/2, h*0.08);

  // Beam body
  ctx.fillStyle='#78909c';
  ctx.fillRect(bx0, beamY-beamHalf, bLen, beamHalf*2);
  ctx.strokeStyle='#37474f'; ctx.lineWidth=1.5;
  ctx.strokeRect(bx0, beamY-beamHalf, bLen, beamHalf*2);

  // Neutral axis dash
  ctx.strokeStyle='#37474f'; ctx.lineWidth=0.8;
  ctx.setLineDash([8,5]);
  ctx.beginPath(); ctx.moveTo(bx0,beamY); ctx.lineTo(bx1,beamY); ctx.stroke();
  ctx.setLineDash([]);

  // ── Support drawing helpers ───────────────────────────────────────────────
  function drawPinSymbol(sx) {
    const apexY = beamY + beamHalf;
    const baseY = apexY + triH;
    ctx.beginPath(); ctx.moveTo(sx,apexY); ctx.lineTo(sx-triW,baseY); ctx.lineTo(sx+triW,baseY); ctx.closePath();
    ctx.fillStyle='#90a4ae'; ctx.fill();
    ctx.strokeStyle='#37474f'; ctx.lineWidth=1.5; ctx.stroke();
    ctx.beginPath(); ctx.arc(sx,apexY,4,0,2*Math.PI);
    ctx.fillStyle='#37474f'; ctx.fill();
    ctx.strokeStyle='#37474f'; ctx.lineWidth=1.5;
    ctx.beginPath(); ctx.moveTo(sx-triW-6,baseY); ctx.lineTo(sx+triW+6,baseY); ctx.stroke();
    ctx.lineWidth=1.0;
    for (let i=0; i<=7; i++) {
      const hx = sx-triW-3 + i*(triW*2+6)/7;
      ctx.beginPath(); ctx.moveTo(hx,baseY); ctx.lineTo(hx-7,baseY+9); ctx.stroke();
    }
  }

  function drawRollerSymbol(sx) {
    const apexY  = beamY + beamHalf;
    const baseY  = apexY + triH;
    const cr     = Math.min(4, triW*0.28);
    const circY  = baseY + cr + 1;
    const groundY = circY + cr + 2;
    ctx.beginPath(); ctx.moveTo(sx,apexY); ctx.lineTo(sx-triW,baseY); ctx.lineTo(sx+triW,baseY); ctx.closePath();
    ctx.fillStyle='#90a4ae'; ctx.fill();
    ctx.strokeStyle='#37474f'; ctx.lineWidth=1.5; ctx.stroke();
    for (let ci=-1; ci<=1; ci++) {
      ctx.beginPath(); ctx.arc(sx+ci*(triW*0.55), circY, cr, 0, 2*Math.PI);
      ctx.fillStyle='#fff'; ctx.fill();
      ctx.strokeStyle='#37474f'; ctx.lineWidth=1; ctx.stroke();
    }
    ctx.strokeStyle='#37474f'; ctx.lineWidth=1.5;
    ctx.beginPath(); ctx.moveTo(sx-triW-6,groundY); ctx.lineTo(sx+triW+6,groundY); ctx.stroke();
  }

  const pinCanX = (x_pin != null) ? toCanX(x_pin) : bx0;
  const rolCanX = (x_rol != null) ? toCanX(x_rol) : bx1;

  drawPinSymbol(pinCanX);
  drawRollerSymbol(rolCanX);

  // Reaction labels below support symbols
  const fmtR = v => v==null ? '\u2014' : (Math.abs(v)>=1000 ? (v/1000).toFixed(2)+'k' : v.toFixed(1));
  const labelY = beamY + beamHalf + triH + h*0.085;
  ctx.font=`${Math.round(h*0.052)}px 'Courier New'`;
  ctx.fillStyle='#27ae60'; ctx.textAlign='center';
  ctx.fillText('PIN',    pinCanX, labelY);
  ctx.fillText('Rp='+fmtR(R_pin)+'N', pinCanX, labelY + h*0.060);
  ctx.fillText('ROLLER', rolCanX, labelY);
  ctx.fillText('Rr='+fmtR(R_rol)+'N', rolCanX, labelY + h*0.060);

  // Support x-location labels (above beam)
  ctx.fillStyle='#888'; ctx.font=`${Math.round(h*0.048)}px 'Courier New'`;
  const xLabelY = beamY - beamHalf - h*0.04;
  if (x_pin != null) ctx.fillText('x\u2346='+x_pin.toFixed(2)+'m', pinCanX, xLabelY);
  if (x_rol != null) ctx.fillText('xr='+x_rol.toFixed(2)+'m', rolCanX, xLabelY);

  // ── Point load arrows ─────────────────────────────────────────────────────
  if (ptLoads && ptLoads.length > 0) {
    const arrowTipY = beamY - beamHalf;
    const arrowTopY = beamY - h*0.30;
    const subs='\u2080\u2081\u2082\u2083\u2084\u2085\u2086\u2087\u2088\u2089';
    const subN = n => String(n).split('').map(d=>subs[+d]).join('');
    ctx.strokeStyle='#c0392b'; ctx.fillStyle='#c0392b';
    ptLoads.forEach((pl,idx) => {
      const ax = toCanX(pl.a);
      ctx.lineWidth=2.5;
      ctx.beginPath(); ctx.moveTo(ax,arrowTopY); ctx.lineTo(ax,arrowTipY-10); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(ax,arrowTipY); ctx.lineTo(ax-8,arrowTipY-16); ctx.lineTo(ax+8,arrowTipY-16); ctx.closePath(); ctx.fill();
      ctx.font=`bold ${Math.round(h*0.052)}px 'Courier New'`;
      ctx.textAlign='center';
      ctx.fillText(`P${subN(idx+1)}=${fmt(pl.P,0)}N`, ax, arrowTopY-4);
    });
  }

  // ── Distributed load profile ──────────────────────────────────────────────
  if (segs && segs.length > 0) {
    const NS=120;
    const pts=Array.from({length:NS},(_,i)=>{const xi=(i/(NS-1))*L; return{xi,wv:wAtX(xi,segs)};});
    const wMax=Math.max(...pts.map(p=>Math.abs(p.wv)));
    if (wMax>0) {
      const maxH=h*0.20; const C_W='#e65100';
      const canX=xi=>toCanX(xi);
      const canY=wv=>beamY-beamHalf-(wv/wMax)*maxH;
      ctx.beginPath(); ctx.moveTo(canX(pts[0].xi),beamY-beamHalf);
      pts.forEach(p=>ctx.lineTo(canX(p.xi),canY(p.wv)));
      ctx.lineTo(canX(pts[NS-1].xi),beamY-beamHalf); ctx.closePath();
      ctx.fillStyle='rgba(230,81,0,0.12)'; ctx.fill();
      ctx.beginPath(); pts.forEach((p,i)=>i===0?ctx.moveTo(canX(p.xi),canY(p.wv)):ctx.lineTo(canX(p.xi),canY(p.wv)));
      ctx.strokeStyle=C_W; ctx.lineWidth=1.8; ctx.stroke();
      for (let i=0; i<=10; i++) {
        const xi=(i/10)*L; const wv=wAtX(xi,segs);
        if (Math.abs(wv)<0.02*wMax) continue;
        const cx=canX(xi); const tipY=beamY-beamHalf; const baseY2=canY(wv);
        ctx.strokeStyle=C_W; ctx.lineWidth=1.5;
        ctx.beginPath(); ctx.moveTo(cx,baseY2); ctx.lineTo(cx,tipY-7); ctx.stroke();
        ctx.fillStyle=C_W;
        ctx.beginPath(); ctx.moveTo(cx,tipY); ctx.lineTo(cx-5,tipY-11); ctx.lineTo(cx+5,tipY-11); ctx.closePath(); ctx.fill();
      }
      ctx.fillStyle=C_W; ctx.font=`bold ${Math.round(h*0.058)}px 'Courier New'`; ctx.textAlign='left';
      ctx.fillText('w(x)', bx0+5, beamY-beamHalf-maxH*0.55);
    }
  }

  // ── Dimension line ─────────────────────────────────────────────────────────
  const dimY = beamY + beamHalf + triH + h*0.20;
  ctx.strokeStyle='#666'; ctx.lineWidth=1;
  ctx.beginPath(); ctx.moveTo(bx0,dimY); ctx.lineTo(bx1,dimY); ctx.stroke();
  [[bx0,1],[bx1,-1]].forEach(([ex,dir])=>{
    ctx.beginPath(); ctx.moveTo(ex,dimY-5); ctx.lineTo(ex,dimY+5); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(ex,dimY); ctx.lineTo(ex+dir*11,dimY-5); ctx.lineTo(ex+dir*11,dimY+5);
    ctx.closePath(); ctx.fillStyle='#666'; ctx.fill();
  });
  ctx.fillStyle='#555'; ctx.font=`${Math.round(h*0.065)}px 'Courier New'`; ctx.textAlign='center';
  ctx.fillText('L', (bx0+bx1)/2, dimY+h*0.070);

  // x=0 / x=L endpoint labels
  ctx.fillStyle='#888'; ctx.font=`${Math.round(h*0.048)}px 'Courier New'`;
  ctx.textAlign='left';  ctx.fillText('x=0', bx0,  beamY-beamHalf-h*0.085);
  ctx.textAlign='right'; ctx.fillText('x=L', bx1,  beamY-beamHalf-h*0.085);

  ctx.restore();
}

// ── Generic data plot ─────────────────────────────────────────────────────────
function clearPlot(id, title) {
  const cv=document.getElementById(id); const ctx=cv.getContext('2d');
  const W=cv.width, H=cv.height; const dpr=window.devicePixelRatio||1;
  ctx.clearRect(0,0,W,H); ctx.fillStyle='#fff'; ctx.fillRect(0,0,W,H);
  ctx.save(); ctx.scale(dpr,dpr); const w=W/dpr, h=H/dpr;
  ctx.fillStyle='#111'; ctx.font=`bold 13px 'Courier New'`; ctx.textAlign='center';
  ctx.fillText(title, w/2, 18); ctx.restore();
}

function drawPlot(id, xArr, yArr, color, title, yLabel, invertY) {
  const cv=document.getElementById(id); const ctx=cv.getContext('2d');
  const W=cv.width, H=cv.height; if(W<10||H<10) return;
  const dpr=window.devicePixelRatio||1;
  ctx.clearRect(0,0,W,H); ctx.fillStyle='#fff'; ctx.fillRect(0,0,W,H);
  ctx.save(); ctx.scale(dpr,dpr); const w=W/dpr, h=H/dpr;
  const pad={t:28,r:18,b:38,l:70};
  const pw=w-pad.l-pad.r, ph=h-pad.t-pad.b;
  if(pw<10||ph<10){ctx.restore();return;}
  const xMin=xArr[0], xMax=xArr[xArr.length-1];
  let yLo=Math.min(0,...yArr), yHi=Math.max(0,...yArr);
  const ySpan0=yHi-yLo||1; yLo-=ySpan0*0.10; yHi+=ySpan0*0.10; const ySpan=yHi-yLo;
  const px=xi=>pad.l+(xi-xMin)/(xMax-xMin)*pw;
  const py=yi=>invertY?pad.t+(yi-yLo)/ySpan*ph:pad.t+ph-(yi-yLo)/ySpan*ph;
  ctx.fillStyle='#f8f8f8'; ctx.fillRect(pad.l,pad.t,pw,ph);
  ctx.strokeStyle='#e0e0e0'; ctx.lineWidth=0.8;
  for(let i=0;i<=4;i++){const yp=pad.t+i*ph/4; ctx.beginPath();ctx.moveTo(pad.l,yp);ctx.lineTo(pad.l+pw,yp);ctx.stroke();}
  for(let i=0;i<=6;i++){const xp=pad.l+i*pw/6; ctx.beginPath();ctx.moveTo(xp,pad.t);ctx.lineTo(xp,pad.t+ph);ctx.stroke();}
  const zy=py(0); ctx.strokeStyle='#bbb'; ctx.lineWidth=1;
  ctx.beginPath();ctx.moveTo(pad.l,zy);ctx.lineTo(pad.l+pw,zy);ctx.stroke();
  const r=parseInt(color.slice(1,3),16), g=parseInt(color.slice(3,5),16), b=parseInt(color.slice(5,7),16);
  ctx.beginPath(); ctx.moveTo(px(xArr[0]),py(0));
  xArr.forEach((xi,i)=>ctx.lineTo(px(xi),py(yArr[i])));
  ctx.lineTo(px(xArr[xArr.length-1]),py(0)); ctx.closePath();
  ctx.fillStyle=`rgba(${r},${g},${b},0.14)`; ctx.fill();
  ctx.beginPath(); ctx.moveTo(px(xArr[0]),py(yArr[0]));
  xArr.forEach((xi,i)=>ctx.lineTo(px(xi),py(yArr[i])));
  ctx.strokeStyle=color; ctx.lineWidth=2; ctx.stroke();
  ctx.beginPath();
  ctx.moveTo(px(xArr[0]),py(0)); ctx.lineTo(px(xArr[0]),py(yArr[0]));
  ctx.moveTo(px(xArr[xArr.length-1]),py(yArr[xArr.length-1])); ctx.lineTo(px(xArr[xArr.length-1]),py(0));
  ctx.strokeStyle=color; ctx.lineWidth=2; ctx.stroke();
  ctx.strokeStyle='#aaa'; ctx.lineWidth=1; ctx.strokeRect(pad.l,pad.t,pw,ph);
  ctx.fillStyle='#444'; ctx.font=`12px 'Courier New'`; ctx.textAlign='right';
  for(let i=0;i<=4;i++){
    const yVal=invertY?yLo+i*ySpan/4:yLo+(4-i)*ySpan/4;
    ctx.fillText(tickFmt(yVal),pad.l-4,pad.t+i*ph/4+4);
  }
  ctx.textAlign='center';
  for(let i=0;i<=6;i++){const xVal=xMin+i*(xMax-xMin)/6; ctx.fillText(tickFmt(xVal),pad.l+i*pw/6,pad.t+ph+16);}
  ctx.fillStyle='#555'; ctx.font=`12px 'Courier New'`; ctx.textAlign='center';
  ctx.fillText('x  (m)',pad.l+pw/2,h-4);
  ctx.save(); ctx.translate(14,pad.t+ph/2); ctx.rotate(-Math.PI/2); ctx.fillText(yLabel,0,0); ctx.restore();
  ctx.fillStyle='#111'; ctx.font=`bold 13px 'Courier New'`; ctx.textAlign='center';
  ctx.fillText(title,pad.l+pw/2,18);
  ctx.restore();
}

// ── Tick formatter ────────────────────────────────────────────────────────────
function tickFmt(v) {
  if(v===0) return '0';
  const a=Math.abs(v);
  if(a>=1e6) return (v/1e6).toFixed(1)+'M';
  if(a>=1e3) return (v/1e3).toFixed(1)+'k';
  if(a>=10)  return v.toFixed(0);
  if(a>=1)   return v.toFixed(1);
  if(a>=0.01)return v.toFixed(3);
  return v.toExponential(1);
}
function fmt(v,dec){return v.toLocaleString('en-US',{minimumFractionDigits:dec,maximumFractionDigits:dec});}

// ── Report modal ──────────────────────────────────────────────────────────────
function openReportModal() {
  if(!cache){alert('Please run Calculate first.');return;}
  document.getElementById('rpt-date').value=new Date().toISOString().slice(0,10);
  document.getElementById('rpt-status').textContent='';
  document.getElementById('rpt-status').style.color='#555';
  document.getElementById('rpt-submit').disabled=false;
  document.getElementById('rpt-modal').style.display='flex';
  document.getElementById('rpt-beamid').focus();
}
function closeReportModal(){document.getElementById('rpt-modal').style.display='none';}

function submitReport() {
  const beamId=document.getElementById('rpt-beamid').value.trim();
  const project=document.getElementById('rpt-project').value.trim();
  const date=document.getElementById('rpt-date').value.trim();
  if(!beamId){alert('Beam ID is required.');return;}
  let sectParams={};
  if(currentSect==='rect')        sectParams={b:parseFloat(document.getElementById('b').value),h:parseFloat(document.getElementById('h').value)};
  else if(currentSect==='circ')   sectParams={d:parseFloat(document.getElementById('circ-d').value)};
  else if(currentSect==='ibeam')  sectParams={d:parseFloat(document.getElementById('ib-d').value),bf:parseFloat(document.getElementById('ib-bf').value),tf:parseFloat(document.getElementById('ib-tf').value),tw:parseFloat(document.getElementById('ib-tw').value)};
  else if(currentSect==='tube')   sectParams={b:parseFloat(document.getElementById('tb-b').value),h:parseFloat(document.getElementById('tb-h').value),t:parseFloat(document.getElementById('tb-t').value)};
  else                            sectParams={I:parseFloat(document.getElementById('cust-I').value),c:parseFloat(document.getElementById('cust-c').value)};

  const payload={
    beam_id:beamId, project:project||'N/A', date:date||new Date().toISOString().slice(0,10),
    inputs:{L:parseFloat(document.getElementById('L').value),x_pin:parseFloat(document.getElementById('x-pin').value),x_rol:parseFloat(document.getElementById('x-rol').value),E_GPa:parseFloat(document.getElementById('E').value),Sy_MPa:parseFloat(document.getElementById('Sy').value),sect_type:currentSect,sect_params:sectParams,point_loads:getPointLoads(),dist_segs:getSegments()},
    results:{I:cache.I,c:cache.c,R_pin:cache.R_pin,R_rol:cache.R_rol,V_max:cache.V_max,M_max:cache.M_max,x_Mmax:cache.x_Mmax,sig_max_Pa:cache.sig_max_Pa,d_max_mm:cache.d_max_mm,SF:cache.SF}
  };
  const status=document.getElementById('rpt-status');
  status.style.color='#555'; status.textContent='Generating\u2026';
  document.getElementById('rpt-submit').disabled=true;
  fetch('/report',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)})
  .then(r=>r.json())
  .then(data=>{
    document.getElementById('rpt-submit').disabled=false;
    if(data.ok){status.style.color='#27ae60';status.textContent='Saved: '+data.path;}
    else{status.style.color='#c0392b';status.textContent='Error: '+data.error;}
  })
  .catch(err=>{document.getElementById('rpt-submit').disabled=false;status.style.color='#c0392b';status.textContent='Request failed: '+err;});
}

// ── Resize + Init ─────────────────────────────────────────────────────────────
window.addEventListener('resize', redrawAll);
window.addEventListener('load', () => { addPointLoad(1.0, 1000); redrawAll(); });
</script>
</body>
</html>
"""

# ── LaTeX report generation ───────────────────────────────────────────────────

def _tex_escape(s):
    for old, new in [('\\', r'\textbackslash{}'), ('&', r'\&'), ('%', r'\%'),
                     ('$', r'\$'), ('#', r'\#'), ('{', r'\{'), ('}', r'\}'),
                     ('~', r'\textasciitilde{}'), ('^', r'\textasciicircum{}'),
                     ('_', r'\_')]:
        s = s.replace(old, new)
    return s


def _sci(v):
    if v == 0:
        return '0'
    exp = int(math.floor(math.log10(abs(v))))
    mant = v / (10 ** exp)
    return f'{mant:.4f} \\times 10^{{{exp}}}'


def build_latex(data):
    beam_id = _tex_escape(data['beam_id'])
    project = _tex_escape(data['project'])
    date    = _tex_escape(data['date'])

    inp     = data['inputs']
    res     = data['results']

    L       = inp['L']
    x_pin   = inp['x_pin']
    x_rol   = inp['x_rol']
    E_GPa   = inp['E_GPa']
    Sy_MPa  = inp['Sy_MPa']
    sect    = inp['sect_type']
    sp      = inp['sect_params']
    ptloads = inp['point_loads']
    segs    = inp['dist_segs']

    I       = res['I']
    c       = res['c']
    R_pin   = res['R_pin']
    R_rol   = res['R_rol']
    V_max   = res['V_max']
    M_max   = res['M_max']
    x_Mmax  = res['x_Mmax']
    sig_MPa = res['sig_max_Pa'] / 1e6
    d_mm    = res['d_max_mm']
    SF      = res['SF']
    EI      = E_GPa * 1e9 * I

    # ── Section 1: Given data ─────────────────────────────────────────────────
    inputs_rows = (
        f"    $L$ & Beam length & {L:.4f} & m \\\\\n"
        f"    $x_p$ & Pin location & {x_pin:.4f} & m \\\\\n"
        f"    $x_r$ & Roller location & {x_rol:.4f} & m \\\\\n"
        f"    $E$ & Elastic modulus & {E_GPa:.1f} & GPa \\\\\n"
        f"    $S_y$ & Yield strength & {Sy_MPa:.1f} & MPa \\\\\n"
    )
    if sect == 'rect':
        inputs_rows += (f"    $b$ & Section width & {sp['b']:.4f} & m \\\\\n"
                        f"    $h$ & Section height & {sp['h']:.4f} & m \\\\\n")
    elif sect == 'circ':
        inputs_rows += f"    $d$ & Diameter & {sp['d']:.4f} & m \\\\\n"
    elif sect == 'ibeam':
        inputs_rows += (f"    $d$ & Total depth & {sp['d']:.4f} & m \\\\\n"
                        f"    $b_f$ & Flange width & {sp['bf']:.4f} & m \\\\\n"
                        f"    $t_f$ & Flange thickness & {sp['tf']:.4f} & m \\\\\n"
                        f"    $t_w$ & Web thickness & {sp['tw']:.4f} & m \\\\\n")
    elif sect == 'tube':
        inputs_rows += (f"    $b$ & Outer width & {sp['b']:.4f} & m \\\\\n"
                        f"    $h$ & Outer height & {sp['h']:.4f} & m \\\\\n"
                        f"    $t$ & Wall thickness & {sp['t']:.4f} & m \\\\\n")
    else:
        inputs_rows += (f"    $I$ & Moment of inertia & ${_sci(sp['I'])}$ & m$^4$ \\\\\n"
                        f"    $c$ & Neutral axis dist. & {sp['c']:.5f} & m \\\\\n")

    for i, pl in enumerate(ptloads):
        inputs_rows += (f"    $P_{{{i+1}}}$ & Point load {i+1} & {pl['P']:.2f} & N \\\\\n"
                        f"    $a_{{{i+1}}}$ & Load location {i+1} & {pl['a']:.3f} & m \\\\\n")
    for j, sg in enumerate(segs):
        inputs_rows += (f"    $w_{{{j+1}}}$ & Dist.\\ load seg.\\ {j+1} "
                        f"& $w_1={sg['w1']:.1f}$, $w_2={sg['w2']:.1f}$,"
                        f" $x=[{sg['x1']:.3f},{sg['x2']:.3f}]$\\,m & N/m \\\\\n")

    # ── Section 2: Section properties ─────────────────────────────────────────
    if sect == 'rect':
        b_r, h_r = sp['b'], sp['h']
        sect_name = 'Rectangular'
        sect_dims = f"width $b = {b_r:.4f}$\\,m, height $h = {h_r:.4f}$\\,m"
        sect_props = (
            r"\begin{align*}" + "\n"
            rf"  I &= \frac{{bh^3}}{{12}} = \frac{{({b_r:.4f})({h_r:.4f})^3}}{{12}}"
            rf" = {_sci(I)}\,\text{{m}}^4 \\" + "\n"
            rf"  c &= \frac{{h}}{{2}} = \frac{{{h_r:.4f}}}{{2}} = {c:.5f}\,\text{{m}}"
            + "\n" + r"\end{align*}"
        )
    elif sect == 'circ':
        d_c = sp['d']
        sect_name = 'Circular'
        sect_dims = f"diameter $d = {d_c:.4f}$\\,m"
        sect_props = (
            r"\begin{align*}" + "\n"
            rf"  I &= \frac{{\pi d^4}}{{64}} = \frac{{\pi ({d_c:.4f})^4}}{{64}}"
            rf" = {_sci(I)}\,\text{{m}}^4 \\" + "\n"
            rf"  c &= \frac{{d}}{{2}} = \frac{{{d_c:.4f}}}{{2}} = {c:.5f}\,\text{{m}}"
            + "\n" + r"\end{align*}"
        )
    elif sect == 'ibeam':
        d_i, bf_i, tf_i, tw_i = sp['d'], sp['bf'], sp['tf'], sp['tw']
        hw_i = d_i - 2 * tf_i
        sect_name = 'I-Beam'
        sect_dims = (f"depth $d={d_i:.4f}$\\,m, flange width $b_f={bf_i:.4f}$\\,m, "
                     f"flange thickness $t_f={tf_i:.4f}$\\,m, web thickness $t_w={tw_i:.4f}$\\,m")
        sect_props = (
            r"\begin{align*}" + "\n"
            rf"  I &= \frac{{b_f d^3}}{{12}} - \frac{{(b_f-t_w)(d-2t_f)^3}}{{12}} \\" + "\n"
            rf"    &= \frac{{({bf_i:.4f})({d_i:.4f})^3}}{{12}}"
            rf" - \frac{{({bf_i:.4f}-{tw_i:.4f})({hw_i:.4f})^3}}{{12}}"
            rf" = {_sci(I)}\,\text{{m}}^4 \\" + "\n"
            rf"  c &= \frac{{d}}{{2}} = \frac{{{d_i:.4f}}}{{2}} = {c:.5f}\,\text{{m}}"
            + "\n" + r"\end{align*}"
        )
    elif sect == 'tube':
        b_t, h_t, t_t = sp['b'], sp['h'], sp['t']
        b2, h2 = b_t - 2*t_t, h_t - 2*t_t
        sect_name = 'Rectangular Tube'
        sect_dims = (f"outer width $b={b_t:.4f}$\\,m, outer height $h={h_t:.4f}$\\,m, "
                     f"wall thickness $t={t_t:.4f}$\\,m")
        sect_props = (
            r"\begin{align*}" + "\n"
            rf"  I &= \frac{{bh^3}}{{12}} - \frac{{(b-2t)(h-2t)^3}}{{12}} \\" + "\n"
            rf"    &= \frac{{({b_t:.4f})({h_t:.4f})^3}}{{12}}"
            rf" - \frac{{({b2:.4f})({h2:.4f})^3}}{{12}}"
            rf" = {_sci(I)}\,\text{{m}}^4 \\" + "\n"
            rf"  c &= \frac{{h}}{{2}} = \frac{{{h_t:.4f}}}{{2}} = {c:.5f}\,\text{{m}}"
            + "\n" + r"\end{align*}"
        )
    else:
        sect_name = 'Custom (User-Specified)'
        sect_dims = 'entered directly'
        sect_props = (
            r"\begin{align*}" + "\n"
            rf"  I &= {_sci(sp['I'])}\,\text{{m}}^4 \quad\text{{(given directly)}} \\" + "\n"
            rf"  c &= {sp['c']:.5f}\,\text{{m}} \quad\text{{(given directly)}}"
            + "\n" + r"\end{align*}"
        )

    # ── Section 3: Support reactions ──────────────────────────────────────────
    # Build contribution table for moment about pin
    contrib_list = []   # (label, description, F_i, arm_i, moment_i)
    total_F = 0.0
    total_M_pin = 0.0

    for i, pl in enumerate(ptloads):
        a, P = pl['a'], pl['P']
        arm = a - x_pin
        mom = P * arm
        total_F     += P
        total_M_pin += mom
        contrib_list.append((
            f"$P_{{{i+1}}}$",
            f"Point load, $a_{{{i+1}}}={a:.3f}$\\,m",
            P, arm, mom
        ))

    for j, sg in enumerate(segs):
        x1, x2, w1, w2 = sg['x1'], sg['x2'], sg['w1'], sg['w2']
        Ls   = x2 - x1
        R_j  = (w1 + w2) / 2.0 * Ls
        denom = w1 + w2
        x_bar = x1 + Ls*(w1+2*w2)/(3*denom) if abs(denom) > 1e-12 else (x1+x2)/2.0
        arm  = x_bar - x_pin
        mom  = R_j * arm
        total_F     += R_j
        total_M_pin += mom
        if abs(w1-w2) < 1e-9 * max(abs(w1),abs(w2),1.0):
            desc = f"Uniform load $w={w1:.1f}$\\,N/m, $x=[{x1:.3f},{x2:.3f}]$\\,m"
        else:
            desc = (f"Linear load $w_1={w1:.1f}$ to $w_2={w2:.1f}$\\,N/m, "
                    f"$x=[{x1:.3f},{x2:.3f}]$\\,m")
        contrib_list.append((f"$w_{{{j+1}}}$", desc, R_j, arm, mom))

    rxn_table_body = ''
    for label, desc, fi, arm, mom in contrib_list:
        rxn_table_body += f"    {label} & {desc} & {fi:.2f} & {arm:.3f} & {mom:.2f} \\\\\n"
    rxn_table_body += "    \\midrule\n"
    rxn_table_body += (f"    \\textbf{{Total}} & & \\textbf{{{total_F:.2f}}} & & "
                       f"\\textbf{{{total_M_pin:.2f}}} \\\\\n")

    # ── V(x) and M(x) label strings for section headers ──────────────────────
    react_terms = []
    if ptloads or segs:
        react_terms.append(r"R_p\,H(x-x_p) + R_r\,H(x-x_r)")
    if ptloads:
        pt_terms = ' - '.join(f"P_{{{i+1}}}H(x-a_{{{i+1}}})" for i in range(len(ptloads)))
        react_terms.append('- ' + pt_terms)
    if segs:
        react_terms.append(r"- \int_0^x w(\xi)\,d\xi")
    vx_expr = ' '.join(react_terms) if react_terms else r"R_p\,H(x-x_p) + R_r\,H(x-x_r)"

    # ── Safety factor verdict ─────────────────────────────────────────────────
    if SF == float('inf') or SF > 1e10:
        sf_str     = r'\infty'
        sf_verdict = r'\textcolor{green!50!black}{\textbf{PASS}} (zero stress)'
    elif SF >= 1.0:
        sf_str     = f'{SF:.3f}'
        sf_verdict = r'\textcolor{green!50!black}{\textbf{PASS}}'
    else:
        sf_str     = f'{SF:.3f}'
        sf_verdict = r'\textcolor{red}{\textbf{FAIL --- section overstressed}}'

    # ── Assemble document ─────────────────────────────────────────────────────
    tex = r"""\documentclass[11pt,letterpaper]{article}
\usepackage[top=1in,bottom=1in,left=1.25in,right=1.25in]{geometry}
\usepackage{amsmath}
\usepackage{booktabs}
\usepackage{array}
\usepackage{xcolor}
\usepackage{fancyhdr}
\setlength{\parindent}{0pt}
\setlength{\parskip}{6pt}
\pagestyle{fancy}
\fancyhf{}
\lhead{\textbf{Simply Supported Beam Analysis Report}}
\rhead{Martin Johnson}
\cfoot{\thepage}
\renewcommand{\headrulewidth}{0.4pt}
\begin{document}

%% ══ Title Block ══════════════════════════════════════════════════
\begin{center}
{\Large\textbf{SIMPLY SUPPORTED BEAM ANALYSIS REPORT}}\\[8pt]
\begin{tabular}{ll}
\textbf{Beam ID:}  & """ + beam_id + r""" \\
\textbf{Project:}  & """ + project + r""" \\
\textbf{Engineer:} & Martin Johnson \\
\textbf{Date:}     & """ + date + r""" \\
\textbf{Tool:}     & SIMPLY\_SUPPORTED\_BEAMS.py~---~Pin + Roller, Arbitrary Support Locations \\
\end{tabular}
\end{center}
\noindent\rule{\linewidth}{0.4pt}

%% ══ Section 1: Given Data ════════════════════════════════════════
\section*{1.\quad Given Data}

Simply supported beam ($x=0$ at left end, $x=L$ at right end).
Pin support at $x_p = """ + f"{x_pin:.4f}" + r"""\,\text{m}$;
roller support at $x_r = """ + f"{x_rol:.4f}" + r"""\,\text{m}$.
Cross-section type: \textbf{""" + sect_name + r"""}.

\begin{tabular}{p{2.2cm} p{5.5cm} r p{2.0cm}}
\toprule
\textbf{Symbol} & \textbf{Description} & \textbf{Value} & \textbf{Units} \\
\midrule
""" + inputs_rows + r"""\bottomrule
\end{tabular}

%% ══ Section 2: Section Properties ═══════════════════════════════
\section*{2.\quad Section Properties}

Cross-section: \textbf{""" + sect_name + r"""} --- """ + sect_dims + r""".

""" + sect_props + r"""

%% ══ Section 3: Support Reactions ════════════════════════════════
\section*{3.\quad Support Reactions}

Taking moments about the pin at $x_p = """ + f"{x_pin:.4f}" + r"""\,\text{m}$:
\[
  R_r = \frac{\sum_i P_i(a_i - x_p) + \sum_j R_j(\bar{x}_j - x_p)}{x_r - x_p},
  \qquad R_p = \sum F_i - R_r
\]
where $R_j = \tfrac{1}{2}(w_{1j}+w_{2j})\Delta x_j$ is the distributed-load resultant
and $\bar{x}_j$ its centroid.

\medskip
\begin{tabular}{p{0.8cm} p{6.0cm} r r r}
\toprule
\textbf{Load} & \textbf{Description} &
  \textbf{$F_i$ (N)} & \textbf{Arm (m)} & \textbf{Moment (N$\cdot$m)} \\
\midrule
""" + rxn_table_body + r"""\bottomrule
\end{tabular}

\[
  R_r = \frac{""" + f"{total_M_pin:.2f}" + r"""}{""" + f"{x_rol:.4f}" + r""" - """ + f"{x_pin:.4f}" + r"""}
      = """ + f"{R_rol:.2f}" + r"""\,\text{N},
  \qquad R_p = """ + f"{total_F:.2f}" + r""" - """ + f"{R_rol:.2f}" + r"""
             = """ + f"{R_pin:.2f}" + r"""\,\text{N}
\]

%% ══ Section 4: Shear Force ═══════════════════════════════════════
\section*{4.\quad Shear Force}

The shear force at position $x$ (summing forces from the left):
\[
  V(x) = """ + vx_expr + r"""
\]
Evaluated numerically at 400 stations.

\medskip
\begin{tabular}{ll}
  \textbf{Maximum shear:} & $|V|_{\max} = """ + f"{V_max:.2f}" + r"""\,\text{N}$
\end{tabular}

%% ══ Section 5: Bending Moment ════════════════════════════════════
\section*{5.\quad Bending Moment}

The bending moment is obtained by integrating shear from the left free end
(where $M(0) = 0$):
\[
  M(x) = \int_0^x V(\xi)\,d\xi
\]

\medskip
\begin{tabular}{ll}
  \textbf{Maximum moment:} &
  $M_{\max} = """ + f"{M_max:.2f}" + r"""\,\text{N}\!\cdot\!\text{m}$
  \quad at $x = """ + f"{x_Mmax:.4f}" + r"""\,\text{m}$
\end{tabular}

%% ══ Section 6: Bending Stress ════════════════════════════════════
\section*{6.\quad Bending Stress}

Maximum bending stress at the extreme fibre ($y = c$) at $x = """ + f"{x_Mmax:.4f}" + r"""\,\text{m}$:
\begin{align*}
  \sigma_{\max} &= \frac{M_{\max}\cdot c}{I}
    = \frac{""" + f"{M_max:.2f}" + r""" \times """ + f"{c:.5f}" + r"""}{""" + _sci(I) + r"""}
    = """ + f"{sig_MPa:.4f}" + r"""\,\text{MPa}
\end{align*}
Material yield strength: $S_y = """ + f"{Sy_MPa:.1f}" + r"""\,\text{MPa}$.

%% ══ Section 7: Deflection ════════════════════════════════════════
\section*{7.\quad Deflection}

From the moment--curvature relation $EI\,\delta''(x) = M(x)$, integrating twice
and applying the boundary conditions $\delta(x_p) = \delta(x_r) = 0$:
\[
  EI\,\delta(x) = F(x) + C_1 x + C_2,
  \quad F(x) = \int_0^x (x-\xi)\,M(\xi)\,d\xi
\]
\[
  C_1 = -\frac{F(x_r) - F(x_p)}{x_r - x_p}, \qquad
  C_2 = -F(x_p) - C_1\,x_p
\]
with $E = """ + f"{E_GPa:.1f}" + r"""\,\text{GPa}$ and
$EI = """ + f"{EI:.4e}" + r"""\,\text{N}\!\cdot\!\text{m}^2$.

\medskip
\begin{tabular}{ll}
  \textbf{Maximum deflection:} &
  $|\delta|_{\max} = """ + f"{d_mm:.4f}" + r"""\,\text{mm}$
\end{tabular}

%% ══ Section 8: Safety Factor ═════════════════════════════════════
\section*{8.\quad Safety Factor}

\[
  SF = \frac{S_y}{\sigma_{\max}}
     = \frac{""" + f"{Sy_MPa:.1f}" + r"""}{""" + f"{sig_MPa:.4f}" + r"""}
     = """ + sf_str + r"""
\]
Verdict: """ + sf_verdict + r"""

%% ══ Section 9: Summary ═══════════════════════════════════════════
\section*{9.\quad Summary of Results}

\begin{tabular}{p{5.5cm} r p{2.2cm}}
\toprule
\textbf{Quantity} & \textbf{Value} & \textbf{Units} \\
\midrule
Moment of inertia $I$                  & $""" + _sci(I) + r"""$ & m$^4$ \\
Neutral axis distance $c$              & """ + f"{c:.5f}" + r""" & m \\
Pin reaction $R_p$                     & """ + f"{R_pin:.2f}" + r""" & N \\
Roller reaction $R_r$                  & """ + f"{R_rol:.2f}" + r""" & N \\
Maximum shear $|V|_{\max}$             & """ + f"{V_max:.2f}" + r""" & N \\
Maximum moment $M_{\max}$              & """ + f"{M_max:.2f}" + r""" & N$\cdot$m \\
$M_{\max}$ location                    & """ + f"{x_Mmax:.4f}" + r""" & m \\
Peak bending stress $\sigma_{\max}$    & """ + f"{sig_MPa:.4f}" + r""" & MPa \\
Maximum deflection $|\delta|_{\max}$   & """ + f"{d_mm:.4f}" + r""" & mm \\
Safety factor $SF$                     & """ + sf_str + r""" & --- \\
\bottomrule
\end{tabular}

\bigskip
\noindent\rule{\linewidth}{0.4pt}
{\small\textit{Generated by SIMPLY\_SUPPORTED\_BEAMS.py.
References: Shigley's MED 10e; Beer \& Johnston, Mechanics of Materials 7e;
Timoshenko, Strength of Materials Pt.\,1.}}

\end{document}
"""
    return tex


def generate_report(data):
    beam_id_raw = data['beam_id']
    safe_id = ''.join(c if c.isalnum() or c in '-_.' else '_' for c in beam_id_raw)
    if not safe_id:
        safe_id = 'report'

    out_dir = os.path.join(SCRIPT_DIR, 'SIMPLY_SUPPORTED_REPORTS')
    os.makedirs(out_dir, exist_ok=True)

    tex = build_latex(data)

    tmp = tempfile.mkdtemp()
    try:
        tex_path = os.path.join(tmp, safe_id + '.tex')
        with open(tex_path, 'w', encoding='utf-8') as f:
            f.write(tex)

        pdflatex = shutil.which('pdflatex')
        if pdflatex is None:
            for candidate in ['/Library/TeX/texbin/pdflatex',
                               '/usr/local/bin/pdflatex',
                               '/usr/texbin/pdflatex']:
                if os.path.isfile(candidate):
                    pdflatex = candidate
                    break

        if pdflatex is None:
            tex_out = os.path.join(out_dir, safe_id + '.tex')
            shutil.copy(tex_path, tex_out)
            raise RuntimeError(
                f'pdflatex not found. LaTeX source saved to '
                f'SIMPLY_SUPPORTED_REPORTS/{safe_id}.tex — compile it manually.')

        result = subprocess.run(
            [pdflatex, '-interaction=nonstopmode',
             f'-output-directory={tmp}', tex_path],
            capture_output=True, text=True, timeout=60
        )

        pdf_tmp = os.path.join(tmp, safe_id + '.pdf')
        if not os.path.exists(pdf_tmp):
            log_path = os.path.join(tmp, safe_id + '.log')
            error_hint = ''
            if os.path.exists(log_path):
                with open(log_path) as lf:
                    error_lines = [l.strip() for l in lf if l.startswith('!')]
                error_hint = '  '.join(error_lines[:3])
            raise RuntimeError(
                f'pdflatex failed: {error_hint or result.stderr[:300]}')

        pdf_out = os.path.join(out_dir, safe_id + '.pdf')
        shutil.copy(pdf_tmp, pdf_out)
        return pdf_out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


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
                pdf    = generate_report(data)
                resp   = json.dumps({'ok': True, 'path': pdf}).encode()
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
        pass


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('', 0))
        return s.getsockname()[1]


def main() -> None:
    port = _free_port()
    url  = f'http://127.0.0.1:{port}'

    server = http.server.HTTPServer(('127.0.0.1', port), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    print(f'  Simply Supported Beam Analysis')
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
