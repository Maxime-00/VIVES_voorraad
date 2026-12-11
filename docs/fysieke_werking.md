# Fysieke werking — bakjes met QR-codes in lokaal B303

Dit document beschrijft de **fysieke opstelling in lokaal B303 (oranje kast)**:
materialenbakjes in de oranje kast, met een QR-code-sticker op de achterkant
van elk bakje. Overige materialen (schermen, meetapparatuur) worden niet in
bakjes bewaard en hebben ook geen QR-code nodig.

## Overzicht

```mermaid
flowchart LR
    A[Materialen in bakje] --> B[QR-sticker op achterkant]
    B --> C[Telefoon scant QR]
    C --> D[QR-webapp: onderdeel-info]
    D --> E[Gebruiker bevestigt]
    E --> F[Bestelregel op PO in InvenTree]
    F --> G[Bakje aanvullen via Farnell-bestelling]
```

Het idee: **wie het bakje leeghaalt of leeg ziet, scant de QR op de
achterkant.** De app toont het onderdeel en voegt het toe aan één gedeelde
bestellijst (Purchase Order) in InvenTree.

## Wat hoort in een bakje, wat niet

| Categorie | Bakje + QR? | Toelichting |
| --- | --- | --- |
| Weerstanden, LED's, jumpers, headers, breadboards | ✅ Ja | Onderdelen uit de B303-lijst (`data/b303_components.csv`) |
| Kabels, soldeermateriaal | ✅ Ja (indien op de B303-lijst) | Zolang het een aparte catalogusregel in InvenTree is |
| Schermen, monitoren, toetsenborden, muizen | ❌ Nee | Worden niet vaak besteld; blijven los in de kast |
| Meetapparatuur (multimeters, oscilloscopen), labvoedingen | ❌ Nee | Vaste inventaris, geen bestelflow via QR |
| Ontwikkelborden (Arduino, STM32, Mbed, RPi) | ❌ Nee | Worden zelden bijbesteld; losse opslag in de kast |

De QR-flow is bedoeld voor **verbruiksmaterialen die regelmatig bijgevuld
moeten worden**. Vaste inventaris blijft buiten deze flow.

## 1. Bakjes voorbereiden

1. **Kies bakjes** die in de oranje kast passen (transportbakjes met deksel).
2. **Eén onderdeel per bakje** — gemengde bakjes leiden tot verkeerde
   bestellingen.
3. **Schrijf de naam op het deksel of de zijkant** van het bakje. Dit is om
   het bakje te kunnen vinden; de QR is om te bestellen.
4. **Vul het bakje** en sluit het deksel.

## 2. QR-stickers printen en plakken

1. Genereer de QR per onderdeel met het bestaande script:

   ```bash
   python scripts/generate_qr.py --base-url https://<QR_BIND_IP>:8443
   ```

   De code bevat de URL `https://<QR_BIND_IP>:8443/onderdeel/<IPN>`,
   bijvoorbeeld `/onderdeel/B303-002` voor de 1K-weerstanden.

2. Print op **stickers**.
3. **Plak de sticker op de achterkant van het bakje**, op een vaste plek —
   kies één positie voor alle bakjes, zodat gebruikers weten waar te kijken.
4. Zet onder de sticker de **IPN** (bijv. `B303-002`): is de sticker
   beschadigd, dan is de IPN de reserve om het onderdeel in InvenTree te zoeken.
5. Geen credentials in de QR — de code bevat alleen de URL. De app vraagt
   zelf inloggen op het telefoonscherm.

## 3. Gebruik in de les

1. **Bakje leeg of bijna leeg?** → telefoon pakken, QR op de achterkant scannen.
2. De webapp toont: naam, SKU, leverancier (Farnell), bestellijst en aantal.
3. **Meld aan** met het leerkracht-/werkbankaccount (HTTP Basic).
4. **Controleren en bevestigen**: de app toont wat erbij komt
   (`QR_QUANTITY` eenheden, in veelvouden van de Farnell-verpakking).
   Eén tap op "Bevestigen" en de bestelregel staat op de PO.
5. **Bestaande regels worden nooit verhoogd** — staat het onderdeel al op de
   lijst, dan hoeft er niets te gebeuren.

Wat er **niet** gebeurt:

- Scannen alleen verandert niets — pas bevestigen schrijft.
- De PO-status verandert niet; de app voegt alleen regels toe.
- Er wordt nooit rechtstreeks bij Farnell besteld; de lijst blijft in
  InvenTree voor de beheerder.

## 4. Beheer — van bestellijst naar voorraad

De beheerder:

1. Controleert de openstaande PO (`PO-0001`) in InvenTree.
2. Ordert de regels bij Farnell.
3. Werkt het binnenkomende materiaal uit en **vult de bakjes in de oranje
   kast bij**.
4. Controleert of de voorraad in het bakje klopt met de bestelde
   verpakkingen (`pack_quantity`, zie
   [docs/component_verification.md](component_verification.md)).

## 5. Onderhoud

| Situatie | Actie |
| --- | --- |
| Bakje volledig leeg | QR blijft; scannen meldt "staat al op de bestellijst" tot er weer voorraad is |
| QR-sticker beschadigd | Nieuwe sticker printen met hetzelfde script; IPN op het bakje blijft de reserve |
| Onderdeel hernoemd/verplaatst | IPN verandert niet — de QR-URL blijft geldig |
| Nieuw onderdeel | Eerst aanmaken in InvenTree (met IPN), dan `generate_qr.py` draaien |
| Verkeerd onderdeel besteld | Beheerder verwijdert de regel handmatig in de PO; de app verwijdert nooit regels |

## 6. Netwerkvereisten

- De telefoon moet op het **VIVES wifi/VLAN** zitten en de VM bereiken op
  **TCP 8443** (zie [docs/qr_vm_dry_run.md](qr_vm_dry_run.md)).
- De **CA-root.crt** van de QR-proxy moet op de telefoon geïnstalleerd zijn.
- De app gebruikt één gedeelde SQLite-database (zie
  [docs/qr_order_system.md](qr_order_system.md)).

## 7. Praktische tips

- **Test het scan-afstand** met de test-telefoon voordat de stickers geplakt
  worden; houd de telefoon circa 10–20 cm van de achterkant.
- **Dry-run eerst**: tot de live-test expliciet is goedgekeurd staat de app
  vast in `QR_DRY_RUN=true`; scannen en bevestigen schrijven dan niets in
  InvenTree. Schakel live pas in na instemming van de docent (zie
  `docs/qr_order_system.md`).