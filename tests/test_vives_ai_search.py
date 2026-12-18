"""Tests for the VIVES AI search plugin (no Django runtime needed)."""

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / 'plugins' / 'vives_ai_search'))

import qwen


class FakeResponse:
    def __init__(self, content, status=200):
        self.status_code = status
        self._content = content

    def json(self):
        return {'choices': [{'message': {'content': self._content}}]}


CONFIG = {
    'VIVES_QWEN_BASE_URL': 'https://qwen.example/v1',
    'VIVES_QWEN_MODEL': 'test-model',
    'VIVES_QWEN_API_KEY': 'test-key',
}


def configured_env():
    return patch.dict(os.environ, CONFIG, clear=False)


class ExactIpnTests(unittest.TestCase):
    def test_exact_ipn_skips_ai(self):
        with patch.object(qwen.requests, 'post') as post:
            terms, status = qwen.search_terms('VIVES-000123')
        self.assertEqual((terms, status), ([], 'exact'))
        post.assert_not_called()

    def test_lowercase_exact_ipn(self):
        terms, status = qwen.search_terms('vives-000123')
        self.assertEqual((terms, status), ([], 'exact'))

    def test_partial_ipn_is_not_exact(self):
        with configured_env(), patch.object(qwen.requests, 'post') as post:
            post.return_value = FakeResponse('{"terms":["resistor"]}')
            terms, status = qwen.search_terms('VIVES-123')
        self.assertNotEqual(status, 'exact')


class UnconfiguredTests(unittest.TestCase):
    def test_missing_config(self):
        env = {key: '' for key in CONFIG}
        with patch.dict(os.environ, env, clear=False):
            terms, status = qwen.search_terms('weerstand 1k')
        self.assertEqual((terms, status), ([], 'unconfigured'))


class SearchTermsTests(unittest.TestCase):
    def test_plain_json(self):
        with configured_env(), patch.object(qwen.requests, 'post') as post:
            post.return_value = FakeResponse('{"terms":["1k resistor","Weerstand 1 kohm","resistor 1k"]}')
            terms, status = qwen.search_terms('weerstand 1k')
        self.assertEqual(status, 'available')
        self.assertEqual(terms, ['1k resistor', 'Weerstand 1 kohm', 'resistor 1k'])

    def test_strips_think_block_and_code_fence(self):
        content = '<think>Denk even na...</think>\n```json\n{"terms":["led", "LED rood"]}\n```'
        with configured_env(), patch.object(qwen.requests, 'post') as post:
            post.return_value = FakeResponse(content)
            terms, status = qwen.search_terms('rode led')
        self.assertEqual((terms, status), (['led', 'LED rood'], 'available'))

    def test_deduplicates_against_query(self):
        with configured_env(), patch.object(qwen.requests, 'post') as post:
            post.return_value = FakeResponse('{"terms":["weerstand 1k","WEERSTAND 1K","resistor"]}')
            terms, _ = qwen.search_terms('Weerstand 1k')
        self.assertEqual(terms, ['resistor'])

    def test_caps_at_five_terms(self):
        with configured_env(), patch.object(qwen.requests, 'post') as post:
            post.return_value = FakeResponse('{"terms":["weerstand","kondensator","spoel","diod","led","transistor","resistor"]}')
            terms, _ = qwen.search_terms('test')
        self.assertEqual(len(terms), 5)

    def test_rejects_non_list(self):
        with configured_env(), patch.object(qwen.requests, 'post') as post:
            post.return_value = FakeResponse('{"terms":"weerstand"}')
            _, status = qwen.search_terms('weerstand')
        self.assertEqual(status, 'unavailable')

    def test_skips_invalid_entries(self):
        with configured_env(), patch.object(qwen.requests, 'post') as post:
            post.return_value = FakeResponse('{"terms":["ok", 42, "a", null, {"x":1}, "  goeden  middag "]}')
            terms, status = qwen.search_terms('test')
        self.assertEqual((terms, status), (['ok', 'goeden middag'], 'available'))

    def test_network_error_is_unavailable(self):
        import requests
        with configured_env(), patch.object(qwen.requests, 'post') as post:
            post.side_effect = requests.RequestException('timeout')
            _, status = qwen.search_terms('weerstand')
        self.assertEqual(status, 'unavailable')

    def test_non_200_is_unavailable(self):
        with configured_env(), patch.object(qwen.requests, 'post') as post:
            post.return_value = FakeResponse('', status=500)
            _, status = qwen.search_terms('weerstand')
        self.assertEqual(status, 'unavailable')

    def test_malformed_json_is_unavailable(self):
        with configured_env(), patch.object(qwen.requests, 'post') as post:
            post.return_value = FakeResponse('geen json')
            _, status = qwen.search_terms('weerstand')
        self.assertEqual(status, 'unavailable')


if __name__ == '__main__':
    unittest.main()