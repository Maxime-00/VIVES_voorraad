"""Read-only InvenTree checks and deployment health verification inside qr-web.

The browser confirmation is tested separately. No POSTs are sent by this script.
"""
import argparse
import hashlib
import json
import sqlite3
import sys
from http.client import HTTPException as HTTPTransportError
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen
from fastapi import HTTPException
from qr_order.app import EXTRA_LINE, ORDER_LINE, Client, Settings, Orders, verify_api_version, verify_schema, verify_schema_document
from qr_order.catalogue import find_farnell
from scripts.import_components import ImportFailure


def write_schema(target, schema):
    file = NamedTemporaryFile(mode='w', encoding='utf-8', dir=target.parent, delete=False)
    temporary = Path(file.name)
    try:
        with file:
            json.dump(schema, file)
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)


def preflight(settings, client):
    if settings.dry_run or settings.schema is None:
        raise ImportFailure('Live configuratie en een OpenAPI-schemapad zijn vereist.')
    verify_api_version(client)
    schema = client.request('GET', 'schema/?format=json')
    verify_schema_document(schema)

    roles = client.request('GET', 'user/me/roles/')['roles']
    permissions = roles.get('purchase_order')
    if not isinstance(permissions, list) or 'add' not in permissions:
        raise ImportFailure('Het InvenTree-account mist het toevoegrecht voor bestellijsten.')

    supplier = find_farnell(client)
    if supplier is None:
        raise ImportFailure('Geen unieke actieve Farnell-leverancier.')
    Orders(settings, client).pending_po(supplier)

    if settings.schema == settings.database.parent / 'openapi-v570.json':
        write_schema(settings.schema, schema)
    else:
        verify_schema(settings.schema)
    print(f'PASS: API v570, OpenAPI-contract, toevoegrecht en Pending Farnell-PO (ID {settings.po}).')


def check_health(dry_run):
    with urlopen('http://127.0.0.1:8080/healthz', timeout=5) as response:
        health = json.load(response)
    if health.get('status') != 'ok' or health.get('dry_run') is not dry_run:
        raise ImportFailure(f'/healthz moet status ok en dry_run={str(dry_run).lower()} melden.')
    print(f'PASS: /healthz dry_run={str(dry_run).lower()}.')


def check(settings, client):
    orders = Orders(settings, client)
    if not settings.dry_run:
        raise ImportFailure('Controle vereist QR_DRY_RUN=true')
    schema = client.request('GET', 'schema/?format=json')
    target = settings.database.parent / 'openapi-v570.json'
    verify_schema_document(schema)
    write_schema(target, schema)
    _, link, po = orders.resolve('VIVES-000002')
    if link is None or link['SKU'] != '9339051' or po['reference'] != 'PO-0001':
        raise ImportFailure('Testcomponent of PO wijkt af')

    def snapshot():
        data = [client.request('GET', 'order/po/1/'), client.rows(f'{ORDER_LINE}?order=1&limit=100'),
                client.rows(f'{EXTRA_LINE}?order=1&limit=100')]
        return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()

    before = snapshot()
    result = orders.submit('VIVES-000002')
    if snapshot() != before:
        raise ImportFailure('PO of regels gewijzigd tijdens controle; onderzoek externe schrijvers')
    print('PASS: v570-contract, VIVES-000002, SKU, PO en dry-run; PO-snapshot ongewijzigd; status=' + result['state'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--preflight', action='store_true', help='Controleer de live configuratie met GET.')
    mode.add_argument('--health', choices=('live', 'dry-run'), help='Controleer de modus via /healthz.')
    args = parser.parse_args()
    try:
        if args.health:
            check_health(dry_run=args.health == 'dry-run')
            return 0
        settings = Settings.from_env()
        client = Client(settings.url, settings.token, read_only=True)
        (preflight if args.preflight else check)(settings, client)
    except (ImportFailure, HTTPException) as exc:
        detail = exc.detail if isinstance(exc, HTTPException) else str(exc)
        print(f'FAIL: {detail}', file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError, sqlite3.Error, HTTPTransportError):
        print('FAIL: controle niet geslaagd; controleer configuratie, bereikbaarheid en v570-contract. Geen secrets gelogd.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
