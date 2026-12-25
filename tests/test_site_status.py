from datetime import datetime, timezone
from io import BytesIO
from threading import Event
from urllib.error import HTTPError, URLError
from urllib.request import Request
from unittest import TestCase
from unittest.mock import MagicMock, Mock
from xml.etree import ElementTree
from scripts.site_status import HTTPSRedirects, SITES, observe, online, render


class DailyStatusTests(TestCase):
    def test_https_response(self):
        for code, expected in [(200, True), (204, True), (403, False), (503, False)]:
            response = MagicMock()
            response.__enter__.return_value.status = code
            response.__enter__.return_value.geturl.return_value = 'https://www.loomsix.com/'
            self.assertEqual(online('loomsix.com', Mock(return_value=response)), expected)

    def test_timeout(self):
        self.assertFalse(online('loomsix.com', Mock(side_effect=TimeoutError)))

    def test_http_error_is_closed(self):
        body = BytesIO(b'unavailable')
        error = HTTPError('https://loomsix.com/', 503, 'Unavailable', {}, body)
        self.assertFalse(online(SITES[0], Mock(side_effect=error)))
        self.assertTrue(body.closed)

    def test_redirect_policy(self):
        policy = HTTPSRedirects()
        req = Request('https://loomsix.com/')
        dest = 'https://www.loomsix.com/'
        self.assertEqual(policy.redirect_request(req, BytesIO(), 301, '', {}, dest).full_url, dest)
        with self.assertRaises(URLError):
            policy.redirect_request(req, BytesIO(), 301, '', {}, 'http://loomsix.com/')

    def test_independent_checks_keep_site_order(self):
        second_started = Event()
        def probe(host):
            if host == SITES[0]:
                self.assertTrue(second_started.wait(timeout=5))
                return False
            second_started.set()
            return True
        self.assertEqual(observe(probe), [False, True])

    def test_missing_result_not_rendered(self):
        with self.assertRaises(ValueError):
            render([True], datetime.now(timezone.utc))

    def test_render(self):
        root = ElementTree.fromstring(render([True, False], datetime(2026, 1, 1, tzinfo=timezone.utc)))
        text = list(root.itertext())
        self.assertEqual(text[-4:], ['kamilolczyk.com', 'ONLINE', 'loomsix.com', 'OFFLINE'])
        self.assertIn('2026-01-01 00:00 UTC', text)
