"""Refresh only the two generated image tags in the public profile."""
import hashlib
import re
from html import escape
from pathlib import Path
from xml.etree import ElementTree as ET


def site_links(root, stamp, entries):
    links = []
    for index, (host, status) in enumerate(entries):
        if host != ('kamilolczyk.com', 'loomsix.com')[index] or status not in ('ONLINE', 'OFFLINE'):
            raise ValueError('Unexpected site status')
        color = '#a6dca1' if status == 'ONLINE' else '#ff805c'
        top = 'DAILY SITE CHECK' if index == 0 else escape(stamp)
        heading = 'x="38" fill="#ff570f"' if index == 0 else 'x="492" text-anchor="end" fill="#b0b0b5"'
        # The shared baseline is y=0, saving a y attribute on both labels.
        inset = '' if index == 0 else ' x="6"'  # Two inner margins form a 12-unit gutter.
        alt = escape(f'Visit {host} — {status} at {stamp}')
        rule = 'M38-31h474' if index == 0 else 'M18-31h474'
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -72 530 94" font-family="Menlo,monospace" font-size="16">'
               f'<title>{alt}</title><rect{inset} y="-72" width="524" height="94" rx="8" fill="#080809"/><text {heading} y="-43">{top}</text>'
               f'<path stroke="#2e2e31" d="{rule}"/><text x="38" fill="#f4f4f2" font-size="22">{host}</text>'
               f'<text x="448" text-anchor="end" fill="{color}">{status}</text>'
               '<path d="m480-2 10-10m-8 0h8v8" fill="none" stroke="#ff570f" stroke-width="1.5"/></svg>').encode()
        src = f'assets/status-{host}.svg'
        (root / src).write_bytes(svg)
        version = hashlib.sha256(svg).hexdigest()[:16]
        links.append(f'<a href="https://{host}/"><img src="./{src}?v={version}" width="50%" alt="{alt}"></a>')
    return '<!-- ko-sites -->\n' + ''.join(links) + '\n<!-- /ko-sites -->'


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
        if name == 'site-status':
            tag = site_links(root, stamp, [(first, up), (second, other)])
            pattern = r'<!-- ko-sites -->[\s\S]*?<!-- /ko-sites -->|' + pattern
        text, count = re.subn(pattern, lambda _: tag, text)
        if count == 0 and name == 'site-status':
            text = text.rstrip('\r\n') + '\n\n' + tag + '\n'
        elif count != 1:
            raise ValueError(f'Expected one {name} image tag')
    if text.encode() != original:
        readme.write_bytes(text.encode())


if __name__ == '__main__':
    refresh(Path.cwd())
