import copy
import json
import io
import os
from contextlib import redirect_stdout
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from urllib.parse import urlsplit
from unittest.mock import patch
from fastapi import HTTPException
from fastapi.testclient import TestClient
from qr_order.app import Settings, Orders, Client, create_app, verify_schema
from scripts.import_components import API, ImportFailure


def openapi_contract():
    paths = {path: {'get': {}} for path in ('/api/order/po/{id}/', '/api/part/', '/api/company/part/', '/api/company/')}
    schemas = {}
    for path, model, fields in (
        ('po-line', 'PurchaseOrderLineItem', {'part': 'integer', 'merge_items': 'boolean'}),
        ('po-extra-line', 'PurchaseOrderExtraLine', {'reference': 'string', 'description': 'string'}),
    ):
        paths[f'/api/order/{path}/'] = {'get': {}, 'post': {'requestBody': {'content': {'application/json': {
            'schema': {'$ref': f'#/components/schemas/{model}'}}}}}}
        schemas[model] = {'properties': {key: {'type': value} for key, value in
                                       dict(fields, order='integer', quantity='number').items()}}
    return {'openapi': '3.0.3', 'paths': paths, 'components': {'schemas': schemas}}


class MockInvenTree:
    def __init__(self):
        self.posts = []
        self.post_paths = []
        self.lines = []
        self.extra_lines = []
        self.status = 10
        self.supplier = 7
        self.links = [{'pk': 8, 'part': 2, 'supplier': 7, 'SKU': '9339051', 'active': True, 'pack_quantity': '1'}]
        self.fail_post = False

    def request(self, method, path, payload=None):
        if method == 'POST':
            assert path in ('order/po-line/', 'order/po-extra-line/')
            self.post_paths.append(path)
            self.posts.append(payload)
            if self.fail_post:
                raise TimeoutError()
            return {'pk': 42}
        assert method == 'GET'
        if path == '':
            return {'apiVersion': 570}
        if path in ('order/po/1/', 'order/po/2/'):
            pk = int(path.split('/')[2])
            return {'pk': pk, 'reference': f'PO-{pk:04d}', 'status': self.status, 'supplier': self.supplier}
        raise AssertionError(path)

    def rows(self, path):
        if path.startswith('part/?'):
            return [{'pk': 2, 'IPN': 'VIVES-000002', 'name': 'Resistor 1K', 'description': '1 kohm', 'active': True}]
        if path.startswith('company/?'):
            return [{'pk': 7, 'name': 'Farnell', 'active': True, 'is_supplier': True}]
        if path.startswith('company/part/?'):
            return copy.deepcopy(self.links)
        if path.startswith('order/po-line/?'):
            return self.lines
        if path.startswith('order/po-extra-line/?'):
            return self.extra_lines
        raise AssertionError(path)


class QRTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.settings = Settings('https://example.org', 'server-token', 'teacher', 'test-password', database=Path(tmp.name) / 'db.sqlite')
        self.api = MockInvenTree()
        self.client = TestClient(create_app(self.settings, self.api))
        self.auth = ('teacher', 'test-password')
        self.url = '/api/onderdeel/VIVES-000002'

    def enable_live(self):
        self.settings.dry_run = False
        self.settings.schema = self.settings.database.with_name('openapi.json')
        self.settings.schema.write_text(json.dumps(openapi_contract()), encoding='utf-8')

    def confirm(self, client):
        return client.post(self.url + '/aanvragen', auth=self.auth, headers={'X-QR-Confirm': 'yes'})

    def test_environment_defaults_to_dry_run(self):
        env = {'INVENTREE_SITE_URL': 'https://example.org', 'INVENTREE_API_TOKEN': 'test-token',
               'QR_USERNAME': 'teacher', 'QR_PASSWORD': 'test-password'}
        with patch.dict(os.environ, env, clear=True), patch('qr_order.app.load_env'):
            self.assertTrue(Settings.from_env().dry_run)
            os.environ['QR_DRY_RUN'] = 'false'
            self.assertFalse(Settings.from_env().dry_run)
            os.environ['QR_DRY_RUN'] = 'no'
            with self.assertRaises(RuntimeError):
                Settings.from_env()

    def test_quantity_config_validates_overrides_and_defaults(self):
        env = {'INVENTREE_SITE_URL': 'https://example.org', 'INVENTREE_API_TOKEN': 'test-token',
               'QR_USERNAME': 'teacher', 'QR_PASSWORD': 'test-password'}
        with patch.dict(os.environ, env, clear=True), patch('qr_order.app.load_env'):
            self.assertEqual(Settings.from_env().quantity, 10)
            self.assertEqual(Settings.from_env().quantities, {})
            os.environ.update(QR_QUANTITY='15', QR_QUANTITIES='{"VIVES-000002": 20}')
            settings = Settings.from_env()
            self.assertEqual(settings.quantity, 15)
            self.assertEqual(settings.quantities, {'VIVES-000002': 20})
            for config in ('[]', '{', '{"a/b":10}', '{"VIVES-000002":0}', '{"VIVES-000002":-1}',
                           '{"VIVES-000002":10.2}', '{"VIVES-000002":"10"}', '{"VIVES-000002":true}'):
                with self.subTest(config=config), patch.dict(os.environ, QR_QUANTITIES=config):
                    with self.assertRaisesRegex(ValueError, 'QR_QUANTITIES'):
                        Settings.from_env()

    def test_details_dry_run_and_live_write_use_component_override(self):
        self.settings.quantities = {'VIVES-000002': 20}
        self.api.links[0]['pack_quantity'] = '5'
        data = self.client.get(self.url, auth=self.auth).json()
        self.assertEqual((data['quantity'], data['packs']), (20, 4))
        self.assertEqual(self.confirm(self.client).json()['quantity'], 20)
        self.enable_live()
        self.assertEqual(self.confirm(TestClient(create_app(self.settings, self.api))).json()['state'], 'sent')
        self.assertEqual(self.api.posts[0]['quantity'], 4)
        self.assertEqual(self.api.post_paths, ['order/po-line/'])

    def test_unlinked_request_creates_extra_line_with_internal_quantity(self):
        self.api.links = []
        self.settings.quantities = {'VIVES-000002': 20}
        response = self.client.get(self.url, auth=self.auth)
        self.assertEqual(response.status_code, 200)
        details = response.json()
        self.assertEqual((details['sku'], details['packs'], details['quantity']), (None, None, 20))
        self.assertEqual(self.confirm(self.client).json()['state'], 'dry-run')
        self.assertFalse(self.api.posts)

        self.enable_live()
        browser = TestClient(create_app(self.settings, self.api))
        self.assertEqual(self.confirm(browser).json()['state'], 'sent')
        self.assertEqual(self.confirm(browser).json()['state'], 'reserved')
        self.assertEqual(self.api.post_paths, ['order/po-extra-line/'])
        self.assertEqual(self.api.posts, [{'order': 1, 'quantity': 20, 'reference': 'VIVES-000002',
                                          'description': 'Leverancier te bepalen — Resistor 1K'}])

    def test_previous_extra_line_blocks_request_after_supplier_link_is_added(self):
        self.enable_live()
        self.api.extra_lines = [{'order': 1, 'reference': 'VIVES-000002'}]
        browser = TestClient(create_app(self.settings, self.api))
        self.assertEqual(self.confirm(browser).json()['state'], 'existing')
        self.assertFalse(self.api.posts)

    def test_regular_line_blocks_fallback_after_supplier_link_is_removed(self):
        self.enable_live()
        self.api.links = []
        self.api.lines = [{'order': 1, 'part': 8, 'internal_part': 2}]
        self.assertEqual(Orders(self.settings, self.api).submit('VIVES-000002')['state'], 'existing')
        self.assertFalse(self.api.posts)

    def test_ambiguous_supplier_links_use_extra_line(self):
        self.enable_live()
        self.api.links.append(dict(self.api.links[0], pk=9))
        self.assertEqual(Orders(self.settings, self.api).submit('VIVES-000002')['state'], 'sent')
        self.assertEqual(self.api.post_paths, ['order/po-extra-line/'])

    def test_reservation_survives_po_rollover_without_blocking_future_po(self):
        self.enable_live()
        self.api.fail_post = True
        with self.assertRaises(HTTPException):
            Orders(self.settings, self.api).submit('VIVES-000002')
        self.api.fail_post = False
        next_po = replace(self.settings, po=2)
        future = Orders(next_po, self.api)
        self.assertEqual(future.submit('VIVES-000002')['state'], 'sent')
        self.assertEqual(future.submit('VIVES-000002')['state'], 'reserved')
        self.assertEqual(Orders(self.settings, self.api).submit('VIVES-000002')['state'], 'reserved')
        self.assertEqual([post['order'] for post in self.api.posts], [1, 2])

    def test_authentication_required(self):
        self.assertEqual(self.client.get(self.url).status_code, 401)
        self.assertEqual(self.client.post(self.url + '/aanvragen').status_code, 401)

    def test_health_is_public_and_read_only(self):
        self.assertEqual(self.client.get('/healthz').json(), {'status': 'ok', 'dry_run': True})
        self.assertFalse(self.api.posts)

    def test_transport_blocks_all_writes_in_dry_run(self):
        client = Client('https://example.org', 'test-token')
        with patch.object(API, 'request') as network:
            for method in ('POST', 'PATCH', 'PUT', 'DELETE'):
                with self.assertRaises(ImportFailure):
                    client.request(method, 'order/po-line/', {})
            network.assert_not_called()

    def test_http_chain_uses_only_inventree_gets(self):
        calls = []
        def upstream(api, method, path, payload=None):
            calls.append((method, path))
            if path == '' or path == 'order/po/1/':
                return self.api.request(method, path, payload)
            return {'results': self.api.rows(path), 'next': None}
        with patch.object(API, 'request', upstream):
            browser = TestClient(create_app(self.settings, Client('https://example.org', 'test-token')))
            self.assertEqual(browser.get('/onderdeel/VIVES-000002', auth=self.auth).status_code, 200)
            self.assertEqual(browser.get(self.url, auth=self.auth).json()['sku'], '9339051')
            self.assertEqual(browser.post(self.url + '/aanvragen', auth=self.auth,
                                         headers={'X-QR-Confirm': 'yes'}).json()['state'], 'dry-run')
        self.assertTrue(calls)
        self.assertTrue(all(method == 'GET' for method, _ in calls))

    def test_scan_and_details_never_write(self):
        self.assertEqual(self.client.get('/onderdeel/VIVES-000002', auth=self.auth).status_code, 200)
        response = self.client.get(self.url, auth=self.auth)
        self.assertEqual(response.json()['sku'], '9339051')
        self.assertNotIn('server-token', response.text)
        self.assertEqual(self.api.posts, [])

    def test_confirmation_and_dry_run(self):
        self.assertEqual(self.client.post(self.url + '/aanvragen', auth=self.auth).status_code, 403)
        response = self.client.post(self.url + '/aanvragen', auth=self.auth, headers={'X-QR-Confirm': 'yes'})
        self.assertEqual(response.json()['state'], 'dry-run')
        self.assertEqual(self.api.posts, [])

    def test_existing_line_no_write(self):
        self.api.lines = [{'order': 1, 'part': 8}]
        self.assertEqual(Orders(self.settings, self.api).submit('VIVES-000002')['state'], 'existing')
        self.assertFalse(self.api.posts)

    def test_invalid_po_blocked_even_for_unlinked_parts(self):
        for status, supplier, links in [(20, 7, self.api.links), (10, 99, self.api.links), (20, 7, []), (10, 99, [])]:
            self.api.status, self.api.supplier, self.api.links = status, supplier, links
            with self.assertRaises(HTTPException):
                Orders(self.settings, self.api).submit('VIVES-000002')
        self.assertFalse(self.api.posts)

    def test_schema_required_for_live_mode(self):
        self.settings.dry_run = False
        with self.assertRaises(HTTPException):
            Orders(self.settings, self.api).submit('VIVES-000002')
        self.assertFalse(self.api.posts)

    def test_concurrent_live_requests_only_one_post(self):
        self.enable_live()
        def submit(_):
            return Orders(self.settings, self.api).submit('VIVES-000002')['state']
        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(submit, range(6)))
        self.assertEqual(results.count('sent'), 1)
        self.assertEqual(results.count('reserved'), 5)
        self.assertEqual(len(self.api.posts), 1)
        self.assertEqual(self.api.posts[0], {'order': 1, 'part': 8, 'quantity': 10, 'merge_items': False})

    def test_timeout_persists_reservation_across_restarts(self):
        self.enable_live()
        self.api.fail_post = True
        response = self.confirm(TestClient(create_app(self.settings, self.api)))
        self.assertEqual(response.status_code, 502)
        self.assertIn('uitkomst', response.json()['detail'])
        self.assertEqual(Orders(self.settings, self.api).submit('VIVES-000002')['state'], 'reserved')
        self.api.lines = [{'order': 1, 'part': 8}]
        self.assertEqual(Orders(self.settings, self.api).submit('VIVES-000002')['state'], 'existing')
        self.assertEqual(len(self.api.posts), 1)

    def test_dry_run_then_live_uses_real_client_with_mocked_http(self):
        self.assertEqual(self.confirm(self.client).json()['state'], 'dry-run')
        self.enable_live()
        self.api.links[0].update(pack_quantity='50 cm', pack_quantity_native=0.5)
        transport = Client(self.settings.url, self.settings.token, read_only=False)

        def upstream(request, *, timeout):
            self.assertEqual(timeout, 30)
            self.assertEqual(request.get_header('Authorization'), 'Token server-token')
            self.assertTrue(request.full_url.startswith('https://example.org/api/'))
            path = request.full_url.removeprefix(transport.base)
            if request.get_method() == 'POST':
                data = self.api.request('POST', path, json.loads(request.data))
            elif urlsplit(path).query:
                data = {'results': self.api.rows(path), 'next': None}
            else:
                data = self.api.request('GET', path)
            return io.BytesIO(json.dumps(data).encode())

        browser = TestClient(create_app(self.settings, transport))
        with patch.object(transport.opener, 'open', side_effect=upstream):
            self.assertEqual(browser.get(self.url, auth=self.auth).json()['packs'], 20)
            self.assertEqual(browser.post(self.url + '/aanvragen', headers={'X-QR-Confirm': 'yes'}).status_code, 401)
            self.assertEqual(browser.post(self.url + '/aanvragen', auth=self.auth).status_code, 403)
            self.assertFalse(self.api.posts)
            response = self.confirm(browser)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {
                'message': 'Bestelregel toegevoegd aan de interne bestellijst.', 'state': 'sent',
            })
            self.assertEqual(response.headers['cache-control'], 'no-store')
        self.assertEqual(self.api.posts, [{'order': 1, 'part': 8, 'quantity': 20, 'merge_items': False}])

    def test_pack_validation_blocks_writes(self):
        self.enable_live()
        browser = TestClient(create_app(self.settings, self.api))
        for size in ('3', '20', '0', '-1', 'NaN', 'Infinity', 'ongeldig', None):
            with self.subTest(size=size):
                self.api.links[0]['pack_quantity'] = size
                self.assertEqual(browser.get(self.url, auth=self.auth).status_code, 409)
                self.assertEqual(self.confirm(browser).status_code, 409)
        del self.api.links[0]['pack_quantity']
        self.assertEqual(self.confirm(browser).status_code, 409)
        self.assertFalse(self.api.posts)
        self.api.links[0]['pack_quantity'] = ''
        self.assertEqual(self.confirm(browser).json()['state'], 'sent')
        self.assertEqual(self.api.posts[0]['quantity'], 10)

    def test_prewrite_checks_release_reservation_without_a_post(self):
        self.enable_live()
        browser = TestClient(create_app(self.settings, self.api))
        original = self.api.request
        for result, status in (
            ({'pk': 1, 'status': 20, 'supplier': 7}, 409),
            ({'pk': 1, 'status': 10, 'supplier': 99}, 409),
            (ImportFailure('GET timeout'), 502),
        ):
            with self.subTest(result=result):
                with patch.object(self.api, 'request', side_effect=[original('GET', ''),
                                        original('GET', 'order/po/1/'), result]):
                    self.assertEqual(self.confirm(browser).status_code, status)
                self.assertFalse(self.api.posts)
        self.assertEqual(self.confirm(browser).json()['state'], 'sent')

    def test_duplicate_appearing_after_reservation_is_detected_by_internal_part(self):
        self.enable_live()
        orders = Orders(self.settings, self.api)
        rows = self.api.rows
        line_reads = iter([[], [{'order': 1, 'part': 99, 'internal_part': 2}]])

        def adding_line(path):
            return next(line_reads) if path.startswith('order/po-line/?') else rows(path)

        with patch.object(self.api, 'rows', side_effect=adding_line):
            self.assertEqual(orders.submit('VIVES-000002')['state'], 'existing')
        self.assertFalse(self.api.posts)
        self.assertEqual(orders.submit('VIVES-000002')['state'], 'sent')

    def test_schema_rejects_missing_contract(self):
        file = self.settings.database.parent / 'schema.json'
        file.write_text('{}')
        with self.assertRaises(HTTPException):
            verify_schema(file)

    def test_live_unlinked_request_requires_extra_line_contract(self):
        self.enable_live()
        schema = openapi_contract()
        del schema['paths']['/api/order/po-extra-line/']['post']
        self.settings.schema.write_text(json.dumps(schema), encoding='utf-8')
        self.api.links = []
        response = self.confirm(TestClient(create_app(self.settings, self.api)))
        self.assertEqual(response.status_code, 503)
        self.assertFalse(self.api.posts)

    def test_vm_check_contract_and_snapshot_with_mock_api(self):
        from scripts.qr_vm_check import check
        original = self.api.request
        def request(method, path, payload=None):
            if path == 'schema/?format=json':
                self.assertEqual(method, 'GET')
                return openapi_contract()
            return original(method, path, payload)
        with patch.object(self.api, 'request', request), redirect_stdout(io.StringIO()) as output:
            check(self.settings, self.api)
        self.assertIn('PO-snapshot ongewijzigd', output.getvalue())
        self.assertFalse(self.api.posts)

    def test_deploy_preflight_checks_live_configuration_with_only_gets(self):
        from scripts.qr_vm_check import preflight

        schema_path = self.settings.database.with_name('openapi-v570.json')
        settings = replace(self.settings, po=2, dry_run=False, schema=schema_path)
        client = Client(settings.url, settings.token)
        expected = {
            '': {'apiVersion': 570},
            'schema/?format=json': openapi_contract(),
            'user/me/roles/': {'roles': {'purchase_order': ['view', 'add']}},
            'company/?limit=100': [{'name': 'Farnell', 'pk': 7, 'active': True, 'is_supplier': True}],
            'order/po/2/': {'pk': 2, 'status': 10, 'supplier': 7},
        }
        documents = expected.copy()
        calls = []

        def request(api, method, path, payload=None):
            self.assertEqual(method, 'GET')
            self.assertIsNone(payload)
            calls.append(path)
            return documents[path]

        with patch.object(API, 'request', autospec=True, side_effect=request), redirect_stdout(io.StringIO()):
            preflight(settings, client)
            self.assertEqual(calls, list(expected))
            verify_schema(schema_path)
            self.assertEqual(json.loads(schema_path.read_text(encoding='utf-8')), expected['schema/?format=json'])

            for path, invalid in (
                ('', {'apiVersion': 569}),
                ('schema/?format=json', {}),
                ('user/me/roles/', {'roles': {'purchase_order': ['view']}}),
                ('company/?limit=100', []),
                ('order/po/2/', {'pk': 2, 'status': 20, 'supplier': 7}),
                ('order/po/2/', {'pk': 2, 'status': 10, 'supplier': 9}),
                ('order/po/2/', {'pk': 1, 'status': 10, 'supplier': 7}),
            ):
                with self.subTest(path=path, invalid=invalid):
                    documents.update(expected)
                    documents[path] = invalid
                    schema_path.write_text('previous export', encoding='utf-8')
                    with self.assertRaises((ImportFailure, HTTPException)):
                        preflight(settings, client)
                    self.assertEqual(schema_path.read_text(encoding='utf-8'), 'previous export')

            documents.update(expected)
            custom = schema_path.with_name('custom.json')
            with self.assertRaises(HTTPException):
                preflight(replace(settings, schema=custom), client)
            valid = json.dumps(expected['schema/?format=json'], indent=2)
            custom.write_text(valid, encoding='utf-8')
            preflight(replace(settings, schema=custom), client)
            self.assertEqual(custom.read_text(encoding='utf-8'), valid)

    def test_deploy_health_requires_expected_boolean_and_healthy_status(self):
        from scripts.qr_vm_check import check_health

        with patch('scripts.qr_vm_check.urlopen') as http, redirect_stdout(io.StringIO()):
            for dry_run in (False, True):
                http.return_value = io.BytesIO(json.dumps({'status': 'ok', 'dry_run': dry_run}).encode())
                check_health(dry_run)
            http.assert_called_with('http://127.0.0.1:8080/healthz', timeout=5)

            for payload in ({'status': 'ok', 'dry_run': True}, {'status': 'ok', 'dry_run': 'false'},
                            {'status': 'ok', 'dry_run': 0}, {'status': 'ok'}, {'status': 'error', 'dry_run': False}):
                with self.subTest(payload=payload):
                    http.return_value = io.BytesIO(json.dumps(payload).encode())
                    with self.assertRaises(ImportFailure):
                        check_health(False)


if __name__ == '__main__':
    unittest.main()
