import io
import json
import os
import tempfile
import unittest
import unicodedata
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import qrcode
from PIL import Image
from pypdf import PdfReader
from reportlab.lib.pagesizes import A4

from scripts.generate_qr import generate_labels, main, qr_destination, select_parts
from scripts.import_components import API, ImportFailure
from qr_order.app import Client


def part(pk, ipn, name='Weerstand', active=True):
    return {'pk': pk, 'IPN': ipn, 'name': name, 'active': active}


class LabelsTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.output = Path(work.name)
        self.parts = [
            part(2, 'VIVES-000002', 'Weerstand 1 kΩ'),
            part(1, 'VIVES-000001', 'Rode led'),
            part(3, 'VIVES-000003', active=False),
            part(4, 'VIVES0-004'),
            part(5, 'OTHER-005'),
            part(6, None),
            part(7, 'B303-007'),
        ]
        self.links = [{'part': 2, 'supplier': 7, 'SKU': '9339051', 'pack_quantity': '5'}]
        self.client = Client('https://inventory.example.test', 'private-test-token')
        self.calls = []
        self.base = 'https://qr.example.test:8443'

    def upstream(self, client, method, path, payload=None):
        self.assertEqual(method, 'GET')
        self.assertIsNone(payload)
        self.calls.append(path)
        url = urlsplit(path)
        if url.path == 'part/':
            return {'results': self.parts[:2], 'next': '?limit=100&offset=2'}
        elif url.path == '/api/part/':
            self.assertIn('offset', parse_qs(url.query))
            return {'results': self.parts[2:], 'next': None}
        elif url.path == 'company/':
            return [{'name': 'FARNELL', 'pk': 7, 'active': True, 'is_supplier': True}]
        elif url.path == 'company/part/':
            self.assertEqual(parse_qs(url.query)['supplier'], ['7'])
            return self.links
        self.fail(f'Unexpected endpoint {path}')

    def test_destination_validates_origin_and_ipn(self):
        self.assertEqual(qr_destination(self.base + '/', 'ANY-004'), self.base + '/onderdeel/ANY-004')
        for invalid in (
            'https://user:token@qr.example.test', 'https://@qr.example.test',
            self.base + '?token=x', self.base + '#token', self.base + '/prefix',
            'https://qr.example.test:wrong', 'https://qr.example.test\\@elsewhere.test',
            'https://qr.example.test\n', 'ftp://qr.example.test',
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                qr_destination(invalid, 'ANY-004')
        for invalid in ('', '../part', 'B303/002', 'VIVES-000002?x=1', '%2f'):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                qr_destination(self.base, invalid)

    def test_selection_paginates_and_filters_by_exact_ipn_or_vives_prefix(self):
        with patch.object(API, 'request', autospec=True, side_effect=self.upstream):
            self.assertEqual([p['IPN'] for p in select_parts(self.client)], ['VIVES-000001', 'VIVES-000002'])
            self.assertEqual(select_parts(self.client, 'OTHER-005'), [self.parts[4]])
            for ipn in ('B303-00', 'VIVES-000003', 'UNKNOWN'):
                with self.assertRaises(ImportFailure):
                    select_parts(self.client, ipn)
            self.parts.append(part(8, 'VIVES-000001', active=False))
            with self.assertRaises(ImportFailure):
                select_parts(self.client)
        self.assertIn('part/?IPN=OTHER-005&limit=100', self.calls)

    def test_png_and_a4_sheet_with_missing_farnell_warning(self):
        pdf = self.output / 'labels.pdf'
        with patch.object(API, 'request', autospec=True, side_effect=self.upstream):
            count, warnings = generate_labels(self.client, self.base, None, self.output, pdf, 10, {})
        self.assertEqual(count, 2)
        self.assertEqual(warnings, ['VIVES-000001: geen unieke geldige Farnell SupplierPart.'])
        self.assertEqual(sorted(p.name for p in self.output.glob('*.png')), ['VIVES-000001-qr.png', 'VIVES-000002-qr.png'])
        expected = qrcode.make(self.base + '/onderdeel/VIVES-000002').get_image()
        with Image.open(self.output / 'VIVES-000002-qr.png') as png:
            self.assertEqual(png.format, 'PNG')
            self.assertEqual(png.size, expected.size)
            self.assertEqual(png.tobytes(), expected.tobytes())
        reader = PdfReader(pdf)
        self.assertEqual(len(reader.pages), 1)
        sheet = reader.pages[0]
        self.assertAlmostEqual(float(sheet.mediabox.width), A4[0], places=2)
        self.assertAlmostEqual(float(sheet.mediabox.height), A4[1], places=2)
        self.assertEqual(len(sheet.images), 2)
        text = unicodedata.normalize('NFC', sheet.extract_text())
        for expected_text in ('VIVES Technologie', 'Weerstand 1 kΩ', 'VIVES-000001',
                              'VIVES-000002', 'Scan om materiaal aan te vullen'):
            self.assertIn(expected_text, text)
        self.assertNotIn('private-test-token', text)

    def test_cli_writes_a_second_sheet_and_reports_invalid_order_quantity(self):
        self.parts = [part(i, f'VIVES-{i:06d}') for i in range(1, 12)]
        pdf = self.output / 'labels.pdf'
        env = {'INVENTREE_SITE_URL': 'https://inventory.example.test', 'INVENTREE_API_TOKEN': 'private-test-token',
               'QR_BASE_URL': self.base, 'QR_QUANTITIES': json.dumps({'VIVES-000002': 12})}
        with (patch.dict(os.environ, env, clear=True), patch('scripts.generate_qr.load_env'),
              patch.object(API, 'request', autospec=True, side_effect=self.upstream),
              redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as errors):
            self.assertEqual(main(['--vives', '--output-dir', str(self.output), '--pdf', str(pdf)]), 0)
        self.assertIn('VIVES-000002: Het ingestelde aantal past niet', errors.getvalue())
        self.assertNotIn(env['INVENTREE_API_TOKEN'], errors.getvalue())
        pages = PdfReader(pdf).pages
        self.assertEqual(len(pages), 2)
        self.assertEqual(len(pages[0].images), 10)
        self.assertEqual(len(pages[1].images), 1)
        self.assertIn('VIVES-000011', pages[1].extract_text())
