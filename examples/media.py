# SPDX-License-Identifier: Apache-2.0
"""Local media lab. Install Pillow and imageio-ffmpeg, then run with --help."""
import argparse
import base64
import json
from contextlib import closing
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

import imageio_ffmpeg as ffmpeg
from PIL import Image, ImageDraw, ImageFont


class LocalOnly(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


client = build_opener(ProxyHandler({}), LocalOnly())


def request(path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = Request('http://127.0.0.1:18961' + path, data, {'Content-Type': 'application/json'})
    with client.open(req, timeout=650 if data else 10) as response:
        return json.load(response)


def fixture(text='K72'):
    im = Image.new('RGB', (512, 384), 'white')
    pen = ImageDraw.Draw(im)
    pen.text((256, 95), text, fill='black', anchor='mm', font=ImageFont.load_default(size=96))
    for x in (108, 256, 404):
        pen.ellipse((x-54, 191, x+54, 299), fill='#1254d8')
    return im


def encode(path, size, images):
    with closing(ffmpeg.write_frames(str(path), size, fps=8, codec='libx264',
                                     pix_fmt_out='yuv420p', quality=9)) as writer:
        writer.send(None)
        for im in images:
            if im.size != size:
                raise ValueError(f'Expected {size}, got {im.size}')
            writer.send(im.convert('RGB').tobytes())


def motion():
    for x in range(54, 331, 12):
        im = Image.new('RGB', (384, 256), 'white')
        ImageDraw.Draw(im).ellipse((x-39, 89, x+39, 167), fill='#d32826')
        yield im


def frames(path, indices):
    with closing(ffmpeg.read_frames(str(path), pix_fmt='rgb24')) as reader:
        meta = next(reader)
        for index, pixels in enumerate(reader):
            if index in indices:
                yield Image.frombytes('RGB', meta['size'], pixels)
            if index == max(indices):
                break


def describe(images, prompt):
    if not request('/props').get('modalities', {}).get('vision'):
        raise ValueError('vision is disabled. Check the port and --mmproj.')
    parts = []
    for image in images:
        image.thumbnail((1024, 1024))
        buf = BytesIO()
        image.convert('RGB').save(buf, format='PNG')
        url = 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()
        parts.append({'type': 'image_url', 'image_url': {'url': url}})
    parts.append({'type': 'text', 'text': prompt})
    result = request('/v1/chat/completions', {
        'messages': [{'role': 'user', 'content': parts}],
        'stream': False, 'temperature': 0, 'seed': 19, 'max_tokens': 48,
        'chat_template_kwargs': {'enable_thinking': False},
    })
    print(result['choices'][0]['message']['content'])


def read_image(path):
    if path is None:
        path = Path('chart.png')
        with path.open('xb') as stream:
            fixture().save(stream, format='PNG')
        print(path, ' | expected: K72 BLUE 3')
    with Image.open(path) as im:
        describe([im], 'Read the alphanumeric code, then identify the color and number of circles. '
                       'Output only: CODE COLOR NUMBER. Use uppercase English and a digit for the count.')


def read_video(path, reverse):
    with TemporaryDirectory() as directory:
        if path is None:
            path = Path(directory) / 'ball.mp4'
            encode(path, (384, 256), motion())
            print('Expected:', 'LEFT' if reverse else 'RIGHT')
        if not path.is_file():
            raise FileNotFoundError(path)
        batch = list(frames(path, (0, 12, 23)))
    if len(batch) != 3:
        raise ValueError('Need at least 24 frames.')
    if reverse:
        batch.reverse()
    describe(batch, 'These are three frames from one video, in chronological order. '
                    'Which direction does the red ball move from the first frame to the last? Answer only LEFT or RIGHT.')


def generate():
    dest = Path('apple.png')
    if dest.exists():
        raise FileExistsError(dest)
    response = request('/v1/images/generations', {
        'prompt': 'A studio photograph of one glossy red apple with a green leaf on a plain white background, '
                  'soft natural shadow, detailed, centered composition',
        'size': '512x512', 'n': 1, 'response_format': 'b64_json',
    })
    data = base64.b64decode(response['data'][0]['b64_json'], validate=True)
    with Image.open(BytesIO(data)) as im:
        im.load()
        if im.format != 'PNG' or im.size != (512, 512):
            raise ValueError('Expected a 512 x 512 PNG.')
    with dest.open('xb') as stream:
        stream.write(data)
    print(dest, ' | PNG 512 x 512')


def pack():
    sources = [Path('frames') / f'frame_{n:03d}.png' for n in range(13)]
    for path in sources:
        if not path.is_file():
            raise FileNotFoundError(path)

    def pictures():
        for path in sources:
            with Image.open(path) as im:
                yield im.convert('RGB')

    dest = Path('duck.mp4')
    if dest.exists():
        raise FileExistsError(dest)
    with TemporaryDirectory() as directory:
        clip = Path(directory) / dest.name
        encode(clip, (224, 144), pictures())
        with closing(ffmpeg.read_frames(str(clip), pix_fmt='rgb24')) as reader:
            info = next(reader)
            decoded = list(reader)
        if info['fps'] != 8 or info['size'] != (224, 144) or len(decoded) != 13:
            raise ValueError('Unexpected MP4 format or frame count.')
        with dest.open('xb') as stream:
            stream.write(clip.read_bytes())
    print(dest, '| 13 frames, 8 fps, 1.625 s | distinct frames:', len(set(decoded)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    modes.add_parser('image').add_argument('path', type=Path, nargs='?')
    video = modes.add_parser('video')
    video.add_argument('path', type=Path, nargs='?')
    video.add_argument('--reverse', action='store_true')
    modes.add_parser('generate')
    modes.add_parser('pack')
    args = parser.parse_args()
    if args.mode == 'image':
        read_image(args.path)
    elif args.mode == 'video':
        read_video(args.path, args.reverse)
    elif args.mode == 'generate':
        generate()
    else:
        pack()


if __name__ == '__main__':
    try:
        main()
    except HTTPError as exc:
        raise SystemExit(f'HTTP {exc.code}: {exc.read(512).decode(errors="replace")}') from exc
    except (URLError, OSError, ValueError, RuntimeError, KeyError, IndexError) as exc:
        raise SystemExit(f'{type(exc).__name__}: {exc}') from exc
