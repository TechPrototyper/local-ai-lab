"""Fetch public benchmark data for eval_suite.py into OUT_DIR (stdlib only).

python3 -I fetch_benchmarks.py OUT_DIR
  ifeval.jsonl     google-research instruction_following_eval input_data (541 prompts)
  humanevalplus.jsonl  evalplus HumanEval+ v0.1.10 (164 tasks)
  gpqa_diamond.csv GPQA Diamond (198 questions); the upstream zip is password-protected
                   against crawling, password as published in the GPQA README.
Writes SHA256SUMS. Data is only read, never executed here.
"""
import gzip
import hashlib
import io
import os
import sys
import urllib.request
import zipfile

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
SRC = {
    'ifeval.jsonl': 'https://raw.githubusercontent.com/google-research/google-research/master/instruction_following_eval/data/input_data.jsonl',
    'humanevalplus.jsonl.gz': 'https://github.com/evalplus/humanevalplus_release/releases/download/v0.1.10/HumanEvalPlus.jsonl.gz',
    'gpqa.zip': 'https://github.com/idavidrein/gpqa/raw/main/dataset.zip',
}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'eval-fetch'}), timeout=120) as r:
        return r.read()


files = {}
for name, url in SRC.items():
    files[name] = get(url)
open(os.path.join(OUT, 'ifeval.jsonl'), 'wb').write(files['ifeval.jsonl'])
open(os.path.join(OUT, 'humanevalplus.jsonl'), 'wb').write(gzip.decompress(files['humanevalplus.jsonl.gz']))
with zipfile.ZipFile(io.BytesIO(files['gpqa.zip'])) as z:
    member = next(n for n in z.namelist() if n.endswith('gpqa_diamond.csv'))
    open(os.path.join(OUT, 'gpqa_diamond.csv'), 'wb').write(z.read(member, pwd=b'deserted-untie-orchid'))
with open(os.path.join(OUT, 'SHA256SUMS'), 'w') as f:
    for name in ('ifeval.jsonl', 'humanevalplus.jsonl', 'gpqa_diamond.csv'):
        f.write(hashlib.sha256(open(os.path.join(OUT, name), 'rb').read()).hexdigest() + '  ' + name + '\n')
    for name, url in SRC.items():
        f.write('# source ' + name + ' ' + url + ' sha256=' + hashlib.sha256(files[name]).hexdigest() + '\n')
print(open(os.path.join(OUT, 'SHA256SUMS')).read())
