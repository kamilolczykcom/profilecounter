"""Publish aggregate counts for authored commits reachable from selected default branches."""
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
WINDOWS = [('TOTAL', None), ('LAST YEAR', 365), ('LAST MONTH', 30), ('LAST 24 HOURS', 1)]


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


# Send credentials directly to GitHub, never to a redirected host or an ambient proxy.
urlopen = build_opener(ProxyHandler({}), NoRedirect()).open


def owned_repositories(author, token):
    """Discover repositories owned by this account, including newly created ones."""
    repos = []
    page = 1
    while True:
        query = urlencode(dict(affiliation='owner', visibility='all', sort='full_name',
                               direction='asc', per_page=100, page=page))
        request = Request(f'https://api.github.com/user/repos?{query}', headers={
            'Authorization': f'Bearer {token}', 'Accept': 'application/vnd.github+json',
            'User-Agent': 'ko-profile-counter'})
        try:
            with urlopen(request, timeout=30) as response:
                batch = json.load(response)
        except HTTPError as error:
            error.close()
            raise
        repos.extend(item['full_name'] for item in batch
                     if item['owner']['login'].lower() == author.lower())
        if len(batch) < 100:
            return repos
        page += 1


def count_commits(repos, author, token, end=None):
    end = end or datetime.now(timezone.utc)
    starts = [end - timedelta(days=days) if days is not None else None for _, days in WINDOWS]
    counts = [0] * len(starts)
    params = dict(author=author,
                  until=end.strftime('%Y-%m-%dT%H:%M:%SZ'), per_page=100)
    seen = set()
    for repo in dict.fromkeys(name.lower() for name in repos):
        if not re.fullmatch(r'[\w.-]+/[\w.-]+', repo, re.ASCII) or any(
            segment in ('.', '..') for segment in repo.split('/')
        ):
            raise ValueError('Invalid repository name')
        page = 1
        while True:
            query = urlencode(dict(params, page=page))
            req = Request(f'https://api.github.com/repos/{repo}/commits?{query}', headers={
                'Authorization': f'Bearer {token}', 'Accept': 'application/vnd.github+json',
                'User-Agent': 'ko-profile-counter'})
            try:
                with urlopen(req, timeout=30) as response:
                    batch = json.load(response)
            except HTTPError as error:
                with error:
                    # Only an explicitly empty repository counts as zero.
                    if error.code == 409 and json.load(error).get('message') == 'Git Repository is empty.':
                        break
                    raise
            for item in batch:
                if item['sha'] in seen:
                    continue
                seen.add(item['sha'])
                date = datetime.fromisoformat(item['commit']['committer']['date'].replace('Z', '+00:00'))
                for index, start in enumerate(starts):
                    if date <= end and (start is None or start <= date):
                        counts[index] += 1
            if len(batch) < 100:
                break
            page += 1
    return counts


def render(values):
    if len(values) != len(WINDOWS) or any(type(v) is not int or v < 0 for v in values):
        raise ValueError('Expected four non-negative commit counts')
    squares, rules, labels, numbers = [], [], [], []
    for i, ((label, _), value) in enumerate(zip(WINDOWS, values)):
        y = i * 63
        squares.append(f'M38 {y + 24}h8v8h-8z')
        rules.append(f'M320 {y + 28}h590')
        labels.append(f'<text x="60" y="{y + 33}">COMMITS / {label}</text>')
        numbers.append(f'<text x="1022" y="{y + 36}">{value}</text>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1060 244" font-family="Menlo,monospace" role="img" aria-labelledby="title">
<title id="title">Commits: total {values[0]}, last year {values[1]}, last month {values[2]}, last 24 hours {values[3]}</title>
<rect width="1060" height="244" rx="8" fill="#080809"/><path fill="#ff570f" d="{''.join(squares)}"/><path stroke="#2e2e31" d="{''.join(rules)}"/>
<g fill="#b0b0b5" font-size="15" letter-spacing="1">{''.join(labels)}</g><g font-size="24" fill="#f4f4f2" text-anchor="end">{''.join(numbers)}</g>
</svg>\n'''


def main():
    stage = 'configuration'
    try:
        author, token = os.environ['COUNT_AUTHOR'], os.environ['COUNT_TOKEN']
        selection = os.environ['COUNT_REPOS'].strip()
        if not token or token != token.strip():
            sys.exit('Count not updated: COUNT_TOKEN is empty or contains surrounding whitespace.')
        if not selection:
            sys.exit('Count not updated: COUNT_REPOS is empty.')
        stage = 'repository discovery'
        repos = owned_repositories(author, token) if selection == '*' else selection.split()
        if not repos:
            sys.exit('Count not updated: no owned repositories visible to the token.')
        stage = 'commit retrieval'
        value = count_commits(repos, author, token)
        stage = 'counter rendering'
        (ROOT / 'assets').mkdir(exist_ok=True)
        (ROOT / 'assets/commit-count.svg').write_text(render(value), encoding='utf-8')
    except HTTPError as error:
        sys.exit(f'Count not updated: {stage} (HTTP {int(error.code)}).')
    except (URLError, TimeoutError):
        sys.exit(f'Count not updated: {stage} (network error).')
    except Exception:
        # Never print exception text, response bodies or private request URLs.
        sys.exit(f'Count not updated: {stage} failed.')


if __name__ == '__main__':
    main()
