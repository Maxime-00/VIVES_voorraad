"""Catalogue rules shared by the QR webapp and label generator."""
import json
import os
import re
from decimal import Decimal, DecimalException


def valid_ipn(value):
    return isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_-]{1,64}', value) is not None


def find_farnell(client):
    matches = [
        row for row in client.rows('company/?limit=100')
        if row['name'].casefold() == 'farnell' and row.get('is_supplier') and row.get('active')
    ]
    return matches[0]['pk'] if len(matches) == 1 else None


def farnell_link(rows, part_pk, supplier_pk):
    matches = [
        row for row in rows
        if row['part'] == part_pk and row['supplier'] == supplier_pk
        and isinstance(row.get('SKU'), str) and row['SKU'].strip() and row.get('active', True)
    ]
    return matches[0] if len(matches) == 1 else None


def validate_quantities(default, overrides):
    if type(default) is not int or default <= 0:
        raise ValueError('QR_QUANTITY moet een positief geheel getal zijn.')
    if not isinstance(overrides, dict) or any(
        not valid_ipn(ipn) or type(quantity) is not int or quantity <= 0
        for ipn, quantity in overrides.items()
    ):
        raise ValueError('QR_QUANTITIES vereist geldige IPN-sleutels met positieve gehele aantallen.')


def load_quantities():
    try:
        default = int(os.getenv('QR_QUANTITY', '10'))
    except ValueError:
        raise ValueError('QR_QUANTITY moet een positief geheel getal zijn.') from None
    try:
        overrides = json.loads(os.getenv('QR_QUANTITIES') or '{}')
    except ValueError:
        raise ValueError('QR_QUANTITIES moet een JSON-object zijn.') from None
    validate_quantities(default, overrides)
    return default, overrides


class PackQuantityError(ValueError):
    pass


def pack_count(link, quantity):
    # PO line quantities are in packs. Prefer the API size converted to base units.
    size = link.get('pack_quantity_native', link.get('pack_quantity'))
    try:
        pack_size = Decimal(1) if size == '' else Decimal(str(size))
        if not pack_size.is_finite() or pack_size <= 0:
            raise ValueError
        packs, remainder = divmod(Decimal(quantity), pack_size)
    except (DecimalException, ValueError):
        raise PackQuantityError('Ongeldige Farnell-verpakkingsgrootte in InvenTree.') from None
    if remainder:
        raise PackQuantityError('Het ingestelde aantal past niet in volledige Farnell-verpakkingen.')
    return int(packs)
