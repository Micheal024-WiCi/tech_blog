# SPDX-License-Identifier: Apache-2.0
"""Validate the generated reader and the offline exercises without contacting a model."""
from pathlib import Path
import base64
import json
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
src = (ROOT / 'dist/index.html').read_text('utf-8')
body = src.split('<script>')[0]
ids = re.findall(r'\bid="([^"]+)"', body)
assert len(ids)==len(set(ids)), 'duplicate IDs'
assert src.count('<article ')==28
assert src.count('class="task"')==8 and src.count('type="checkbox"')==24
assert src.count('class="assignment"')==8 and src.count('class="model-setup"')==10
assert not re.search(r'(?i)(?:[A-Z]:[\\/](Users|Windows|home|运营)|file:///|ghp_\w{12,}|github_pat_\w{12,}|sk-\w{18,})',src)
assert not re.search(r'<!-- (?:os:|endos|service|setup)|EXTRAJS|EXTRACSS',src)
for target in re.findall(r'href="#([^"]+)"', body):
    assert target in ids, target
pages = re.findall(r'/tech_blog/edit/main/([^"]+)"',body)
assert len(set(pages))==28
for p in pages:
    assert (ROOT/p).is_file(), p
downloads = re.findall(r'download="([^"]+)" href="data:text/plain;base64,([^"]+)"',body)
assert len(set(p for p,_ in downloads))==6
for name,data in downloads:
    assert (ROOT/'examples'/name).read_bytes()==base64.b64decode(data), name
for p in [*ROOT.glob('*.md'),*(ROOT/'docs').rglob('*.md')]:
    raw=re.sub(r'```.*?```','',p.read_text('utf-8'),flags=re.S)
    for path in re.findall(r'\]\((?!https?://)([^)\s]+)\)',raw):
        assert (p.parent/path.split('#')[0]).is_file(), (p,path)
for slots in (2,3):
    subprocess.run([sys.executable,'examples/cache_walk.py','--slots',str(slots)],cwd=ROOT,check=True)
summary = subprocess.check_output([sys.executable,'examples/summarize.py','examples/timing-example.csv'],cwd=ROOT,text=True)
assert summary.count('last128_tok_s: 8.00')==2
json.loads((ROOT/'examples/replay-example.json').read_text('utf-8'))
print('28 pages, 8 assignments, relative links, downloads and fixtures OK')
