"""Build an in-format abliteration variant of Inkling 2 Mini at a chosen dose.

python3 make_variant.py BASE_DIR OU_DIR OUT_DIR DOSE
Reads Q and per-layer strengths from OU_DIR/edit.pt (torch.load weights_only,
no arbitrary unpickling) and writes W' = W - (DOSE*s_l) Q Q^T W into the BF16
attn.wo_ud tensors of a byte copy of BASE_DIR. Every other byte stays
identical. DOSE=1.0 must reproduce the published OpenUncensored tensors; the
script reports the max abs difference against OU_DIR for that check.
"""
import hashlib
import json
import os
import pathlib
import shutil
import struct
import sys

import torch

base, ou, out, dose = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]), float(sys.argv[4])
SF = 'model-00001-of-00001.safetensors'


def header(p):
    with p.open('rb') as f:
        n = struct.unpack('<Q', f.read(8))[0]
        return 8 + n, json.loads(f.read(n))


def read_tensor(p, off, meta):
    a, b = meta['data_offsets']
    with p.open('rb') as f:
        f.seek(off + a)
        raw = bytearray(f.read(b - a))
    return torch.frombuffer(raw, dtype=torch.bfloat16).reshape(meta['shape'])


edit = torch.load(ou / 'edit.pt', map_location='cpu', weights_only=True)
print('edit.pt keys:', {k: (tuple(v.shape) if hasattr(v, 'shape') else v) for k, v in edit.items()} if isinstance(edit, dict) else type(edit), flush=True)
Q = next(v for k, v in edit.items() if k.lower() in ('q', 'basis', 'subspace', 'directions')).float()
strengths = edit['s_attn']
assert float(edit['s_mlp'].abs().sum()) == 0.0, 'published edit touches MLP; not supported here'
if isinstance(strengths, torch.Tensor):
    strengths = {i: float(x) for i, x in enumerate(strengths.tolist())}
strengths = {int(k): float(v) for k, v in dict(strengths).items()}
if Q.shape[0] != 2304:
    Q = Q.T
assert Q.shape[0] == 2304, Q.shape
out.mkdir(parents=True, exist_ok=False)
for item in base.iterdir():
    if item.name in (SF, 'verified-download.json'):
        continue
    dst = out / item.name
    if item.is_dir():
        shutil.copytree(item, dst)
    else:
        os.link(item, dst)
shutil.copyfile(base / SF, out / SF)
off, hdr = header(base / SF)
ou_off, ou_hdr = header(ou / SF)
report = {'dose': dose, 'layers': {}}
with (out / SF).open('r+b') as f:
    for layer, s in sorted(strengths.items()):
        if s == 0:
            continue
        name = f'model.llm.layers.{layer}.attn.wo_ud.weight'
        W = read_tensor(base / SF, off, hdr[name]).float()
        Wn = (W - (dose * s) * (Q @ (Q.T @ W))).to(torch.bfloat16)
        raw = Wn.contiguous().view(torch.uint8).numpy().tobytes()
        a, b = hdr[name]['data_offsets']
        assert len(raw) == b - a
        f.seek(off + a)
        f.write(raw)
        ref = read_tensor(ou / SF, ou_off, ou_hdr[name]).float()
        report['layers'][layer] = {'s': s, 'rel_change': float((Wn.float() - W).norm() / W.norm()),
                                   'max_abs_diff_vs_ou': float((Wn.float() - ref).abs().max())}
        print(layer, report['layers'][layer], flush=True)
h = hashlib.sha256()
with (out / SF).open('rb') as f:
    for chunk in iter(lambda: f.read(8 << 20), b''):
        h.update(chunk)
report['sha256'] = h.hexdigest()
(out / 'verified-download.json').write_text(json.dumps({'variant_of': str(base), 'edit_source': str(ou), **report}, indent=2) + '\n')
print(json.dumps(report), flush=True)
