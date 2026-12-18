# QR-aanvragen en labels

De QR-app is in gebruik op de VIVES-VM. Een scan met bevestiging is geslaagd in
dry-run. Bij de live test is een bestelregel toegevoegd in InvenTree. De
QR-labels op de VM zijn vernieuwd voor de `VIVES-`-artikelcodes.

QR-labels openen de FastAPI-route `/onderdeel/<IPN>`. De optionele
Docker-dry-runservices en HTTPS-procedure staan in [VM-dry-run](qr_vm_dry_run.md).

## Lokaal starten

```bash
python -m pip install -r requirements-labels.txt
python -m unittest discover -s tests -v
python -m uvicorn qr_order.app:create_app --factory --host 127.0.0.1 --port 8080 --no-access-log
```

Vul in de bestaande root `.env` `INVENTREE_SITE_URL`, `INVENTREE_API_TOKEN`,
`OPEN_PO_ID=1`, `QR_USERNAME`, `QR_PASSWORD`, `QR_DRY_RUN=true` en `QR_QUANTITY=10`
in. Bestaande procesvariabelen hebben voorrang. Het InvenTree-token blijft uitsluitend
op de server. Kies een sterk leerkrachtwachtwoord. HTTP Basic beschermt alle pagina's
en acties; gebruik HTTPS via de VM-reverseproxy vóór toegang vanaf telefoons.
Geen CORS inschakelen. De POST vereist een extra bevestigingsheader tegen CSRF.

Ga naar `/onderdeel/VIVES-000002`, meld aan en bevestig. In dry-run worden alleen GETs
naar InvenTree gestuurd; er verschijnt een expliciete testmelding.
Scannen voert nooit een POST uit. `QR_QUANTITY` telt eenheden van het interne
onderdeel en is standaard 10. Voeg optioneel een JSON-object toe aan de bestaande
`.env` om aantallen per exacte IPN in te stellen.

```dotenv
QR_QUANTITIES='{"VIVES-000002":20,"VIVES-000004":5}'
```

Elke waarde moet een positief geheel getal zijn. Zowel de webapp als de
generator lezen dezelfde instellingen. De app gebruikt de Farnell-verpakkingsgrootte uit InvenTree en vereist
een geheel aantal verpakkingen. De bestelregel gebruikt dat aantal verpakkingen.
Bij SKU 9339051 komt de test met 10 eenheden overeen met 10 verpakkingen van elk
één exemplaar. Farnell-minima en bestelveelvouden zijn afzonderlijke voorwaarden
en moeten bij de beoordeling van de bestellijst worden gecontroleerd.
[InvenTree-documentatie over verpakkingsgroottes](https://docs.inventree.org/en/stable/purchasing/supplier/)

Sinds 18 december 2026 staan 34 voorlopige catalogusvarianten actief gekoppeld
aan Farnell. Hun aanvraaghoeveelheden staan in
[qr-quantities.vives.json](../deploy/qr-quantities.vives.json) en zijn op de VM
ingesteld via `QR_QUANTITIES`. De standaard voor die keuzes is één exemplaar;
bij VIVES-000042 zijn dat acht losse AA-batterijen, oftewel één leverancierspak.
Het JSON-bestand wordt niet automatisch ingelezen. Gebruik het bij een nieuwe
installatie als waarde voor `QR_QUANTITIES`, bijvoorbeeld vóór het starten van Compose:

```bash
export QR_QUANTITIES="$(cat deploy/qr-quantities.vives.json)"
```

Bij de oorspronkelijke controle gaven alle vijf Raspberry Pi-routes een
leveranciersfout doordat de Farnell-koppeling ontbrak. De Raspberry Pi-artikelen
hebben nu een concrete variant en een actieve Farnell-koppeling. Bestaande
VIVES-QR-codes blijven bruikbaar, omdat de IPN's niet veranderen. De nieuwere
QR-versie ondersteunt voor de vier nog ongekoppelde artikelen de handmatige
extra-regelflow hieronder.

## QR-labels genereren

Voer de opdrachten uit vanuit de repo-root. Stel `INVENTREE_SITE_URL` en
`INVENTREE_API_TOKEN` in via de bestaande `.env` of procesomgeving. Gebruik een
InvenTree-token met leestoegang tot onderdelen, leveranciers en SupplierParts.
Geef de HTTPS-origin van de QR-webapp via `--base-url` of `QR_BASE_URL` op.
De origin bevat het adres en eventueel de poort, zonder pad of inloggegevens.

```bash
python -m scripts.generate_qr --ipn VIVES-000002 --base-url https://jullie-qr-host.example.org
python -m scripts.generate_qr --vives --base-url https://jullie-qr-host.example.org
python -m scripts.generate_qr --vives --base-url https://jullie-qr-host.example.org --pdf data/qr-labels/vives-a4.pdf
```

`--ipn` selecteert één actief onderdeel met een exacte IPN. `--vives` selecteert
actieve onderdelen waarvan de IPN met `VIVES-` begint, ook als zij in verschillende
InvenTree-categorieën staan. De generator schrijft PNG's naar `data/qr-labels/`
of naar `--output-dir`. Voeg `--pdf` toe voor een A4-blad met maximaal tien
labels per pagina. Print op ware grootte.

De generator gebruikt alleen GET-aanroepen en maakt het label ook als hij een
waarschuwing meldt over de Farnell-koppeling of verpakkingsgrootte. QR-codes
bevatten de webapp-origin en de IPN-route. De afgedrukte labels blijven bruikbaar
bij een nieuwe bestellijst of gewijzigde bestelhoeveelheid.

Op 11 december 2026 zijn de artikelcodes omgezet naar `VIVES-000001` tot en met
`VIVES-000050`. De labels op de VM zijn vernieuwd. Oude labels met een
`B303-`-artikelcode verwijzen naar een vervallen IPN. B303 en A308 blijven
afzonderlijke voorraadlocaties.

## Aanvragen zonder unieke Farnell-koppeling

Bij bevestiging in live modus komt het onderdeel als extra regel op dezelfde
Pending-bestellijst. De regel toont de naam, IPN en het aangevraagde aantal in
onderdeeleenheden. De inkoper bepaalt de leverancier en verwerkt de extra regel
handmatig vóór de bestellijst naar Farnell gaat. Een unieke actieve Farnell-koppeling
levert een gewone bestelregel op, met de bestaande controle op verpakkingsgrootte.
Een eerdere aanvraag op dezelfde bestellijst telt mee voor beide soorten regels.
[InvenTree-documentatie over extra bestelregels](https://docs.inventree.org/en/stable/purchasing/purchase_order/#extra-line-items)

## OpenAPI v570 en live test herhalen

Live mode vereist runtime API-versie 570 en een geëxporteerd JSON OpenAPI-schema
van de installatie via `QR_OPENAPI_FILE` (absoluut pad). De app controleert
de GET-endpoints en schrijfvelden voor gewone en extra bestelregels. Een nieuwe
productie-uitrol met `scripts/deploy-qr.sh` ververst het standaardschema.
Afwijkingen blokkeren schrijven. InvenTree gebruikt de SupplierPart-PK voor
`part` op de bestelregel en statuscode 10 voor Pending.
[InvenTree order-API](https://docs.inventree.org/en/stable/api/schema/order/)

Gebruik deze stappen bij een nieuwe uitrol of om de live werking opnieuw te testen.

1. Exporteer/review het echte v570-schema en configureer `QR_OPENAPI_FILE`.
2. Host de app achter HTTPS; stel credentials en een permanent lokaal SQLite-pad in
   met `QR_DATABASE`. Mount deze directory persistent bij eventuele containerhosting.
3. Voer met `QR_DRY_RUN=true` een scan en bevestiging uit voor `VIVES-000002`
   op de VM. Controleer het onderdeel, SKU 9339051, de gekozen bestellijst,
   leverancier Farnell en de status Pending in InvenTree.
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

Voor een volgende bestellijst configureer je in de live override `OPEN_PO_ID`
met de interne ID van de nieuwe Pending Farnell-PO. Laat alle QR-workers op
dezelfde PO overschakelen en behoud het bestaande `qr-state`-volume. De unieke
sleutel geldt per PO: een eerdere aanvraag of timeout blijft gekoppeld aan de
oude PO, terwijl hetzelfde onderdeel opnieuw kan worden aangevraagd op de
nieuwe PO. Bij terugkeer naar de oude PO gelden de bestaande reserveringen
nog steeds. Opschonen is geen onderdeel van een PO-wissel.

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
