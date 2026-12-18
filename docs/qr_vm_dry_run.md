# VM-dry-run

De dry-run met een telefoon is geslaagd op de VIVES-VM. Gebruik deze procedure
om de test te herhalen, bijvoorbeeld na een wijziging aan de VM, proxy of QR-app.

De twee QR-services zijn opt-in met profiel `qr-dry-run`. Alleen deze services
worden gestart; InvenTree, PostgreSQL, Authentik en hun bestaande proxy blijven zoals ze zijn.
De bestaande `Caddyfile` is ongewijzigd. `deploy/Caddyfile.qr` hoort uitsluitend bij
de nieuwe `qr-proxy` en gebruikt TCP 8443. Geen HTTP-poort wordt gepubliceerd.

| Dienst | Bereikbaar | Gedrag |
|---|---|---|
| InvenTree | VM-adres, TCP 8000 | Bestaande toegang, ongewijzigd |
| QR-proxy | `https://<QR_BIND_IP>:8443` | TLS met interne CA |
| QR-web | Alleen Docker-netwerk, 8080 | FastAPI, vaste dry-run |
| InvenTree vanuit QR-web | http://inventree-server:8000/api/ | Alleen GET; intern Docker-netwerk |

Stel `QR_BIND_IP` in op het LAN-adres van de VM. Zonder instelling is de proxy
alleen lokaal bereikbaar via loopback. Genereer de QR opnieuw wanneer het IP wijzigt.

## HTTPS op het VIVES-netwerk

Een privaat IP krijgt hier geen publiek ACME-certificaat. `tls internal` laat Caddy
een eigen CA en IP-certificaat maken. Installeer de CA via een door VIVES-IT beheerde
vertrouwde route op de testtelefoon (op iOS ook volledige certificaatvertrouwensinstelling).
Controleer de SHA-256-fingerprint via een onafhankelijk vertrouwd kanaal.
Omzeil certificaatwaarschuwingen niet en gebruik geen `curl -k`.
Alleen het publieke `root.crt` mag worden gedeeld, nooit CA-private keys of `/data`.

Controleer de wifi/VLAN-route naar het VM-adres op TCP 8443 met VIVES-IT.
Beperk de VM-firewall tot de bedoelde VIVES-subnetten; geen internet-portforwarding
of publieke tunnel. Subnetten zijn niet aangeleverd, dus er zijn geen firewallregels
verzonnen of toegepast. Voor uitrol naar meer telefoons verdient een VIVES-DNS-naam
met organisatiecertificaat/CA de voorkeur. Die naam en certificaten vereisen IT-afstemming.
Zie [Caddy local HTTPS](https://caddyserver.com/docs/automatic-https#local-https).

## Startprocedure na expliciete toestemming voor uitrol op de VM

Voer uit vanuit de repo-root.
Voeg `INVENTREE_API_TOKEN`, `QR_USERNAME`, `QR_PASSWORD` en `QR_BIND_IP`
toe aan de bestaande root `.env` zonder Docker/Authentik-waarden te overschrijven.
Gebruik een read-only InvenTree-token voor deze dry-run. `chmod 600 .env` op Ubuntu.
Geen secrets in shellargumenten, QR, Git of uitvoer van `docker compose config`.
Compose geeft uitsluitend de drie bedoelde credentials door aan QR-web, geen databasewachtwoorden.

```bash
docker compose --profile qr-dry-run config --quiet
docker compose --profile qr-dry-run build qr-web
# Alleen nieuwe services: --no-deps voorkomt wijzigingen aan bestaande services.
docker compose --profile qr-dry-run up -d --no-deps qr-web
docker compose --profile qr-dry-run up -d --no-deps qr-proxy
docker compose --profile qr-dry-run ps qr-web qr-proxy
docker compose --profile qr-dry-run logs --tail 30 qr-web qr-proxy
```

Wacht op gezonde QR-web voordat QR-proxy gestart wordt. Root `.env` kan schrijven
niet inschakelen: `QR_DRY_RUN: "true"` staat vast in Compose en de API-client weigert
POST/PATCH/PUT/DELETE. De app-POST met bevestiging voert uitsluitend InvenTree-GETs uit.

Exporteer de publieke CA en controleer de fingerprint:

```bash
docker compose --profile qr-dry-run cp qr-proxy:/data/caddy/pki/authorities/local/root.crt /tmp/vives-qr-root.crt
openssl x509 -in /tmp/vives-qr-root.crt -noout -fingerprint -sha256
```

Stuur dit bestand alleen via een vertrouwde beheerde route naar de telefoon. Daarna:

```bash
curl --cacert /tmp/vives-qr-root.crt "https://${QR_BIND_IP}:8443/healthz"
docker compose --profile qr-dry-run exec -T qr-web python -m scripts.qr_vm_check
```

Gebruik op de gemigreerde VM de QR-image gebouwd vanaf `main`. Die versie van
`qr_vm_check` gebruikt `VIVES-000002`, de actuele IPN van het testonderdeel.

`qr_vm_check` haalt met GET het installatieschema op, controleert het bestaande
OpenAPI-contract, API v570, IPN/SKU en PO, voert een interne dry-run uit en vergelijkt
PO/regel-snapshots vóór/na. Alleen schema-opslag in het eigen QR-state-volume wordt
geschreven. De controle faalt veilig bij afwijkingen.
Een ongewijzigde snapshot bewijst alleen de betrokken PO en regels, geen volledige DB-audit.

Scan nu de QR op de vertrouwde telefoon, meld aan, controleer Resistor 1K/SKU 9339051,
PO-0001 en druk op bevestigen. Verwacht dry-runmelding of 'staat al op de bestellijst'.
Herhaal `qr_vm_check` en controleer PO-status/regels handmatig in InvenTree.
Er hoort geen bestelregel, aantalsverhoging, PO-statuswijziging of Farnell-order te ontstaan.

## Health, logging en stoppen

QR-web `/healthz` is een openbare liveness-check zonder credentials of InvenTree-data;
dit is geen bewijs van API-bereikbaarheid. QR-proxy controleert de lokale Caddy-admin-API
binnen zijn eigen container. Die adminpoort is niet gepubliceerd. Logs gaan naar stdout/
stderr met rotatie (3 x 5 MB); accesslogs staan uit. Succesvolle dry-run logt alleen
een vaste tekst. SQLite en CA hebben afzonderlijke persistente volumes.

```bash
docker compose --profile qr-dry-run stop qr-web qr-proxy
```

Gebruik geen `docker compose down` of `down -v`: dat kan bestaande services raken.

## Compose-configuratie valideren

De Compose-configuratie op de VIVES-VM is gecontroleerd. Als je Compose lokaal
draait, gebruik je in `.env` `NAAM=waarde` voor instellingen en `#` voor kopjes
en opmerkingen. Valideer de configuratie vóór het starten met
`docker compose --profile qr-dry-run config --quiet`.
