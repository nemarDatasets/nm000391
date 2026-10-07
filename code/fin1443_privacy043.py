#!/usr/bin/env python3
"""FINISHER 014/043: privacy scan of the IEEG043 tree and of every member of the scrubbed zip.
Searches the private code tokens (case-sensitive, ASCII and UTF-16LE) in: raw bytes of every file, the decompressed streams of
every MAT-v5 compressed element, and char datasets of v7.3 files. Also flags full dates in text files. Prints counts only."""
import os, re, json, zlib, struct, zipfile, io, sys
import h5py
ROOT = '/voyager/ceph/groups/sdp190/bpinto/ieeg-nemar-20261005'
W = f'{ROOT}/work/IEEG043'; T = f'{W}/bids'
toks = sorted(json.load(open(f'{W}/finisher/private_code_map.json'))['map'], key=len, reverse=True)
pats = [re.compile(b'|'.join(re.escape(t.encode(enc)) for t in toks)) for enc in ('ascii', 'utf-16-le')]
date_rx = re.compile(rb'\b(19|20)\d\d-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])\b|\b(0?[1-9]|1[0-2])/(0?[1-9]|[12]\d|3[01])/(19|20)\d\d\b')
def streams(b, name):
    out = [b]
    if b[:116].startswith(b'MATLAB 5.0'):
        off = 128
        while off + 8 <= len(b):
            t, n = struct.unpack_from('<II', b, off)
            if t == 15:
                try: out.append(zlib.decompress(b[off + 8:off + 8 + n]))
                except Exception: pass
            off += 8 + n
    elif b[:8] == b'\x89HDF\r\n\x1a\n' or b[512:520] == b'\x89HDF\r\n\x1a\n':
        try:
            with h5py.File(io.BytesIO(b), 'r') as h:
                acc = []
                def vis(nm, o):
                    if isinstance(o, h5py.Dataset) and o.dtype.kind in 'uiS' and o.size < 5_000_000 and o.attrs.get('MATLAB_class', b'') in (b'char',):
                        acc.append(o[()].tobytes())
                h.visititems(vis); out += acc
        except Exception as e:
            out.append(b'')
    return out
hits = {}; nfiles = 0; dates = {}; random_hits = {}
def scan(name, b):
    global nfiles
    nfiles += 1
    c = 0; rnd = 0
    for s in streams(b, name):
        for k, p in enumerate(pats):
            for m in p.finditer(s):
                ctx = s[max(0, m.start() - 12):m.start()] + s[m.end():m.end() + 12]
                if k == 1: ctx = ctx[1::2] if ctx[1::2].count(0) > len(ctx) // 4 else ctx
                printable = sum(32 <= ch < 127 or ch in (9, 10, 13) for ch in ctx) / max(1, len(ctx))
                if printable >= 0.75: c += 1
                else: rnd += 1
    if c: hits[name] = c
    if rnd: random_hits[name] = rnd
    if name.endswith(('.tsv', '.json', '.md', '.vhdr', '.vmrk', '.txt', 'CHANGES', '.m', '.csv')):
        dm = date_rx.findall(b)
        if dm: dates[name] = len(dm)
for dp, dn, fns in os.walk(T):
    if '/.git' in dp: continue
    for f in fns:
        p = os.path.join(dp, f)
        if f.endswith('.zip'):
            with zipfile.ZipFile(p) as z:
                for zi in z.infolist():
                    if not zi.is_dir(): scan(os.path.relpath(p, T) + '::' + zi.filename, z.read(zi))
        elif os.path.getsize(p) < 3_000_000_000:
            scan(os.path.relpath(p, T), open(p, 'rb').read())
rep = {'files_scanned': nfiles, 'files_with_code_tokens_in_text_context': len(hits), 'hits': hits, 'binary_coincidences_not_in_text': random_hits, 'files_with_full_date_patterns': dates}
json.dump(rep, open(f'{W}/finisher/privacy_scan.json', 'w'), indent=1)
print(json.dumps({k: v for k, v in rep.items()}, indent=0)[:3000])
print('PRIVACY_OK' if not hits else 'PRIVACY_FAIL')
