# SPDX-License-Identifier: Apache-2.0
"""Package the reviewed text files and expose only the six public prompts."""
from hashlib import sha256
from html import escape
from io import BytesIO
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

NAME = 'learn-inferssd'
PILOTS = ('00', '04', '07')
ROUTES = ('start', 'source')


def coach(root: Path, out: Path):
    skill = root / 'skills' / NAME
    files = {name: (skill / name).read_bytes() for name in
             ('SKILL.md', 'references/map.md', 'agents/openai.yaml')}
    # The standalone Skill has no parent checkout. Keep the guide inside the
    # package and include it in the same revision as the cards.
    files['references/agent.md'] = (root / 'agent.md').read_bytes()
    files['SKILL.md'] = files['SKILL.md'].replace(b'(../../agent.md)', b'(references/agent.md)')
    cards = []
    for chapter in PILOTS:
        for route in ROUTES:
            key = f'{chapter}-{route}'
            for kind in ('tasks', 'review'):
                name = f'references/{kind}/{key}.md'
                files[name] = (skill / name).read_bytes()
            prompt = files[f'references/tasks/{key}.md'].decode().strip()
            if not prompt or re.search(r'\n|<|answer\s*=|核对　|提示 [12]', prompt):
                raise ValueError(f'Expected a single public task in {key}')
            cards.append(f'<span data-card="c{key}">{escape(prompt)}</span>')

    for name in ('LICENSE', 'NOTICE'):
        files[name] = (root / name).read_bytes()
    # A reproducible content ID also works outside git and in offline copies.
    digest = sha256()
    for path in sorted((root / 'docs/chapters').glob('*.md')):
        digest.update(path.read_bytes())
    for data in files.values():
        digest.update(data)
    revision = digest.hexdigest()[:12]
    version = re.search(rb'  version: "([\d.]+)"', files['SKILL.md'])[1].decode()
    marker = f'v{version} · {revision}'
    files['SKILL.md'] = files['SKILL.md'].replace(
        b'metadata:\n', f'metadata:\n  course: "{revision}"\n'.encode(), 1)
    buf = BytesIO()
    with ZipFile(buf, 'w') as archive:
        for path, data in files.items():
            archive.writestr(ZipInfo(f'{NAME}/{path}'), data, compress_type=ZIP_DEFLATED)
    (out / f'{NAME}.zip').write_bytes(buf.getvalue())
    return (root / 'theme/coach.html').read_text('utf8').replace(
        'COACH_CARDS', ''.join(cards)).replace('COACH_VERSION', marker)
