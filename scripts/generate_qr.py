"""Generate PNG labels and optional A4 sheets using only catalogue GET requests."""
import argparse
import os
import sys
from collections import Counter, defaultdict
from http.client import HTTPException as HTTPTransportError
from importlib.resources import files
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from xml.sax.saxutils import escape

import qrcode
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import KeepInFrame, Paragraph

from qr_order.app import Client
from qr_order.catalogue import PackQuantityError, farnell_link, find_farnell, load_quantities, pack_count, valid_ipn
from scripts.import_components import ImportFailure, load_env


def validate_base_url(base_url):
    try:
        url = urlsplit(base_url or '')
        url.port
    except ValueError:
        raise ValueError('Gebruik de HTTP(S)-origin van de QR-webapp.') from None
    if (url.scheme not in ('http', 'https') or not url.hostname or url.path not in ('', '/')
            or any(c in base_url for c in '@?#\\%') or any(c.isspace() or ord(c) < 32 for c in base_url)):
        raise ValueError('Gebruik de HTTP(S)-origin van de QR-webapp zonder credentials, pad, query of fragment.')
    return base_url.rstrip('/')


def qr_destination(base_url, ipn):
    if not valid_ipn(ipn):
        raise ValueError('Ongeldige IPN voor de QR-webapp.')
    return f'{validate_base_url(base_url)}/onderdeel/{ipn}'


def select_parts(client, ipn=None):
    if ipn is not None and not valid_ipn(ipn):
        raise ValueError('Ongeldige IPN voor de QR-webapp.')
    query = {'limit': 100} if ipn is None else {'IPN': ipn, 'limit': 100}
    rows = client.rows('part/?' + urlencode(query))
    if ipn is None:
        matches = [row for row in rows
                   if isinstance(row.get('IPN'), str) and row['IPN'].upper().startswith('VIVES-')]
    else:
        matches = [row for row in rows if row.get('IPN') == ipn]
    parts = [row for row in matches if row.get('active') and valid_ipn(row['IPN'])]
    counts = Counter(row['IPN'].casefold() for row in matches)
    if any(counts[row['IPN'].casefold()] != 1 for row in parts):
        raise ImportFailure('Dubbele IPN in de selectie. Controleer de onderdelen in InvenTree.')
    if not parts:
        raise ImportFailure('Geen actieve onderdelen met een geldige IPN gevonden.')
    return sorted(parts, key=lambda row: row['IPN'].casefold())


def supplier_warnings(client, parts, default, overrides):
    supplier = find_farnell(client)
    links_by_part = defaultdict(list)
    if supplier is not None:
        filters = {'supplier': supplier, 'limit': 100}
        if len(parts) == 1:
            filters['part'] = parts[0]['pk']
        for link in client.rows('company/part/?' + urlencode(filters)):
            links_by_part[link['part']].append(link)
    warnings = []
    for part in parts:
        ipn = part['IPN']
        link = farnell_link(links_by_part[part['pk']], part['pk'], supplier)
        if link is None:
            warnings.append(f'{ipn}: geen unieke geldige Farnell SupplierPart.')
            continue
        try:
            pack_count(link, overrides.get(ipn, default))
        except PackQuantityError as exc:
            warnings.append(f'{ipn}: {exc}')
    return warnings


def draw_text(page, value, x, top, width, height, font, size):
    style = ParagraphStyle('label', fontName=font, fontSize=size, leading=size * 1.18)
    text = KeepInFrame(width, height, [Paragraph(escape(value), style)], mode='shrink')
    _, text_height = text.wrapOn(page, width, height)
    text.drawOn(page, x, top - text_height)


def write_pdf(path, labels):
    fonts = files('reportlab').joinpath('fonts')
    pdfmetrics.registerFont(TTFont('Vera', str(fonts.joinpath('Vera.ttf'))))
    pdfmetrics.registerFont(TTFont('Vera-Bold', str(fonts.joinpath('VeraBd.ttf'))))
    page_width, page_height = A4
    margin, gutter = 9 * mm, 4 * mm
    width = (page_width - 2 * margin - gutter) / 2
    height = (page_height - 2 * margin - 4 * gutter) / 5
    page = Canvas(str(path), pagesize=A4)
    page.setTitle('VIVES Technologie - QR-labels')
    for index, (part, png_path) in enumerate(labels):
        if index and index % 10 == 0:
            page.showPage()
        row, col = divmod(index % 10, 2)
        x = margin + col * (width + gutter)
        top = page_height - margin - row * (height + gutter)
        y = top - height
        page.setStrokeColor(colors.HexColor('#87919a'))
        page.setLineWidth(0.5)
        page.rect(x, y, width, height)
        page.setFillColor(colors.HexColor('#172c3e'))
        page.setFont('Vera-Bold', 11)
        left = x + 5 * mm
        page.drawString(left, top - 8 * mm, 'VIVES Technologie')
        size = 34 * mm
        qr_left = x + width - size - 3 * mm
        text_width = qr_left - left - 2 * mm
        draw_text(page, part['name'], left, top - 13 * mm, text_width, 16 * mm, 'Vera-Bold', 11)
        draw_text(page, part['IPN'], left, top - 30 * mm, text_width, 7 * mm, 'Vera', 9)
        draw_text(page, 'Scan om materiaal aan te vullen', left, top - 39 * mm,
                  text_width, 8 * mm, 'Vera', 8)
        page.drawImage(str(png_path), qr_left, y + (height - size) / 2, size, size)
    page.save()


def generate_labels(client, base_url, ipn, output_dir, pdf, default, overrides):
    base_url = validate_base_url(base_url)
    if pdf is not None and pdf.suffix.lower() != '.pdf':
        raise ValueError('Het pad voor het A4-blad moet eindigen op .pdf.')
    parts = select_parts(client, ipn)
    warnings = supplier_warnings(client, parts, default, overrides)
    output_dir.mkdir(parents=True, exist_ok=True)
    labels = []
    for part in parts:
        path = output_dir / f"{part['IPN']}-qr.png"
        image = qrcode.make(qr_destination(base_url, part['IPN']))
        image.save(path)
        labels.append((part, path))
    if pdf is not None:
        pdf.parent.mkdir(parents=True, exist_ok=True)
        write_pdf(pdf, labels)
    return len(labels), warnings


def main(argv=None):
    parser = argparse.ArgumentParser(description='Genereer QR-labels vanuit de InvenTree-catalogus.')
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument('--ipn', help='Exacte IPN van één onderdeel')
    selection.add_argument('--vives', action='store_true', help='Alle actieve VIVES-onderdelen')
    parser.add_argument('--base-url', help='HTTP(S)-origin van de QR-webapp. Standaard QR_BASE_URL.')
    parser.add_argument('--output-dir', type=Path, default=Path('data/qr-labels'))
    parser.add_argument('--pdf', type=Path, help='Maak ook een printbaar A4-blad op dit pad')
    args = parser.parse_args(argv)
    try:
        load_env()
        url, token = os.getenv('INVENTREE_SITE_URL'), os.getenv('INVENTREE_API_TOKEN')
        if not url or not token:
            raise ImportFailure('Stel INVENTREE_SITE_URL en INVENTREE_API_TOKEN in.')
        default, overrides = load_quantities()
        count, warnings = generate_labels(
            Client(url, token, read_only=True), args.base_url or os.getenv('QR_BASE_URL'),
            args.ipn, args.output_dir, args.pdf, default, overrides,
        )
    except (ImportFailure, ValueError) as exc:
        print(f'Fout: {exc}', file=sys.stderr)
        return 1
    except HTTPTransportError:
        print('Fout: de InvenTree-response kon niet worden gelezen.', file=sys.stderr)
        return 1
    except OSError:
        print('Fout: de configuratie of het uitvoerbestand kon niet worden geopend.', file=sys.stderr)
        return 1
    for warning in warnings:
        print(f'Waarschuwing: {warning}', file=sys.stderr)
    print(f'{count} PNG-label(s) gegenereerd. Aandachtspunten voor bestellen: {len(warnings)}.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
