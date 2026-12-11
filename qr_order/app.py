"""QR requests: read-only by default; no purchase order status transitions."""
import hmac
import json
import logging
import os
import re
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from decimal import Decimal, DecimalException
from http.client import HTTPException as HTTPTransportError
from pathlib import Path
from urllib.parse import urlencode, urljoin

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from scripts.import_components import API, ImportFailure, ROOT, load_env

log = logging.getLogger('uvicorn.error.qr_order')


@dataclass
class Settings:
    url: str
    token: str
    username: str
    password: str
    po: int = 1
    dry_run: bool = True
    database: Path = ROOT / 'runtime/qr_requests.sqlite3'
    schema: Path | None = None
    quantity: int = 10

    @classmethod
    def from_env(cls):
        load_env()
        keys = ('INVENTREE_SITE_URL', 'INVENTREE_API_TOKEN', 'QR_USERNAME', 'QR_PASSWORD')
        if any(not os.getenv(k) for k in keys):
            raise RuntimeError('QR-configuratie ontbreekt; zie .env.example')
        mode = os.getenv('QR_DRY_RUN', 'true')
        if mode not in ('true', 'false'):
            raise RuntimeError('QR_DRY_RUN moet true of false zijn')
        return cls(*(os.environ[k] for k in keys), po=int(os.getenv('OPEN_PO_ID', '1')),
                   dry_run=mode == 'true', database=Path(os.getenv('QR_DATABASE', str(ROOT / 'runtime/qr_requests.sqlite3'))),
                   schema=Path(os.environ['QR_OPENAPI_FILE']) if os.getenv('QR_OPENAPI_FILE') else None,
                   quantity=int(os.getenv('QR_QUANTITY', '10')))


class Client(API):
    def __init__(self, url, token, read_only=True):
        super().__init__(url, token)
        self.read_only = read_only

    def request(self, method, path, payload=None):
        if self.read_only and method != 'GET':
            raise ImportFailure('Dry-run blokkeert schrijvende API-aanroep')
        return super().request(method, path, payload)

    def rows(self, path):
        records, seen = [], set()
        while path:
            if path in seen:
                raise ImportFailure('Paginatielus')
            seen.add(path)
            data = self.request('GET', path)
            if isinstance(data, list):
                return records + data
            records.extend(data['results'])
            path = urljoin(urljoin(self.base, path), data['next']) if data.get('next') else None
        return records


def verify_schema(schema):
    """Validate the exported installation schema before permitting any live POST."""
    if schema is None:
        raise HTTPException(503, 'Live aanvragen geblokkeerd: OpenAPI-schema ontbreekt.')
    try:
        doc = json.loads(schema.read_text(encoding='utf-8-sig'))
        operation = doc['paths']['/api/order/po-line/']['post']
        model = operation['requestBody']['content']['application/json']['schema']
        seen = set()
        while '$ref' in model:
            ref = model['$ref']
            if not isinstance(ref, str) or not ref.startswith('#/components/schemas/') or ref in seen:
                raise ValueError
            seen.add(ref)
            model = doc['components']['schemas'][ref.split('/')[-1]]
        fields = model['properties']
        expected = {'order': 'integer', 'part': 'integer', 'quantity': 'number', 'merge_items': 'boolean'}
        if any(fields[k].get('type') != v or fields[k].get('readOnly') for k, v in expected.items()):
            raise ValueError
        for path in ('/api/order/po/{id}/', '/api/order/po-line/', '/api/part/', '/api/company/part/', '/api/company/'):
            if 'get' not in doc['paths'][path]:
                raise ValueError
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise HTTPException(503, 'Live aanvragen geblokkeerd: OpenAPI-contract wijkt af.') from None


class Orders:
    def __init__(self, settings, client):
        self.settings, self.client = settings, client
        if settings.quantity <= 0 or settings.po <= 0:
            raise ValueError('Aantal en PO-ID moeten positief zijn')
        settings.database.parent.mkdir(parents=True, exist_ok=True)
        with self.db() as db:
            db.execute('CREATE TABLE IF NOT EXISTS requests (po INTEGER, part INTEGER, state TEXT, PRIMARY KEY(po, part))')

    @contextmanager
    def db(self):
        connection = sqlite3.connect(self.settings.database, timeout=30)
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def resolve(self, ipn):
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', ipn):
            raise HTTPException(400, 'Ongeldige onderdeelcode.')
        if str(self.client.request('GET', '').get('apiVersion')) != '570':
            raise HTTPException(503, 'InvenTree API-versie moet 570 zijn.')
        parts = [p for p in self.client.rows('part/?' + urlencode({'IPN': ipn, 'limit': 100})) if p['IPN'] == ipn]
        if len(parts) != 1 or not parts[0].get('active', False):
            raise HTTPException(404, 'Geen uniek actief onderdeel gevonden.')
        part = parts[0]
        suppliers = [s for s in self.client.rows('company/?limit=100') if s['name'].casefold() == 'farnell' and s.get('is_supplier') and s.get('active')]
        if len(suppliers) != 1:
            raise HTTPException(409, 'Geen unieke actieve Farnell-leverancier.')
        supplier = suppliers[0]
        links = [s for s in self.client.rows('company/part/?' + urlencode({'part': part['pk'], 'supplier': supplier['pk'], 'limit': 100}))
                 if s['part'] == part['pk'] and s['supplier'] == supplier['pk'] and s.get('SKU') and s.get('active', True)]
        if len(links) != 1:
            raise HTTPException(409, 'Geen unieke geldige Farnell SupplierPart; bestellen geblokkeerd.')
        return part, links[0], self.pending_po(supplier['pk'])

    def pending_po(self, supplier_pk):
        po = self.client.request('GET', f'order/po/{self.settings.po}/')
        if po.get('pk') != self.settings.po or po.get('status') != 10 or po.get('supplier') != supplier_pk:
            raise HTTPException(409, 'Bestellijst moet Pending zijn en bij Farnell horen.')
        return po

    def pack_count(self, link):
        # InvenTree stores PO line quantities in packs and exposes the pack size in base units.
        size = link.get('pack_quantity_native', link.get('pack_quantity'))
        try:
            pack_size = Decimal(1) if size == '' else Decimal(str(size))
            if not pack_size.is_finite() or pack_size <= 0:
                raise ValueError
            packs, remainder = divmod(Decimal(self.settings.quantity), pack_size)
        except (DecimalException, ValueError):
            raise HTTPException(409, 'Ongeldige Farnell-verpakkingsgrootte in InvenTree.') from None
        if remainder:
            raise HTTPException(409, 'Het ingestelde aantal past niet in volledige Farnell-verpakkingen.')
        return int(packs)

    def existing_line(self, part, link):
        lines = self.client.rows('order/po-line/?' + urlencode({'order': self.settings.po, 'limit': 100}))
        return any(line.get('order') == self.settings.po
                   and (line.get('part') == link['pk'] or line.get('internal_part') == part['pk'])
                   for line in lines)

    def submit(self, ipn):
        part, link, po = self.resolve(ipn)
        existing = {'message': 'Dit onderdeel staat al op de bestellijst.', 'state': 'existing'}
        if self.existing_line(part, link):
            return existing
        packs = self.pack_count(link)
        if self.settings.dry_run:
            log.info('QR dry-run voltooid; geen InvenTree-wijzigingen')
            return {'message': 'Dry-run geslaagd. Er is geen bestelregel toegevoegd.', 'state': 'dry-run', 'quantity': self.settings.quantity}
        verify_schema(self.settings.schema)
        # Persist intent BEFORE the network call. A timeout must never trigger a second POST.
        try:
            with self.db() as db:
                db.execute('INSERT INTO requests VALUES (?, ?, ?)', (self.settings.po, part['pk'], 'reserved'))
        except sqlite3.IntegrityError:
            return {'message': 'Er is al een aanvraag geregistreerd. Laat de beheerder zo nodig de bestellijst controleren.', 'state': 'reserved'}
        write_started = False
        try:
            if self.existing_line(part, link):
                return existing
            self.pending_po(po['supplier'])
            write_started = True
            try:
                line = self.client.request('POST', 'order/po-line/', {
                    'order': self.settings.po, 'part': link['pk'], 'quantity': packs, 'merge_items': False,
                })
                if not isinstance(line, dict) or not line.get('pk'):
                    raise ImportFailure('InvenTree bevestigt geen nieuwe bestelregel')
            except (ImportFailure, OSError, HTTPTransportError):
                log.warning('QR-aanvraag vereist handmatige controle')
                raise HTTPException(502, 'De uitkomst van de aanvraag is onzeker. Laat de beheerder de bestellijst controleren.') from None
        finally:
            if not write_started:
                with self.db() as db:
                    db.execute('DELETE FROM requests WHERE po=? AND part=?', (self.settings.po, part['pk']))
        with self.db() as db:
            db.execute('UPDATE requests SET state=? WHERE po=? AND part=?', ('sent', self.settings.po, part['pk']))
        return {'message': 'Bestelregel toegevoegd aan de interne bestellijst.', 'state': 'sent'}


def create_app(settings=None, client=None):
    settings = settings or Settings.from_env()
    orders = Orders(settings, client or Client(settings.url, settings.token, read_only=settings.dry_run))
    app = FastAPI(title='VIVES Aanvullen', docs_url=None, redoc_url=None, openapi_url=None)
    security = HTTPBasic()

    @app.get('/healthz')
    def health():
        return {'status': 'ok', 'dry_run': settings.dry_run}

    def authenticate(credentials: HTTPBasicCredentials = Depends(security)):
        user_ok = hmac.compare_digest(credentials.username.encode(), settings.username.encode())
        pass_ok = hmac.compare_digest(credentials.password.encode(), settings.password.encode())
        if not (user_ok and pass_ok):
            raise HTTPException(401, 'Aanmelden vereist.', headers={'WWW-Authenticate': 'Basic'})

    @app.middleware('http')
    async def headers(request, call_next):
        response = await call_next(request)
        response.headers.update({'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff',
                                 'Referrer-Policy': 'no-referrer', 'X-Frame-Options': 'DENY'})
        return response

    @app.exception_handler(ImportFailure)
    @app.exception_handler(HTTPTransportError)
    async def api_error(request, exc):
        log.warning('InvenTree-aanroep mislukt; geen response-inhoud gelogd')
        return JSONResponse({'detail': 'InvenTree is niet beschikbaar of weigert de aanvraag.'}, status_code=502)

    @app.exception_handler(sqlite3.Error)
    async def register_error(request, exc):
        log.warning('QR-aanvraagregister niet beschikbaar')
        return JSONResponse({'detail': 'Het aanvraagregister is niet beschikbaar. Laat de beheerder de bestellijst controleren.'},
                            status_code=503)

    @app.get('/onderdeel/{ipn}', response_class=HTMLResponse, dependencies=[Depends(authenticate)])
    def page(ipn: str):
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', ipn):
            raise HTTPException(400, 'Ongeldige onderdeelcode.')
        return (Path(__file__).parent / 'index.html').read_text(encoding='utf-8')

    @app.get('/api/onderdeel/{ipn}', dependencies=[Depends(authenticate)])
    def details(ipn: str):
        part, link, po = orders.resolve(ipn)
        return {'name': part['name'], 'description': part['description'], 'sku': link['SKU'],
                'quantity': settings.quantity, 'packs': orders.pack_count(link),
                'dry_run': settings.dry_run, 'reference': po['reference']}

    @app.post('/api/onderdeel/{ipn}/aanvragen', dependencies=[Depends(authenticate)])
    def submit(ipn: str, request: Request):
        # Cross-origin forms cannot supply this header; CORS is intentionally disabled.
        if request.headers.get('X-QR-Confirm') != 'yes':
            raise HTTPException(403, 'Bevestiging via de webpagina vereist.')
        return orders.submit(ipn)

    return app
