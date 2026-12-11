# Fysieke werking — materialenbakjes met QR-codes

Dit document beschrijft hoe het QR-bestelsysteem **in de praktijk** werkt:
materialenbakjes met een QR-code op het deksel, gescand met een telefoon,
waarna het onderdeel automatisch op de bestellijst in InvenTree komt te staan.

## Overzicht

```mermaid
flowchart LR
    A[Materialen in bakje] --> B[QR-label op deksel]
    B --> C[Telefoon scant QR]
    C --> D[QR-webapp: onderdeel + voorraad]
    D --> E[Gebruiker bevestigt]
    E --> F[Bestelregel op PO in InvenTree]
    F --> G[Nieuwe bakjes aanvullen bij Farnell]
```

Het idee: **wie het bakje leeghaalt of leeg ziet, scant de QR-code.**
De app toont wat er in het bakje zit en voegt het onderdeel toe aan één
 gedeelde bestellijst (Purchase Order) in InvenTree. Nergens hoeft iemand
 handmatig onderdelen te zoeken of aantallen in te typen.

## 1. Bakjes voorbereiden

1. **Kies bakjes** die op de werkbank passen (bijv. transportbakjes met deksel).
2. **Eén onderdeel per bakje.** Gemengde bakjes leiden tot verkeerde bestellingen.
3. **Ethetteertiket op de zijkant** met de categorienaam uit `docs/Parts.md`
   (bijv. "Weerstanden 1K — B303-002"). Zo vindt iemand het bakje terug,
   ook zonder de QR te scannen.
4. **Vul het bakje** met het materiaal en sluit het deksel.

## 2. QR-codes printen

Gebruik het bestaande script om per onderdeel een QR-label te maken:

```bash
python scripts/generate_qr.py --base-url https://<QR_BIND_IP>:8443
```

- Dit genereert labels als PNG (of A4-vellen) met daarin de URL
  `https://<QR_BIND_IP>:8443/onderdeel/<IPN>` — bijvoorbeeld
  `/onderdeel/B303-002` voor de 1K-weerstanden.
- Print op **waterbestendig papier of vinyllabels** en lamineer indien mogelijk:
  bakken worden verplaatst, gewist en kunnen morsen van soldeer e.d.
- **Geen credentials in de QR** — de code bevat alleen de URL. De app vraagt
  zelf inloggen (HTTP Basic) op het telefoon­scherm.

## 3. Labels aanbrengen

- **Plak de QR op het deksel**, rechtsonder of linksonder — kies één plek en
  houd die aan voor álle bakjes — dan weten gebruikers waar te kijken).
- Zet eronder in kleine letters de **IPN** (bijv. `B303-002`) en de
  **onderdeelnaam**. Zo werkt het zelfs als de QR beschadigd raakt:
  dan nog handmatig zoeken in InvenTree met de IPN als externe sleutel.
- Laat het **ethetteertiket aan de zijkant** zitten (stap 1). Die twee
  labels hebben verschillende doelen: zijkant = vinden, deksel = bestellen.

## 4. Gebruik op de werkbank

Wat een leerling/doctoraad doet:

1. **Bakje leeg of bijna leeg?** → telefoon pakken, QR op het deksel scannen.
2. De webapp opent de pagina van dat onderdeel en toont:
   naam, SKU, leverancier (Farnell), de bestellijst en het huidige aantal.
3. **Meld aan** met het leerkracht­/werkbankaccount (HTTP Basic).
4. **Controleren en bevestigen**: de app toont wat er bijgezet wordt
   (`QR_QUANTITY` eenheden, in veelvouden van de Farnell-verpakking).
   Eén tap op "Bevestigen" en de bestelregel staat op de PO.
5. **Bestaande regels worden nooit verhoogd** — als het onderdeel al op de
   lijst staat, ziet de gebruiker dat en hoeft er niets te gebeuren.

Wat er **niet** gebeurt:

- Scannen alleen (GET) verandert niets — pas bevestigen (POST) schrijft.
- De PO-status verandert niet; de app voegt alleen regels toe.
- Er wordt nooit rechtstreeks bij Farnell besteld; de bestellijst blijft in
  InvenTree voor de beheerder om te orderen.

## 5. Beheer — van bestellijst naar voorraad

De beheerder (draait op de VM):

1. Controleert de openstaande PO (`PO-0001`) in InvenTree.
2. Ordert de regels bij Farnell (of batcht ze tot één bestelling).
3. Werkte het binnenkomende materiaal uit en **vult bakjes bij**.
4. Controleert of de hoeveelheid in het bakje klopt met de bestelde
   verpakkingen (`pack_quantity` per onderdeel, zie
   [docs/component_verification.md](component_verification.md)).

## 6. Bakjes en labels beheren

| Situatie | Actie |
| --- | --- |
| Bakje volledig leeg | QR blijft zitten; scannen meldt "staat al op de bestellijst" tot er weer voorraad is |
| QR beschadigd | Nieuw label printen met hetzelfde script; IPN op de zijkant blijft de reserve-optie |
| Onderdeel hernoemd/verplaatst | IPN verandert niet — de QR-URL blijft geldig |
| Nieuw onderdeel | Eerst aanmaken in InvenTree (met IPN), dan `generate_qr.py` draaien |
| Verkeerd onderdeel besteld | Beheerder verwijdert de regel handmatig in de PO; de app verwijdert nooit regels |

## 7. Vereisten op het netwerk

- De telefoon moet op het **VIVES wifi/VLAN** zitten en de VM kunnen
  bereiken op **TCP 8443** (zie [docs/qr_vm_dry_run.md](qr_vm_dry_run.md)).
- De **CA-root.crt** van de QR-proxy moet op de telefoon geïnstalleerd zijn
  (zie VM-dry-run document, sectie HTTPS).
- Eén gedeelde SQLite-database waar de reserveringsloketten in staan;
  geen replicas met eigen databases (zie
  [docs/qr_order_system.md](qr_order_system.md)).

## 8. Praktische tips uit de lespraktijk

- **Print 2 labels per bakje**: één op het deksel (scannen) en één als
  reserve in de bak (bij beschadiging).
- **Nummer de bakjes** (B303 bak 1, 2, 3 …) en leg een foto van de
  werkbank-indeling bij de docent — scannen lost "welk bakje" niet op.
- **Dry-run eerst**: tot de live-test expliciet is goedgekeurd staat de app
  vast in `QR_DRY_RUN=true`; scannen en bevestigen schrijven dan niets
  nieuws in InvenTree (alleen GETs). Schakel live pas in na
  expliciete instemming van de docent (zie `docs/qr_order_system.md`).
- **Telemoedel vermijden**: leerlingen scannen niet "ter info"; de app
  toont altijd wat er gebeurt vóór de bevestiging, dus oneigenlijk gebruik
  is beperkt tot één extra bestelregel.