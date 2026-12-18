# VIVES_voorraad
Project voor Netwerk Experience '26-'27

## QR-bestelautomatisering (FastAPI)

De QR-bestelapp is uitgerold op de VIVES-VM. De VM-configuratie is gecontroleerd,
de dry-run met een telefoon is geslaagd en een bevestigde live aanvraag heeft
een bestelregel toegevoegd in InvenTree. De QR-labels op de VM zijn vernieuwd
voor de `VIVES-`-artikelcodes.

Zie de [QR-handleiding](docs/qr_order_system.md) voor installatie, labels en
het herhalen van de live test.
De app gebruikt IPN-URLs en vraagt expliciete bevestiging. Standaard draait de
app in dry-runmodus.
De [VM-dry-runprocedure](docs/qr_vm_dry_run.md) beschrijft hoe je de test via
Docker en HTTPS herhaalt.

### QR-web opnieuw uitrollen

Voer vanuit de bestaande VM-checkout met hetzelfde Compose-project uit.
InvenTree en de QR-proxy moeten al draaien. Behoud de bestaande `.env` met
`QR_USERNAME`, `QR_PASSWORD` en een `INVENTREE_API_TOKEN` van een account dat
bestelregels mag toevoegen. Gebruik de interne ID van de bedoelde Pending
Farnell-bestellijst. Voor PO-0001 is dat ID 1.

```bash
bash scripts/deploy-qr.sh --po-id 1
```

Het script valideert de Compose-configuratie en controleert met GET de API-versie,
het actuele OpenAPI-contract, het toevoegrecht en de geselecteerde bestellijst.
Daarna vervangt het alleen `qr-web` en controleert het of `/healthz` live mode
meldt. Bij een mislukte live start of gezondheidscontrole schakelt het terug
naar dry-run. De bestaande volumes, inclusief het aanvraagregister, blijven in gebruik.
[InvenTree API-rechten](https://docs.inventree.org/en/stable/api/#user-roles)

Gebruik de expliciete testmodus om de webapp te herbouwen en in dry-run te starten.

```bash
bash scripts/deploy-qr.sh --dry-run
```

## Documentatie

- [QR-bestelsysteem](docs/qr_order_system.md): labels, generatie, live-test en herstel.
- [VM-dry-run](docs/qr_vm_dry_run.md): Docker/HTTPS-uitrol zonder bestaande services te herstarten.
- [Fysieke werking](docs/fysieke_werking.md): bakjes met QR-codes in de oranje kast (B303).
- [Authentik identity-lab](docs/authentik.md): authentik-stack met OIDC-client, los van de QR-flow.
- [AI Search](docs/ai_search.md): installatie en configuratie van de InvenTree-zoekplugin met Qwen.
- [Onderdelencategorieën](docs/Parts.md): categorieën voor de voorraad, met reeds bekende modellen en specificaties.
- [Onderdeelfoto's](docs/screenshots/parts/): originele foto's met beschrijvende bestandsnamen.

## Projectstructuur

```text
VIVES_voorraad/
├── docker-compose.yml          # InvenTree-stack + optionele qr-dry-run-services
├── deploy/
│   ├── compose.qr-live.yml     # Live-override voor qr-web (na toestemming)
│   └── Caddyfile.qr            # TLS-proxy voor qr-web (TCP 8443)
├── Caddyfile                   # Bestaande Caddy-config, ongewijzigd
├── Dockerfile.qr               # Bouw van de qr-web-image
├── README.md
├── .env.example
├── requirements-qr.txt         # FastAPI/uvicorn/httpx/qrcode voor qr_order
├── requirements-labels.txt     # inclusief -r requirements-qr.txt + testdeps
├── qr_order/                   # FastAPI QR-bestelapp
│   ├── app.py                  # factory, health, onderdeel-pagina's, POST-aanvraag
│   ├── catalogue.py            # InvenTree-cataloguslees
│   └── index.html
├── data/
│   ├── vives_components.csv    # 50 catalogusregels VIVES-000001..50
│   └── vives_ipn_mapping.csv   # oude->nieuwe IPN's, voor naslag
├── scripts/
│   ├── import_components.py    # CSV-import naar InvenTree (dry-run/apply)
│   ├── generate_qr.py          # QR-labels (PNG + optioneel A4-PDF)
│   └── qr_vm_check.py          # read-only VM-/contractcheck binnen qr-web
├── tests/                      # unittest-suite (47 tests)
├── authentik/                  # identity-lab, onafhankelijk van de QR-flow
│   ├── docker-compose.yml
│   └── oidc-client/app.py
└── docs/
    ├── Parts.md
    ├── component_verification.md
    ├── qr_order_system.md
    ├── qr_vm_dry_run.md
    ├── fysieke_werking.md
    ├── authentik.md
    └── screenshots/parts/
```

## Componentenimport VIVES

Bij API-fouten toont het script de methode, het endpoint, de HTTP-status en een
vaste, veilige classificatie van de response. Met `--verbose` zie je ook geslaagde
requests. Headers, tokens, willekeurige querywaarden en ruwe response-inhoud
worden nooit gelogd. Alleen numerieke paginatieparameters worden zichtbaar gemaakt.
Een GET verstuurt geen body en geen Content-Type-header.

Ook InvenTree v2-tokens gebruiken `Authorization: Token <volledig token>`:
zet in `.env` alleen het volledige token, zonder `Token `-prefix. Het script kapt
tokens niet af en converteert ze niet. Zie de officiële
[authenticatiedocumentatie](https://docs.inventree.org/en/stable/api/).
Een HTTP 400 is op zichzelf onvoldoende om authenticatie, Host-validatie of
queryvalidatie als oorzaak aan te wijzen; gebruik de nieuwe foutmelding.

De importer gebruikt de standaardbibliotheek van Python 3.10 of hoger. Voor
QR-labels en de volledige testsuite installeer je `requirements-labels.txt`.
`Dockerfile.qr` installeert `requirements-qr.txt` voor de QR-webapp.

```bash
python -m venv .venv
```

Kopieer `.env.example` naar `.env` en vul `INVENTREE_SITE_URL` (VM-URL) en
`INVENTREE_API_TOKEN` in. Als `.env` al bestaat voor Docker, voeg alleen deze
twee variabelen toe: overschrijf de bestaande instellingen niet. Omgevingsvariabelen
hebben voorrang op `.env`. Gebruik HTTPS voor de tokenverbinding buiten een vertrouwd netwerk.

```bash
# Zonder VM: planning tegen een lege catalogus, geen databasecontrole
python scripts/import_components.py --offline --limit 2
# Met VM: alleen GET/OPTIONS, standaard geen wijzigingen
python scripts/import_components.py --limit 2
python scripts/import_components.py --limit 2 --verbose
# Alleen na expliciete toestemming voor databasewijzigingen:
python scripts/import_components.py --apply --limit 2
python scripts/import_components.py --apply
python -m pip install -r requirements-labels.txt
python -m unittest discover -s tests -v
```

Met `--csv pad/naar/catalogus.csv` kan een andere catalogus worden geïmporteerd.
De volledige CSV wordt gevalideerd vóór `--limit` wordt toegepast.
UTF-8, komma als scheidingsteken; SKU en IPN blijven tekst. De 50 Parts in
`data/vives_components.csv` hebben IPN's `VIVES-000001` t/m `VIVES-000050`.
De kolom `category` bevat het volledige categoriepad onder Electronics;
de importer hergebruikt of maakt elke laag van dat pad. Farnell is een actieve Company met
`is_supplier=true`; alleen geverifieerde SKU's krijgen een SupplierPart.
Fabrikant/MPN blijven in de CSV en in de SupplierPart-beschrijving bewaard.
De CSV-importer maakt geen aparte ManufacturerParts of barcodekoppelingen aan.
De aanvullende kolommen `ean`, `identification_status` en `farnell_candidate`
dienen als exportgegevens. Bij de VM-migratie op 11 december 2026 zijn wel
15 ManufacturerParts en twee EAN-koppelingen aangemaakt. De negen bestaande
Farnell SupplierParts zijn behouden en drie modelmatches zijn toegevoegd.
De lege voorraadlocaties B303 en A308 zijn onafhankelijk van de artikelcodes.
Zie [Parts.md](docs/Parts.md) voor de huidige indeling en
`data/vives_ipn_mapping.csv` voor de overgang van oude naar nieuwe IPN's.

Op 18 december 2026 zijn 34 voorlopige catalogusvarianten toegevoegd, waardoor
de huidige CSV 46 geverifieerde Farnell-ordercodes bevat. De kolom `provisional`
en de identificatiestatus maken duidelijk dat een gekozen bestelvariant nog
geen bevestiging van het fysiek aanwezige model is. Bron-URL's staan in
`evidence_url`. De nieuwe aanvraaghoeveelheden staan in
`deploy/qr-quantities.vives.json`: één exemplaar per nieuwe variant, of acht
AA-batterijen als één leverancierspak. Deze zijn op de VM ingesteld via
`QR_QUANTITIES`; het JSON-bestand wordt niet automatisch door de app geladen.
Zie [de controle en gekozen Raspberry Pi-varianten](docs/component_verification.md).

Identiteit: Part op IPN, categorie op naam + parent, Company op naam
(hoofdletterongevoelig), SupplierPart op supplier + SKU. Bestaande records worden
hergebruikt; dubbele matches of conflicterende koppelingen stoppen de import.
Het script werkt bestaande beschrijvingen en productgegevens niet automatisch bij.
Ontbrekende SKU's worden overgeslagen, terwijl de Part wel wordt aangemaakt.
Alle lijstpagina's worden opgehaald om duplicaten buiten de eerste pagina te vinden.

De importer verwacht API-versie 570 en controleert vóór de import de POST-velden
via OPTIONS. Controleer bij een nieuwe installatie of API-wijziging het
OpenAPI-schema op `/api/schema/` en voer een import-dry-run uit vóór `--apply`.
Zie de [InvenTree API-documentatie](https://docs.inventree.org/en/stable/api/schema/company/).

Bij de VIVES-migratie op 11 december 2026 zijn de geïnstalleerde API-versie 570,
het OpenAPI-contract en de QR-configuratie op de VM gecontroleerd. De 47 tests
zijn geslaagd in een afzonderlijke tijdelijke Python-omgeving. De QR-routes voor
de VIVES-IPN's zijn met GET gecontroleerd; er zijn geen bestelregels toegevoegd.
InvenTree controleert voortaan het formaat `VIVES-` plus zes cijfers en weigert
dubbele IPN's. De volgende vrije code is `VIVES-000051`; toekenning blijft handmatig.

Voer één importer tegelijk uit. De API-aanroepen vormen geen database-transactie:
bij een fout kunnen eerdere records al bestaan. Herstarten hergebruikt die records.
POST-aanroepen worden niet automatisch opnieuw geprobeerd. Bij een timeout eerst
een dry-run uitvoeren om de serverstatus te controleren. Fouten geven exitcode 1.
Voorraad, Purchase Orders en bestellingen worden niet aangeraakt.

Voor toekomstige QR-automatisering: gebruik de IPN als stabiele externe sleutel,
zoek daarmee de Part en vervolgens supplier + SKU om de SupplierPart-PK te vinden.
Een lege SKU blokkeert bestellen. Een set jumperdraden telt als één cataloguseenheid;
het aantal draden in die set is niet de SupplierPart-pack_quantity.
De koppeling met Pending Purchase Orders valt buiten deze importer.

Bronnen, verpakking en openstaande gegevens: [verificatierapport](docs/component_verification.md).

## InvenTree-server (Docker)

De InvenTree-server zelf draait op de Ubuntu-VM (`10.20.225.76`) als Docker-stack
(zie `docker-compose.yml`). De componenten:

| Dienst             | Image                        | Functie                                   |
| ------------------ | ---------------------------- | ----------------------------------------- |
| `inventree-db`     | `postgres:16`                | Database                                  |
| `inventree-cache`  | `redis:7-alpine`             | Cache                                     |
| `inventree-server` | `inventree/inventree:stable` | Webserver (intern op poort 8000)          |
| `inventree-worker` | `inventree/inventree:stable` | Achtergrondtaken (`invoke worker`)        |
| `inventree-proxy`  | `caddy:2-alpine`             | Reverse proxy; publiceert poort **8000**  |

Poortstructuur: apparaten op het lokaal netwerk bereiken de server op
`http://10.20.225.76:8000`. Caddy publiceert hostpoort 8000 en stuurt verkeer
door naar de webserver (intern poort 8000); `/static/*` en `/media/*` worden
door Caddy rechtstreeks geserveerd (zie `Caddyfile`). De firewall van de VM
moet poort 8000 openzetten voor lokaal netwerkverkeer.

Opstarten op de VM:

```bash
docker compose up -d
docker compose ps
```

Alle persistente data (database, media, static) staat in het volume
`/opt/inventree/data` (`INVENTREE_EXT_VOLUME` in `.env`).

De Base URL in InvenTree (`INVENTREE_BASE_URL` onder Instellingen) volgt
automatisch `INVENTREE_SITE_URL` uit `.env` en is daardoor read-only. Om de
URL te veranderen: `INVENTREE_SITE_URL` aanpassen in `.env` en daarna
`docker compose up -d` draaien.

Met **AI Search** zoek je in het InvenTree-menu naar onderdelen in gewone taal. Qwen vertaalt je vraag naar zoektermen. Elk resultaat opent rechtstreeks het tabblad **Details** van het onderdeel. Zie de [installatiehandleiding](docs/ai_search.md) om de plugin in te schakelen.

## Authentik SSO (Single Sign-On)

Authentik draait als aparte Docker-stack in `authentik/` en voorziet SSO voor InvenTree.

### Services

| Dienst | Poort | Functie |
| --- | --- | --- |
| `authentik-server` | 9000 (HTTP), 9443 (HTTPS) | Authentik webserver en API |
| `authentik-worker` | intern | Achtergrondtaken |
| `authentik-postgresql` | intern | Database voor Authentik |
| `authentik-oidc-client` | 8089 → 8080 | Test-client voor OIDC-flow |

### Opstarten

```bash
cd authentik
docker compose up -d
docker compose ps
```

Wacht tot alle services gezond zijn voordat InvenTree gestart wordt.

### InvenTree configuratie

Voeg toe aan de root `.env`:

```bash
INVENTREE_SOCIAL_BACKENDS=allauth.socialaccount.providers.openid_connect
INVENTREE_SOCIAL_PROVIDERS={"openid_connect": {"APPS": [{"provider_id": "authentik", "name": "Authentik", "client_id": "<CLIENT_ID>", "secret": "<CLIENT_SECRET>", "settings": {"server_url": "http://10.20.225.76:9000/application/o/inventree/", "fetch_userinfo": true}}]}}
```

Vervang `<CLIENT_ID>` en `<CLIENT_SECRET>` door de waarden uit Authentik:
1. Log in op Authentik: `http://10.20.225.76:9000`
2. Ga naar **Applications** → **inventree** → **Providers**
3. Kopieer **Client ID** en **Client Secret**

### Testen

Test of Authentik bereikbaar is vanaf de InvenTree-server:

```bash
docker exec inventree-server python3 -c "
import requests
r = requests.get('http://10.20.225.76:9000/application/o/inventree/.well-known/openid-configuration', timeout=5)
print('Status:', r.status_code)
"
```

De OpenID configuration moet bereikbaar zijn met HTTP 200. Op de login-pagina van InvenTree (`http://10.20.225.76:8000/web/login`) verschijnt nu een "Authentik"-knop.
