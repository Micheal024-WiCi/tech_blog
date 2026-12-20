# SPDX-License-Identifier: Apache-2.0
"""Run with the two lab dependencies. Encode and decode real media without a model."""
import base64
import json
import sys
from contextlib import chdir
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'examples'))
import media


def mock_http(req, timeout):
    assert req.full_url.startswith('http://127.0.0.1:18961/')
    if req.selector == '/props':
        return BytesIO(b'{"modalities":{"vision":true}}')
    payload = json.loads(req.data)
    if req.selector == '/v1/images/generations':
        assert payload['size'] == '512x512' and payload['response_format'] == 'b64_json'
        data = BytesIO()
        Image.new('RGB', (512, 512), 'red').save(data, 'PNG')
        reply = {'data': [{'b64_json': base64.b64encode(data.getvalue()).decode()}]}
    else:
        assert req.selector == '/v1/chat/completions' and not payload['stream']
        parts = payload['messages'][0]['content']
        assert parts[-1]['type'] == 'text'
        images = []
        for item in parts[:-1]:
            assert item['type'] == 'image_url'
            prefix, blob = item['image_url']['url'].split(',')
            assert prefix == 'data:image/png;base64'
            images.append(Image.open(BytesIO(base64.b64decode(blob))).convert('RGB'))
        batches.append(images)
        reply = {'choices': [{'message': {'content': 'mock reply'}}]}
    return BytesIO(json.dumps(reply).encode())


def run(*args):
    with patch.object(sys, 'argv', ['media.py', *args]):
        media.main()


batches = []
with TemporaryDirectory() as directory, chdir(directory), patch.object(media.client, 'open', mock_http):
    run('image')
    run('image', 'chart.png')
    run('video')
    run('video', '--reverse')
    card, repeat, forward, backward = batches
    assert len(card) == len(repeat) == 1 and card[0].tobytes() == repeat[0].tobytes()
    assert card[0].size == (512, 384)
    for x in (108, 256, 404):
        assert card[0].getpixel((x, 240)) == (18, 84, 216)
    assert len(forward) == len(backward) == 3
    for index, x in enumerate((54, 198, 330)):
        red, green, blue = forward[index].getpixel((x, 128))
        assert red > 160 and max(green, blue) < 90
        assert forward[index].tobytes() == backward[2-index].tobytes()
    run('generate')
    with Image.open('apple.png') as image:
        assert image.format == 'PNG' and image.size == (512, 512)
    for command, error in [('generate', FileExistsError), ('pack', FileNotFoundError)]:
        try:
            run(command)
        except error:
            pass
        else:
            raise AssertionError(command)
    Path('frames').mkdir()
    for n in range(13):
        image = Image.new('RGB', (224, 144), 'white')
        ImageDraw.Draw(image).rectangle((12*n, 36, 12*n+42, 92), fill='navy')
        image.save(f'frames/frame_{n:03d}.png')
    run('pack')
    assert len(list(media.frames(Path('duck.mp4'), range(13)))) == 13
print('Media lab OK. Local HTTP mocked, real PNG and MP4 round trips verified.')
