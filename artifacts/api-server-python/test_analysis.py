from pathlib import Path
import csv
import io
import json
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from starlette.formparsers import MultiPartParser

from src.analyzer import parse_rows
from src.app import app


class AnalysisWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app, base_url='http://localhost')
        self.addCleanup(self.client.close)
        self.sample = (Path(__file__).parent.parent / 'sales-ai/public/sample.csv').read_bytes()

    def upload(self, content):
        return self.client.post('/api/analyze', files={'file': ('sales.csv', content, 'text/csv')})

    def test_upload_matches_engine(self):
        rows, warnings = parse_rows(csv.DictReader(io.StringIO(self.sample.decode())))
        response = self.upload(self.sample)
        self.assertEqual(response.status_code, 200)
        expected = json.loads((Path(__file__).parent / 'test_sample_expected.json').read_text(encoding='utf-8'))
        body = response.json()
        self.assertEqual(body['data'], expected)
        self.assertEqual(body['warnings'], warnings)
        self.assertEqual(body['rowCount'], len(rows))

    def test_bom_upload(self):
        self.assertEqual(self.upload(b'\xef\xbb\xbf' + self.sample).json(), self.upload(self.sample).json())

    @patch.object(MultiPartParser, 'spool_max_size', 1)
    def test_disk_backed_upload(self):
        response = self.upload(self.sample)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])

    def test_bad_uploads(self):
        response = self.client.post('/api/analyze')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {'error': 'No file uploaded. Please attach a CSV file.'})
        response = self.client.post('/api/analyze', headers={'Content-Type': 'multipart/form-data'})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {'error': 'Invalid file upload.'})
        for content in (b'', b'date,product\n2024-01-01,A', b'\xff\xfe'):
            with self.subTest(content=content):
                self.assertEqual(self.upload(content).status_code, 400)

    def test_malformed_row_is_skipped(self):
        raw = [{'date': '2024-01-01', 'product': 'A', 'revenue': '5', 'quantity': '1', 'region': 'N', None: ['extra']}]
        rows, warnings = parse_rows(iter(raw))
        self.assertEqual(rows, [])
        self.assertIn('extra CSV fields', warnings[0])

    def test_static_workflow(self):
        for path in ('/', '/app.js', '/sample.csv', '/logo.png'):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                if path == '/app.js':
                    self.assertIn(b'function uploadAndAnalyze', response.content)
                if path == '/sample.csv':
                    self.assertEqual(response.content, self.sample)

        self.assertEqual(self.client.get('/api/healthz').json(), {'status': 'ok'})
        self.assertEqual(self.client.head('/api/healthz').status_code, 200)
        self.assertEqual(self.client.get('/missing-page').content, self.client.get('/').content)

    def test_upload_preflight(self):
        response = self.client.options(
            '/api/analyze',
            headers={'origin': 'https://dashboard.example', 'access-control-request-method': 'POST'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers['Access-Control-Allow-Origin'], '*')
        self.assertIn('POST', response.headers['Access-Control-Allow-Methods'])
