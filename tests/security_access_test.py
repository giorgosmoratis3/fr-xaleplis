"""Run with python3 -m unittest discover -s tests -p '*_test.py'. No private credentials required."""
import json
import re
import unittest
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

CMS = (Path(__file__).resolve().parents[1] / 'public/site/cms.js').read_text()
CLOUD = re.search(r"SUPABASE_URL = '([^']+)'", CMS).group(1)
KEY = re.search(r"SUPABASE_KEY = '([^']+)'", CMS).group(1)

def request(url, data=None, cloud=False):
    headers = {'Content-Type': 'application/json'}
    if cloud:
        headers['apikey'] = KEY
    req = Request(url, headers=headers, data=json.dumps(data).encode() if data else None)
    try:
        with urlopen(req, timeout=20) as response:
            return response.status, json.load(response)
    except HTTPError as error:
        return error.code, json.load(error)

class SecurityAccessTests(unittest.TestCase):
    def test_contact_messages_are_not_public(self):
        status, data = request(CLOUD + '/rest/v1/contact_messages?select=id&limit=1', cloud=True)
        self.assertTrue(status in (401, 403) or (status == 200 and data == []))

    def test_successes_remain_public(self):
        status, data = request(CLOUD + '/rest/v1/successes?select=id&limit=1', cloud=True)
        self.assertEqual(status, 200)
        self.assertIsInstance(data, list)

    def test_program_hours_remain_public(self):
        status, data = request(CLOUD + '/rest/v1/program_hours?select=id&limit=1', cloud=True)
        self.assertEqual(status, 200)
        self.assertGreater(len(data), 0)

    def test_storage_cannot_be_signed_directly_by_visitors(self):
        status, data = request(CLOUD + '/storage/v1/object/sign/site-media/press-2025-07-05-thumb.png', {'expiresIn': 300}, cloud=True)
        self.assertFalse(200 <= status < 300 and data.get('signedURL'))

    def test_unreferenced_media_is_not_served(self):
        status, data = request('http://localhost:8080/api/public/media?path=press-2025-07-05-thumb.png')
        self.assertEqual(status, 404)
        self.assertNotIn('url', data)

    def test_invalid_media_path_is_rejected(self):
        status, data = request('http://localhost:8080/api/public/media?path=../private.png')
        self.assertEqual(status, 400)
        self.assertNotIn('url', data)

if __name__ == '__main__':
    unittest.main()
