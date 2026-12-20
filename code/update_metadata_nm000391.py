#!/usr/bin/env python3
"""Julien-feedback fix for NEMAR nm000391 (Oct 2026, external review by J. Gadonneix). Text files only; idempotent.

Applies on top of Julien Gadonneix's PR #1 (band-pass filters; review item 1).
  item 2  The `IED` channel is not a separate contact: per the authors' Ripple_detection/detect_SWR_events_in_hippocampus.m
          (lines 4-6: "(1) hippocampal (CA1/subiculum) ripple band (70-180 Hz) ... (3) hippocampal IED band (25-60 Hz)") it is the
          hippocampal signal in the 25-60 Hz band used to detect interictal discharges. Typed MISC (like CREF), so that
          SEEGChannelCount counts the one hippocampal derivation; ieeg.json channel counts updated.
Usage: python code/update_metadata_nm000391.py <nm000391 root>
"""
import glob, json, os, re, sys

ROOT = sys.argv[1]
nt = nj = 0
for f in sorted(glob.glob(os.path.join(ROOT, "sub-*/**/*_channels.tsv"), recursive=True)):
    lines = open(f, encoding="utf-8").read().split("\n")
    hdr = lines[0].split("\t"); it = hdr.index("type")
    ch = False
    for k, l in enumerate(lines[1:], 1):
        c = l.split("\t")
        if len(c) > it and c[0] == "IED" and c[it] == "SEEG":
            c[it] = "MISC"; lines[k] = "\t".join(c); ch = True
    if ch:
        open(f, "w", encoding="utf-8").write("\n".join(lines)); nt += 1
        j = f.replace("_channels.tsv", "_ieeg.json")
        s = open(j, encoding="utf-8").read(); d = json.loads(s)
        tsv = [l.split("\t") for l in lines[1:] if l]
        nseeg = sum(1 for c in tsv if c[it] == "SEEG"); nmisc = sum(1 for c in tsv if c[it] == "MISC")
        if d.get("SEEGChannelCount") != nseeg or d.get("MiscChannelCount") != nmisc:
            s = re.sub(r'"SEEGChannelCount": \d+', f'"SEEGChannelCount": {nseeg}', s)
            s = re.sub(r'"MiscChannelCount": \d+', f'"MiscChannelCount": {nmisc}', s)
            open(j, "w", encoding="utf-8").write(s); nj += 1
print(f"IED SEEG->MISC in {nt} channels.tsv; channel counts updated in {nj} ieeg.json")

rp = os.path.join(ROOT, "README.md"); r = open(rp, encoding="utf-8").read()
MARK = "## Channel types of the three signals (Oct 2026)"
if MARK not in r:
    r = r.rstrip("\n") + f"""

{MARK}
Each recording holds one hippocampal bipolar derivation (type SEEG) and two signals derived by the authors for ripple
detection, both typed MISC: `CREF` (common average of all iEEG channels, 70-180 Hz) and `IED` (the hippocampal signal in
the 25-60 Hz band, used to detect interictal discharges; authors' `detect_SWR_events_in_hippocampus.m`, lines 4-6). `IED`
was typed SEEG before; it is not a separate contact, so `SEEGChannelCount` is now 1 per recording. Values unchanged.
"""
    open(rp, "w", encoding="utf-8").write(r); print("README section added")
cp = os.path.join(ROOT, "CHANGES"); c = open(cp, encoding="utf-8").read()
B = "  - (Oct 2026, external review by J. Gadonneix) channels.tsv: IED (hippocampal signal in the 25-60 Hz IED band, a derived detection signal, not a separate contact) typed MISC instead of SEEG in all recordings; SEEGChannelCount/MiscChannelCount updated; README note."
if B not in c:
    L = c.split("\n"); i = 1
    while i < len(L) and L[i].startswith(" "):
        i += 1
    L.insert(i, B); open(cp, "w", encoding="utf-8").write("\n".join(L)); print("CHANGES bullet added")
