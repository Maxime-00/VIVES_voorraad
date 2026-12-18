"""QR requests: read-only by default; no purchase order status transitions."""
import hmac
import json
import logging
import os
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass, field
from http.client import HTTPException as HTTPTransportError
from pathlib import Path
from urllib.parse import urlencode, urljoin

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from qr_order.catalogue import (
    PackQuantityError, farnell_link, find_farnell, load_quantities, pack_count,
    valid_ipn, validate_quantities,
)
from scripts.import_components import API, ImportFailure, ROOT, load_env

log = logging.getLogger('uvicorn.error.qr_order')
ORDER_LINE = 'order/po-line/'
EXTRA_LINE = 'order/po-extra-line/'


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
    quantities: dict[str, int] = field(default_factory=dict)

    @classmethod
    def from_env(cls):
        load_env()
        keys = ('INVENTREE_SITE_URL', 'INVENTREE_API_TOKEN', 'QR_USERNAME', 'QR_PASSWORD')
        if any(not os.getenv(k) for k in keys):
            raise RuntimeError('QR-configuratie ontbreekt; zie .env.example')
        mode = os.getenv('QR_DRY_RUN', 'true')
        if mode not in ('true', 'false'):
            raise RuntimeError('QR_DRY_RUN moet true of false zijn')
        default, overrides = load_quantities()
        return cls(*(os.environ[k] for k in keys), po=int(os.getenv('OPEN_PO_ID', '1')),
                   dry_run=mode == 'true', database=Path(os.getenv('QR_DATABASE', str(ROOT / 'runtime/qr_requests.sqlite3'))),
                   schema=Path(os.environ['QR_OPENAPI_FILE']) if os.getenv('QR_OPENAPI_FILE') else None,
                   quantity=default, quantities=overrides)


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
    except (OSError, ValueError):
        raise HTTPException(503, 'Live aanvragen geblokkeerd: OpenAPI-schema onleesbaar.') from None
    verify_schema_document(doc)


def verify_schema_document(doc):
    try:
        paths = doc['paths']
        for endpoint, expected in (
            (ORDER_LINE, {'order': 'integer', 'part': 'integer', 'quantity': 'number', 'merge_items': 'boolean'}),
            (EXTRA_LINE, {'order': 'integer', 'quantity': 'number', 'reference': 'string', 'description': 'string'}),
        ):
            operations = paths[f'/api/{endpoint}']
            model = operations['post']['requestBody']['content']['application/json']['schema']
            seen = set()
            while '$ref' in model:
                ref = model['$ref']
                if not isinstance(ref, str) or not ref.startswith('#/components/schemas/') or ref in seen:
                    raise ValueError
                seen.add(ref)
                model = doc['components']['schemas'][ref.split('/')[-1]]
            fields = model['properties']
            if 'get' not in operations or any(
                fields[key].get('type') != value or fields[key].get('readOnly') for key, value in expected.items()
            ):
                raise ValueError
        for path in ('/api/order/po/{id}/', '/api/part/', '/api/company/part/', '/api/company/'):
            if 'get' not in paths[path]:
                raise ValueError
    except (ValueError, KeyError, TypeError, AttributeError):
        raise HTTPException(503, 'Live aanvragen geblokkeerd: OpenAPI-contract wijkt af.') from None


def verify_api_version(client):
    if str(client.request('GET', '').get('apiVersion')) != '570':
        raise HTTPException(503, 'InvenTree API-versie moet 570 zijn.')


class Orders:
    def __init__(self, settings, client):
        self.settings, self.client = settings, client
        validate_quantities(settings.quantity, settings.quantities)
        if settings.po <= 0:
            raise ValueError('PO-ID moet positief zijn')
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
        if not valid_ipn(ipn):
            raise HTTPException(400, 'Ongeldige onderdeelcode.')
        verify_api_version(self.client)
        parts = [p for p in self.client.rows('part/?' + urlencode({'IPN': ipn, 'limit': 100})) if p['IPN'] == ipn]
        if len(parts) != 1 or not parts[0].get('active', False):
            raise HTTPException(404, 'Geen uniek actief onderdeel gevonden.')
        part = parts[0]
        supplier_pk = find_farnell(self.client)
        if supplier_pk is None:
            raise HTTPException(409, 'Geen unieke actieve Farnell-leverancier.')
        rows = self.client.rows('company/part/?' + urlencode({'part': part['pk'], 'supplier': supplier_pk, 'limit': 100}))
        link = farnell_link(rows, part['pk'], supplier_pk)
        return part, link, self.pending_po(supplier_pk)

    def pending_po(self, supplier_pk):
        po = self.client.request('GET', f'order/po/{self.settings.po}/')
        if po.get('pk') != self.settings.po or po.get('status') != 10 or po.get('supplier') != supplier_pk:
            raise HTTPException(409, 'Bestellijst moet Pending zijn en bij Farnell horen.')
        return po

    def existing_line(self, part, link):
        query = urlencode({'order': self.settings.po, 'limit': 100})
        lines = self.client.rows(f'{ORDER_LINE}?{query}')
        if any(line.get('order') == self.settings.po and (
            line.get('internal_part') == part['pk'] or (link is not None and line.get('part') == link['pk'])
        ) for line in lines):
            return True
        extra_lines = self.client.rows(f'{EXTRA_LINE}?{query}')
        return any(line.get('order') == self.settings.po and line.get('reference') == part['IPN']
                   for line in extra_lines)

    def submit(self, ipn):
        part, link, po = self.resolve(ipn)
        existing = {'message': 'Dit onderdeel staat al op de bestellijst.', 'state': 'existing'}
        if self.existing_line(part, link):
            return existing
        quantity = self.settings.quantities.get(ipn, self.settings.quantity)
        if link is None:
            endpoint = EXTRA_LINE
            payload = {'order': self.settings.po, 'quantity': quantity, 'reference': ipn,
                       'description': f'Leverancier te bepalen — {part["name"]}'[:250]}
            message = 'Toegevoegd als extra regel. De leverancier moet nog worden bepaald.'
        else:
            endpoint = ORDER_LINE
            payload = {'order': self.settings.po, 'part': link['pk'],
                       'quantity': pack_count(link, quantity), 'merge_items': False}
            message = 'Bestelregel toegevoegd aan de interne bestellijst.'
        if self.settings.dry_run:
            log.info('QR dry-run voltooid; geen InvenTree-wijzigingen')
            return {'message': 'Dry-run geslaagd. Er is geen bestelregel toegevoegd.', 'state': 'dry-run', 'quantity': quantity}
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
                line = self.client.request('POST', endpoint, payload)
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
        return {'message': message, 'state': 'sent'}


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

    @app.exception_handler(PackQuantityError)
    async def pack_error(request, exc):
        return JSONResponse({'detail': str(exc)}, status_code=409)

    @app.get('/onderdeel/{ipn}', response_class=HTMLResponse, dependencies=[Depends(authenticate)])
    def page(ipn: str):
        if not valid_ipn(ipn):
            raise HTTPException(400, 'Ongeldige onderdeelcode.')
        return (Path(__file__).parent / 'index.html').read_text(encoding='utf-8')

    @app.get('/api/onderdeel/{ipn}', dependencies=[Depends(authenticate)])
    def details(ipn: str):
        part, link, po = orders.resolve(ipn)
        quantity = settings.quantities.get(ipn, settings.quantity)
        return {'name': part['name'], 'description': part['description'], 'sku': link['SKU'] if link else None,
                'quantity': quantity, 'packs': pack_count(link, quantity) if link else None,
                'dry_run': settings.dry_run, 'reference': po['reference']}

    @app.post('/api/onderdeel/{ipn}/aanvragen', dependencies=[Depends(authenticate)])
    def submit(ipn: str, request: Request):
        # Cross-origin forms cannot supply this header; CORS is intentionally disabled.
        if request.headers.get('X-QR-Confirm') != 'yes':
            raise HTTPException(403, 'Bevestiging via de webpagina vereist.')
        return orders.submit(ipn)

    return app
