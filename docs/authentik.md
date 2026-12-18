# Authentik — identity-lab (actief)

De map `authentik/` bevat een zelfstandige identity-lab rondom Authentik met
een kleine OIDC-client. Dit lab draait onafhankelijk van de QR-bestelflow en
van InvenTree; het is een les-/leeropstelling voor OpenID Connect.

## Onderdelen

| Onderdeel | Rol |
| --- | --- |
| `postgresql` | PostgreSQL 16-database voor Authentik (eigen named volume) |
| `server` | Authentik-server, poorten 9000 (HTTP) en 9443 (HTTPS) |
| `worker` | Authentik-worker voor achtergrondtaken (eigen volumes `data/`, `certs/`, `custom-templates/`) |
| `oidc-client` | Kleine OIDC-demo (`oidc-client/app.py`, geen externe dependencies) op poort 8089→8080 |

Alle services draaien op het Docker-netwerk `ch9-authentik-identity`.

## Starten

1. Maak `authentik/.env` aan met minimaal:

   ```dotenv
   PG_PASS=<database wachtwoord>
   AUTHENTIK_SECRET_KEY=<willekeurige secret key>
   AUTHENTIK_TAG=2026.5.3
   COMPOSE_PORT_HTTP=9000
   COMPOSE_PORT_HTTPS=9443
   ```

2. Start de stack:

   ```bash
   cd authentik
   docker compose up -d
   ```

3. Open `http://localhost:9000` en initialiseer Authentik (admin-wachtwoord
   volgens de officiële installatiegids).

## OIDC-client koppelen

Zolang het niet gekoppeld is, toont de client een configuratiepagina.

1. Maak in Authentik een **Provider** (OAuth2/OpenID Provider, authorization
   code flow) en een **Application** waarin die provider hangt.
2. Stel de redirect URI in op `http://localhost:8089/callback`.
3. Vul de client ID en -secret in `authentik/.env` in:

   ```dotenv
   OIDC_CLIENT_ID=<client id>
   OIDC_CLIENT_SECRET=<client secret>
   ```

4. Herstart: `docker compose up -d oidc-client`.

De client gebruikt per omgevingsvariabele de endpoints van de Authentik-server
(zie `OIDC_AUTHORIZATION_URL`, `OIDC_TOKEN_URL`, `OIDC_USERINFO_URL` in
`docker-compose.yml`). Token- en userinfo-URL's gaan over het interne
Docker-netwerk (`http://server:9000/...`); alleen de browserstroom loopt via
`localhost:9000`.

## Beveiligingsnotities

- De client is bewust **niet-productie**: hij valideert JWT-handtekeningen niet
  en gebruikt HTTP op localhost. De getoonde identiteit komt uit het UserInfo-
  endpoint, niet uit een onbetrouwbaar token-payload.
- Tokens worden nooit getoond; neem ze niet op in screenshots, logs of verslagen.
- `AUTHENTIK_SECRET_KEY` en `PG_PASS` zijn verplicht (Compose faalt erop zonder);
  zet ze alleen in `.env`, nooit in Git of shell-argumenten.
- Dit lab is gescheiden van de QR-flow: de QR-webapp gebruikt HTTP Basic
  (zie [qr_order_system.md](qr_order_system.md)). Authentik-koppeling aan de
  QR-app is een optionele latere uitbreiding.