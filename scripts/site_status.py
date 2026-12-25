"""One public HTTPS observation per site; never send GitHub credentials."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

SITES = ('kamilolczyk.com', 'loomsix.com')


class HTTPSRedirects(HTTPRedirectHandler):
    max_redirections = 4

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlsplit(newurl).scheme != 'https':
            fp.close()
            raise URLError('Redirect outside HTTPS')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def online(host, opener=None):
    if opener is None:
        opener = build_opener(HTTPSRedirects()).open
    request = Request('https://' + host + '/', headers={'User-Agent': 'KO-Pulse/1.0 (daily website check)'})
    try:
        with opener(request, timeout=12) as response:
            return response.geturl().startswith('https://') and 200 <= response.status < 300
    except HTTPError as error:
        error.close()
        return False
    except (OSError, HTTPException, ValueError):
        return False


def observe(probe=online):
    with ThreadPoolExecutor(max_workers=2) as pool:
        return list(pool.map(probe, SITES))  # input order, not completion order


def render(states, at):
    if len(states) != len(SITES):
        raise ValueError('Expected one observation per site')
    stamp = at.astimezone(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    rows = []
    for i, (host, up) in enumerate(zip(SITES, states)):
        x = i * 530
        position = f' x="{x}"' if x else ''
        label, color = ('ONLINE', '#a6dca1') if up else ('OFFLINE', '#ff805c')
        rows.append(f'<text{position} font-size="22">{host}</text>'
                    f'<text x="{x+410}" text-anchor="end" fill="{color}">{label}</text>')
    # Use the first domain's baseline origin as (0,0).
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-38 -72 1060 94" '
            'font-family="Menlo,monospace" font-size="16" fill="#f4f4f2">'
            '<title>Daily site check</title><rect x="-38" y="-72" width="1060" height="94" rx="8" fill="#080809"/>'
            '<text y="-43" fill="#ff570f">DAILY SITE CHECK</text>'
            f'<text x="984" y="-43" text-anchor="end" fill="#b0b0b5">{stamp}</text>'
            '<path stroke="#2e2e31" d="M0-31h984M492-20V6"/>' + ''.join(rows) + '</svg>')


if __name__ == '__main__':
    states = observe()
    target = Path(__file__).resolve().parents[1] / 'assets/site-status.svg'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render(states, datetime.now(timezone.utc)), encoding='utf-8')
