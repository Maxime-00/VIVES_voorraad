"""Turn a part query into a small list of InvenTree search terms."""

import json
import os
import re

import requests


SYSTEM_PROMPT = (
    'You help search a Dutch/English InvenTree parts catalog. Translate the user query '
    'into at most five short, specific search terms, including Dutch and English aliases '
    'where helpful. Use search terms that might occur in a name or description. '
    'Preserve specifications, units and model numbers. Do not invent part numbers or '
    'suggest incompatible alternatives. Return only JSON of the form {"terms":["term"]}.'
)


def search_terms(query):
    """Return search terms and whether Qwen was available for this query."""
    if re.fullmatch(r'VIVES-\d{6}', query, flags=re.IGNORECASE):
        return [], 'exact'

    base_url = os.getenv('VIVES_QWEN_BASE_URL', '').strip().rstrip('/')
    model = os.getenv('VIVES_QWEN_MODEL', '').strip()
    api_key = os.getenv('VIVES_QWEN_API_KEY', '').strip()
    if not (base_url and model and api_key):
        return [], 'unconfigured'

    try:
        response = requests.post(
            f'{base_url}/chat/completions',
            headers={'Authorization': f'Bearer {api_key}'},
            json={
                'model': model,
                'messages': [
                    {'role': 'system', 'content': SYSTEM_PROMPT},
                    {'role': 'user', 'content': query},
                ],
                'temperature': 0.1,
                'max_tokens': 1024,
            },
            timeout=(3, 12),
            allow_redirects=False,
        )
        if response.status_code != 200:
            return [], 'unavailable'
        content = response.json()['choices'][0]['message']['content'].strip()
        content = re.sub(r'^<think>.*?</think>\s*', '', content, flags=re.DOTALL)
        content = re.sub(r'^```(?:json)?\s*(.*?)\s*```$', r'\1', content, flags=re.DOTALL)
        candidates = json.loads(content)['terms']
        if not isinstance(candidates, list):
            return [], 'unavailable'
    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError, AttributeError):
        return [], 'unavailable'

    terms = []
    seen = {query.casefold()}
    for candidate in candidates:
        if not isinstance(candidate, str):
            continue
        term = ' '.join(candidate.split())
        if 2 <= len(term) <= 80 and term.casefold() not in seen:
            terms.append(term)
            seen.add(term.casefold())
        if len(terms) == 5:
            break
    return terms, 'available'
