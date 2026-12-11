# QR-aanvragen B303

Deze afzonderlijke FastAPI-app vervangt voor nieuwe QR-codes de oude Flask-flow.
De bestaande `inventree_qr_api.py` en Caddyfile zijn niet gewijzigd. De optionele
Docker-dry-runservices en HTTPS-procedure staan in [VM-dry-run](qr_vm_dry_run.md).
**De oude `/bestel/<id>`-route schrijft bij GET. Publiceer die niet voor deze flow.**

## Lokaal starten

```bash
python -m pip install -r requirements-qr.txt
python -m unittest discover -s tests -v
python -m uvicorn qr_order.app:create_app --factory --host 127.0.0.1 --port 8080 --no-access-log
```

Vul in de bestaande root `.env` `INVENTREE_SITE_URL`, `INVENTREE_API_TOKEN`,
`OPEN_PO_ID=1`, `QR_USERNAME`, `QR_PASSWORD`, `QR_DRY_RUN=true` en `QR_QUANTITY=10`
in. Bestaande procesvariabelen hebben voorrang. Het InvenTree-token blijft uitsluitend
op de server. Kies een sterk leerkrachtwachtwoord. HTTP Basic beschermt alle pagina's
en acties; gebruik HTTPS via de VM-reverseproxy vóór toegang vanaf telefoons.
Geen CORS inschakelen. De POST vereist een extra bevestigingsheader tegen CSRF.

Ga naar `/onderdeel/B303-002`, meld aan en bevestig. In dry-run worden alleen GETs
naar InvenTree gestuurd; er verschijnt een expliciete testmelding.
Scannen voert nooit een POST uit. `QR_QUANTITY` telt eenheden van het interne
onderdeel. De app gebruikt de Farnell-verpakkingsgrootte uit InvenTree en vereist
een geheel aantal verpakkingen. De bestelregel gebruikt dat aantal verpakkingen.
Bij SKU 9339051 komt de test met 10 eenheden overeen met 10 verpakkingen van elk
één exemplaar. Farnell-minima en bestelveelvouden zijn afzonderlijke voorwaarden
en moeten bij de beoordeling van de bestellijst worden gecontroleerd.
[InvenTree-documentatie over verpakkingsgroottes](https://docs.inventree.org/en/stable/purchasing/supplier/)

## QR-code

Genereer `data/b303-002-qr.png` met de HTTPS-app-URL die de telefoon kan bereiken.
Gebruik bij een VM-IP dezelfde waarde als `QR_BIND_IP` en poort 8443.

```bash
python scripts/generate_qr.py --base-url https://jullie-qr-host.example.org
```

Dit is de URL van de FastAPI-app, niet de InvenTree-URL. Geen credentials in QR-codes.

## OpenAPI v570 en eerste live test

Live mode vereist runtime API-versie 570 en een geëxporteerd JSON OpenAPI-schema
van de installatie via `QR_OPENAPI_FILE` (absoluut pad). De app controleert
GET-endpoints en schrijfvelden `order`, `part`, `quantity` en `merge_items`.
Afwijkingen blokkeren schrijven. InvenTree gebruikt de SupplierPart-PK voor
`part` op de bestelregel en statuscode 10 voor Pending.
[InvenTree order-API](https://docs.inventree.org/en/stable/api/schema/order/)

Nog nodig voor de eerste live test:

1. Exporteer/review het echte v570-schema en configureer `QR_OPENAPI_FILE`.
2. Host de app achter HTTPS; stel credentials en een permanent lokaal SQLite-pad in
   met `QR_DATABASE`. Mount deze directory persistent bij eventuele containerhosting.
3. Voer met `QR_DRY_RUN=true` een scan en bevestiging uit voor B303-002. Controleer
   naam, SKU 9339051, PO-0001, Farnell, Pending en bestemming B303 in InvenTree.
4. Schakel schrijven pas in na expliciete toestemming. Voor Docker Compose zijn
   zowel de override `-f docker-compose.yml -f deploy/compose.qr-live.yml` als
   `QR_DRY_RUN=false` nodig. De override gebruikt standaard
   `/state/openapi-v570.json`, het exportpad van `scripts.qr_vm_check`.
   Stel `QR_OPENAPI_FILE` alleen in als het schema op een ander leesbaar pad in
   de container staat. Gebruik een InvenTree-token met het recht om bestelregels
   toe te voegen. Controleer `dry_run: false` via `/healthz` vóór de eerste bevestiging.
5. Bevestig één keer en controleer handmatig dat er hoogstens één nieuwe regel is.
   Bestaande regels worden nooit verhoogd. De PO-status verandert niet.

## Gelijktijdigheid en herstel

Een unieke SQLite-sleutel `(PO, Part)` reserveert een aanvraag vóór de POST en werkt
over meerdere Uvicorn-processen met dezelfde lokale database. De app controleert
na de reservering opnieuw op bestaande regels en verifieert de PO-status en leverancier.
Als deze controles stoppen vóór de POST, geeft de app de reservering vrij.
Bij een timeout tijdens de POST blijft de reservering staan, ook na een herstart.
Een latere aanvraag controleert bestaande regels met GET. Bij een onzekere uitkomst
controleert de beheerder InvenTree vóór het eventueel vrijgeven van de reservering.
Verwijder het register niet bij herstarten. Dry-runs maken geen reservering.
Gebruik één gedeelde lokale SQLite-database voor alle workers; geen replicas met
afzonderlijke databases en geen SQLite op een netwerkschijf.

Een extern proces of handmatige gebruiker kan buiten dit register tegelijk de PO
wijzigen. InvenTree biedt hier geen door deze app bewezen atomair compare-and-create
contract. Spreek daarom af dat deze app de enige schrijver voor QR-aanvragen is.
Ook de Pending-status kan extern veranderen tussen controle en POST; de app controleert
opnieuw vlak vóór schrijven en verandert zelf nooit de status. Voor harde garanties
over andere schrijvers is een server-side InvenTree-transactie/plugin nodig.

Logs bevatten uitsluitend vaste foutteksten, geen credentials of API-response-inhoud.
Gebruik `--no-access-log` om IPN's buiten accesslogs te houden. Voor grotere uitrol:
individuele accounts/Authentik, rate limiting en afspraken over registerbeheer toevoegen.
Er is geen externe Farnell-bestelling of automatische PO-statusovergang geïmplementeerd.
