import io
import json
import sys
import tempfile
from contextlib import redirect_stdout, redirect_stderr
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import update_count as counter


def response(data):
    return io.BytesIO(json.dumps(data).encode())


class CounterTests(unittest.TestCase):
    def test_discovery_pages_and_owner_filter(self):
        def repo(owner, name):
            return {'owner': {'login': owner}, 'full_name': f'{owner}/{name}'}
        pages = [response([repo('Other', str(i)) for i in range(99)] + [repo('Owner', 'one')]),
                 response([repo('owner', 'new')])]
        with patch.object(counter, 'urlopen', side_effect=pages) as fetch:
            self.assertEqual(counter.owned_repositories('owner', 'test'), ['Owner/one', 'owner/new'])
        self.assertIn('page=2', fetch.call_args.args[0].full_url)

    def test_windows_and_pagination(self):
        now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        offsets = [-1, 0, 86400, 86401, 30*86400, 30*86400+1, 365*86400, 365*86400+1]
        commits = [{'sha': str(n), 'commit': {'committer': {
            'date': (now - timedelta(seconds=n)).isoformat()}}} for n in offsets]
        replies = [response([commits[1]] * 100), response(commits), response(commits)]
        with patch.object(counter, 'urlopen', side_effect=replies) as fetch:
            counts = counter.count_commits(['a/b', 'A/B', 'a/c'], 'user', 'test', now)
        self.assertEqual(counts, [7, 6, 4, 2])
        self.assertNotIn('since=', fetch.call_args_list[0].args[0].full_url)
        self.assertIn('page=2', fetch.call_args_list[1].args[0].full_url.split('?')[1].split('&'))

    def test_empty_repository(self):
        error = HTTPError('offline', 409, 'Conflict', {}, response({'message': 'Git Repository is empty.'}))
        with patch.object(counter, 'urlopen', side_effect=error):
            self.assertEqual(counter.count_commits(['a/b'], 'user', 'test'), [0, 0, 0, 0])
        self.assertTrue(error.closed)

    def test_inaccessible_repository_is_not_zero(self):
        error = HTTPError('offline', 403, 'Forbidden', {}, response({}))
        with patch.object(counter, 'urlopen', side_effect=error), self.assertRaises(HTTPError):
            counter.count_commits(['a/b'], 'user', 'test')
        self.assertTrue(error.closed)

    def test_discovery_closes_http_error(self):
        error = HTTPError('offline', 403, 'Forbidden', {}, response({}))
        with patch.object(counter, 'urlopen', side_effect=error), self.assertRaises(HTTPError):
            counter.owned_repositories('user', 'test')
        self.assertTrue(error.closed)

    def test_svg_displays_each_total_once(self):
        root = ET.fromstring(counter.render([345, 123, 45, 6]))
        totals = [node.text for node in root.findall('.//{*}g[@text-anchor="end"]/{*}text')]
        self.assertEqual(totals, ['345', '123', '45', '6'])

    def test_redirects_are_refused(self):
        self.assertIsNone(counter.NoRedirect().redirect_request(None, None, 302, '', {}, 'https://example.invalid/'))

    def test_non_numeric_svg_values_rejected(self):
        with self.assertRaises(ValueError):
            counter.render([3, 2, 1, 'private-metadata'])

    def test_no_private_data_in_output_or_errors(self):
        env = {'COUNT_REPOS': 'private-owner/private-repository', 'COUNT_AUTHOR': 'sample-user', 'COUNT_TOKEN': 'dummy-token'}
        record = {'sha': 'dummy-sha', 'commit': {'message': 'private-message', 'committer': {
            'email': 'private@example.invalid', 'date': datetime.now(timezone.utc).isoformat()}}}
        with tempfile.TemporaryDirectory() as tmp, patch.dict(counter.os.environ, env):
            root = Path(tmp)
            assets = root / 'assets'
            assets.mkdir()
            log = io.StringIO()
            with patch.object(counter, 'ROOT', root), redirect_stdout(log), redirect_stderr(log):
                with patch.object(counter, 'urlopen', return_value=response([record])) as fetch:
                    counter.main()
                request = fetch.call_args.args[0]
                self.assertEqual(request.host, 'api.github.com')
                self.assertNotIn(env['COUNT_TOKEN'], request.full_url)
                out = assets / 'commit-count.svg'
                prior = out.read_text()
                with patch.object(counter, 'urlopen', side_effect=ValueError(str(env))), self.assertRaises(SystemExit) as error:
                    counter.main()
                self.assertEqual(out.read_text(), prior)
            for marker in [*env.values(), 'dummy-sha', 'private-message', 'private@example.invalid']:
                self.assertNotIn(marker, prior + log.getvalue() + str(error.exception))
