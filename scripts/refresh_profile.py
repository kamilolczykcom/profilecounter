"""Refresh only the two generated image tags in the public profile."""
import hashlib
import re
from html import escape
from pathlib import Path
from xml.etree import ElementTree as ET


def refresh(root):
    readme = root / 'README.md'
    original = readme.read_bytes()
    text = original.decode()
    for name in ('commit-count', 'site-status'):
        data = (root / 'assets' / (name + '.svg')).read_bytes()
        svg = ET.fromstring(data)
        if name == 'commit-count':
            alt = svg.findtext('{*}title')
        else:
            _, stamp, first, up, second, other = [t.text for t in svg.findall('.//{*}text')]
            alt = f'Daily website status at {stamp}: {first} {up}; {second} {other}.'
        src = f'./assets/{name}.svg'
        tag = f'<img src="{src}?v={hashlib.sha256(data).hexdigest()[:16]}" width="100%" alt="{escape(alt)}" />'
        pattern = r'<img\b[^<>]*?\bsrc="' + re.escape(src) + r'(?:\?v=[^"\s]*)?"[^<>]*>'
        text, count = re.subn(pattern, lambda _: tag, text)
        if count == 0 and name == 'site-status':
            text = text.rstrip('\r\n') + '\n\n' + tag + '\n'
        elif count != 1:
            raise ValueError(f'Expected one {name} image tag')
    if text.encode() != original:
        readme.write_bytes(text.encode())


if __name__ == '__main__':
    refresh(Path.cwd())
