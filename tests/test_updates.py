import json
import unittest
from io import BytesIO
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from mapago_tools.updates import check_latest, current_version, release_status


class UpdateTests(unittest.TestCase):
    def release(self, tag):
        return {'tag_name': tag, 'draft': False, 'prerelease': False}

    def test_numeric_versions_and_development_ahead(self):
        for current, tag, expected in [('0.1.0', 'v0.2.0', 'update'),
                                       ('0.9.0', 'v0.10.0', 'update'),
                                       ('0.2.0', 'v0.2.0', 'current'),
                                       ('0.3.0', 'v0.2.0', 'ahead')]:
            with self.subTest(current=current, tag=tag):
                result = release_status(current, self.release(tag))
                self.assertEqual(result['status'], expected)
                self.assertEqual(result['url'], 'https://github.com/ddd22mm/mapago/releases/tag/' + tag)

    def test_unpublished_invalid_and_preview_are_not_claimed_current(self):
        for payload in ({}, {'tag_name': 'garbage'}, {'tag_name': 'v0.2.0-rc1'},
                        {**self.release('v0.2.0'), 'draft': True},
                        {**self.release('v0.2.0'), 'prerelease': True}):
            self.assertEqual(release_status('0.1.0', payload)['status'], 'unknown')

    def test_api_success_missing_release_and_network_failure(self):
        with patch('mapago_tools.updates.urlopen', return_value=BytesIO(json.dumps(self.release('v0.2.0')).encode())):
            self.assertEqual(check_latest('0.1.0')['status'], 'update')
        for code, expected in ((404, 'unpublished'), (403, 'unknown'), (500, 'unknown')):
            with patch('mapago_tools.updates.urlopen', side_effect=HTTPError('url', code, '', {}, None)):
                self.assertEqual(check_latest('0.1.0')['status'], expected)
        with patch('mapago_tools.updates.urlopen', side_effect=URLError('offline')):
            self.assertEqual(check_latest('0.1.0')['status'], 'unknown')
        with patch('mapago_tools.updates.urlopen', return_value=BytesIO(b'not json')):
            self.assertEqual(check_latest('0.1.0')['status'], 'unknown')

    def test_remote_link_is_constructed_for_this_repository(self):
        result = release_status('0.1.0', {**self.release('v0.2.0'), 'html_url': 'https://example.com'})
        self.assertEqual(result['url'], 'https://github.com/ddd22mm/mapago/releases/tag/v0.2.0')

    def test_version_comes_from_project_manifest(self):
        self.assertRegex(current_version(), r'^\d+\.\d+\.\d+$')
