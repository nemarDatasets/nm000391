#!/usr/bin/env python3
"""FINISHER 014/043: minimal, structure-preserving string scrub of a MATLAB v5 MAT file.
Parses every compressed top-level miMATRIX, walks structs/cells, rewrites only
 (a) char arrays that contain one of the given tokens (token -> replacement; dims and all enclosing sizes recomputed), and
 (b) numeric fields whose struct path matches a date rule (EEGLAB etc.T0 -> [year 1 1 0 0 0]).
Every other subelement is re-emitted byte-for-byte. Self-test: a no-edit pass reproduces the decompressed streams exactly.
API: scrub(src_bytes, mapping, date_fields=('T0',)) -> (new_bytes, edits)"""
import struct, zlib, re
import numpy as np

miINT8, miUINT8, miINT16, miUINT16, miINT32, miUINT32, miSINGLE, miDOUBLE = 1, 2, 3, 4, 5, 6, 7, 9
miINT64, miUINT64, miMATRIX, miCOMPRESSED, miUTF8, miUTF16, miUTF32 = 12, 13, 14, 15, 16, 17, 18
NP = {miINT8: '<i1', miUINT8: '<u1', miINT16: '<i2', miUINT16: '<u2', miINT32: '<i4', miUINT32: '<u4',
      miSINGLE: '<f4', miDOUBLE: '<f8', miINT64: '<i8', miUINT64: '<u8', miUTF8: '<u1', miUTF16: '<u2'}
mxCELL, mxSTRUCT, mxOBJECT, mxCHAR, mxSPARSE = 1, 2, 3, 4, 5


def elem(buf, off):
    """-> (type, data bytes, raw bytes incl. tag+padding, next offset)"""
    t, n = struct.unpack_from('<II', buf, off)
    if t >> 16:  # small data element
        typ, nb = t & 0xFFFF, t >> 16
        return typ, buf[off + 4:off + 4 + nb], buf[off:off + 8], off + 8
    nxt = off + 8 + n + ((-n) % 8)
    return t, buf[off + 8:off + 8 + n], buf[off:nxt], nxt


def mk(typ, data):
    n = len(data)
    if 0 < n <= 4:
        return struct.pack('<HH', typ, n) + data + b'\0' * (4 - n)
    return struct.pack('<II', typ, n) + data + b'\0' * ((-n) % 8)


class Node:
    """miMATRIX element: list of parts; a part is bytes (re-emitted verbatim) or Node (child)."""
    def __init__(self, parts):
        self.parts = parts

    def ser(self):
        body = b''.join(p if isinstance(p, (bytes, bytearray)) else p.ser() for p in self.parts)
        return struct.pack('<II', miMATRIX, len(body)) + body


def parse_matrix(buf, off, path, ctx):
    """buf[off:] starts with a miMATRIX tag. Returns (Node, next_off)."""
    t, n = struct.unpack_from('<II', buf, off)
    assert t == miMATRIX, (t, path)
    end = off + 8 + n
    if n == 0:
        return Node([]), end  # empty element: re-serialises to tag (14, 0)
    body = buf[off + 8:end]
    p = 0
    ftyp, fdata, fraw, p = elem(body, p)
    cls = struct.unpack_from('<I', fdata, 0)[0] & 0xFF
    if cls not in (mxCELL, mxSTRUCT, mxOBJECT, mxCHAR) and cls > 15:
        return Node([body]), end  # function handle / opaque object: verbatim
    parts = [fraw]
    dtyp, ddata, draw, p = elem(body, p)
    dims = np.frombuffer(ddata, NP[dtyp]).astype(int).tolist()
    dims_idx = len(parts); parts.append(draw)
    ntyp, ndata, nraw, p = elem(body, p)
    parts.append(nraw)
    name = ndata.decode('latin1')
    here = path + ('.' + name if name else '')
    count = int(np.prod(dims)) if dims else 0
    if cls == mxCELL:
        for i in range(count):
            ch, p2 = parse_matrix(body, p, f'{here}{{{i}}}', ctx); parts.append(ch); p = p2
    elif cls in (mxSTRUCT, mxOBJECT):
        if cls == mxOBJECT:
            ctyp, cdata, craw, p = elem(body, p); parts.append(craw)
        ltyp, ldata, lraw, p = elem(body, p); parts.append(lraw)
        flen = struct.unpack_from('<i', ldata, 0)[0]
        ftyp2, fndata, fnraw, p = elem(body, p); parts.append(fnraw)
        fields = [fndata[i:i + flen].split(b'\0')[0].decode('latin1') for i in range(0, len(fndata), flen)] if flen else []
        for i in range(count):
            for f in fields:
                ch, p2 = parse_matrix(body, p, f'{here}[{i}].{f}', ctx)
                parts.append(ch); p = p2
                if f in ctx['date_fields'] and ch.parts:
                    ctx['date_nodes'].append((f'{here}[{i}].{f}', ch))
    elif cls == mxCHAR:
        if p < len(body):
            ctyp, cdata, craw, p = elem(body, p)
            new = char_edit(ctyp, cdata, dims, here, ctx)
            if new is not None:
                ntyp2, ndata2, newdims = new
                parts[dims_idx] = mk(miINT32, np.asarray(newdims, '<i4').tobytes())
                parts.append(mk(ntyp2, ndata2))
            else:
                parts.append(craw)
    # remaining subelements (numeric real/imag, sparse ir/jc/pr/pi, trailing) verbatim
    while p < len(body):
        _, _, raw, p = elem(body, p); parts.append(raw)
    node = Node(parts)
    node.cls, node.dims, node.path = cls, dims, here
    return node, end


def char_edit(ctyp, cdata, dims, path, ctx):
    if ctyp not in (miUINT16, miUTF8, miUINT8, miUTF16):
        return None
    codes = np.frombuffer(cdata, NP[ctyp])
    r, c = (dims + [1, 1])[:2] if len(dims) >= 2 else (1, len(codes))
    if len(dims) > 2 or r * c != len(codes):
        txt = ''.join(map(chr, codes))
        if ctx['rx'].search(txt): raise RuntimeError(f'unsupported char layout with token at {path}: dims {dims}')
        return None
    rows = [''.join(chr(codes[i + r * j]) for j in range(c)) for i in range(r)]
    if not any(ctx['rx'].search(s) for s in rows):
        return None
    new = [ctx['rx'].sub(lambda m: ctx['map'][m.group(0)], s) for s in rows]
    for s0, s1 in zip(rows, new):
        if s0 != s1: ctx['edits'].append({'path': path, 'before_masked': ctx['rx'].sub('<CODE>', s0)[:200], 'after': s1[:200]})
    if r > 1:
        w = max(len(s) for s in new); new = [s.ljust(w) for s in new]
    else:
        w = len(new[0])
    arr = np.array([[ord(ch) for ch in s] for s in new], dtype=NP[ctyp]).reshape(r, w)
    if ctyp in (miUTF8, miUINT8) and arr.max() > 127: raise RuntimeError('non-ascii in 8-bit char: ' + path)
    return ctyp, arr.T.ravel().astype(NP[ctyp]).tobytes(), [r, w]


def date_edit(path, node, ctx):
    """EEGLAB etc.T0 = [Y M D h m s] -> keep year only: [Y 1 1 0 0 0] (same storage type)."""
    # parts: flags, dims, name, real
    real = node.parts[3]
    typ, data, raw, _ = elem(real, 0)
    v = np.frombuffer(data, NP[typ]).copy()
    before = v.tolist()
    if len(v) >= 3:
        v[1:3] = 1; v[3:] = 0
    node.parts[3] = mk(typ, v.astype(NP[typ]).tobytes())
    ctx['edits'].append({'path': path, 'before_masked': f'[{before[0]} <month> <day> <time>]', 'after': str(v.tolist())})


def scrub(src, mapping, date_fields=('T0',), selftest=True):
    """mapping: token -> replacement (case-sensitive, longest first)."""
    toks = sorted(mapping, key=len, reverse=True)
    ctx = {'map': mapping, 'rx': re.compile('|'.join(map(re.escape, toks))) if toks else re.compile('(?!x)x'),
           'edits': [], 'date_fields': set(date_fields), 'date_nodes': []}
    out = [src[:128]]
    off = 128
    while off < len(src):
        t, n = struct.unpack_from('<II', src, off)
        raw = src[off:off + 8 + n]
        if t == miCOMPRESSED:
            dec = zlib.decompress(raw[8:])
            node, endp = parse_matrix(dec, 0, '', ctx)
            assert endp == len(dec), ('trailing bytes', endp, len(dec))
            if selftest:
                ctx_chk = dict(ctx, edits=[], date_nodes=[], rx=re.compile('(?!x)x'))
                n0, _ = parse_matrix(dec, 0, '', ctx_chk)
                assert n0.ser() == dec, 'no-edit re-serialisation differs'
            ne0 = len(ctx['edits'])
            for pth, dn in ctx['date_nodes']:
                date_edit(pth, dn, ctx)
            ctx['date_nodes'] = []
            if len(ctx['edits']) > ne0:
                comp = zlib.compress(node.ser(), 6)
                out.append(struct.pack('<II', miCOMPRESSED, len(comp)) + comp)
            else:
                out.append(raw)  # untouched variable: original compressed bytes
        else:
            out.append(raw)
        off += 8 + n
    return b''.join(out), ctx['edits']
