# Fysieke werking -- Bakjes met QR-codes in lokaal B303

Dit document beschrijft de fysieke opstelling en het gebruik van de
QR-codes in lokaal B303, waar de materialen worden bewaard in de oranje
kast.

De verbruiksmaterialen worden opgeborgen in afzonderlijke bakjes. Op de
achterkant van elk bakje bevindt zich een QR-code waarmee gebruikers
eenvoudig onderdelen kunnen toevoegen aan de gedeelde bestellijst in
InvenTree.

Andere materialen, zoals schermen en meetapparatuur, worden niet in deze
bakjes bewaard en maken geen deel uit van het QR-bestelsysteem.

## Overzicht

``` mermaid
flowchart LR
    A[Materialen in bakje] --> B[QR-sticker op achterkant]
    B --> C[Telefoon scant QR-code]
    C --> D[QR-webapp toont onderdeelinfo]
    D --> E[Gebruiker controleert en bevestigt]
    E --> F[Bestelregel wordt toegevoegd aan PO in InvenTree]
    F --> G[Beheerder bestelt en vult bakje aan]
```

Het principe is eenvoudig: wanneer iemand een bakje leegmaakt of merkt
dat de voorraad bijna op is, kan die persoon de QR-code op de achterkant
scannen. De webapp toont de informatie van het bijbehorende onderdeel.
Na bevestiging wordt het onderdeel toegevoegd aan één gedeelde Purchase
Order (PO) in InvenTree.

## Wat hoort in een bakje en wat niet?

  -------------------------------------------------------------------------------
  Categorie               Bakje + QR?             Toelichting
  ----------------------- ----------------------- -------------------------------
  Weerstanden, LED's,     Ja                      Onderdelen uit de B303-lijst
  jumpers, headers en                             (`data/b303_components.csv`).
  breadboards                                     

  Kabels en               Ja, indien op de        Alleen wanneer het onderdeel
  soldeermateriaal        B303-lijst              een afzonderlijke
                                                  catalogusregel in InvenTree
                                                  heeft.

  Schermen, monitoren,    Nee                     Worden niet vaak besteld en
  toetsenborden en muizen                         blijven los in de kast.

  Meetapparatuur          Nee                     Vaste inventaris die buiten het
  (multimeters,                                   QR-bestelsysteem valt.
  oscilloscopen) en                               
  labvoedingen                                    

  Ontwikkelborden         Nee                     Worden zelden bijbesteld en
  (Arduino, STM32, Mbed                           worden afzonderlijk bewaard.
  en Raspberry Pi)                                
  -------------------------------------------------------------------------------

Het QR-bestelsysteem is uitsluitend bedoeld voor verbruiksmaterialen die
regelmatig aangevuld moeten worden. Materialen die tot de vaste
inventaris behoren, vallen buiten deze werking.

## 1. Bakjes voorbereiden

1.  **Kies geschikte bakjes** die in de oranje kast passen. Gebruik bij
    voorkeur transportbakjes met een deksel.
2.  **Voorzie elk bakje van één soort onderdeel.** Gemengde bakjes
    kunnen leiden tot verkeerde bestellingen.
3.  **Vermeld de naam van het onderdeel** op het deksel of de zijkant
    van het bakje. Zo kunnen gebruikers het juiste bakje gemakkelijk
    herkennen.
4.  **Vul het bakje** met de bijbehorende onderdelen en sluit het
    deksel.

## 2. QR-stickers printen en aanbrengen

1.  Genereer voor elk onderdeel een QR-code met het bestaande script:

    ``` bash
    python scripts/generate_qr.py --base-url https://<QR_BIND_IP>:8443
    ```

    De QR-code bevat een URL in de volgende vorm:

    `https://<QR_BIND_IP>:8443/onderdeel/<IPN>`

    Bijvoorbeeld `/onderdeel/B303-002` voor de 1K-weerstanden.

2.  Print de gegenereerde QR-codes op stickers.

3.  **Plak de sticker op de achterkant van het bakje.** Gebruik voor
    alle bakjes dezelfde positie, zodat gebruikers weten waar ze de
    QR-code kunnen terugvinden.

4.  Vermeld onder de QR-code ook de **IPN** (bijvoorbeeld `B303-002`).
    Wanneer een sticker beschadigd raakt, kan de gebruiker deze code
    gebruiken om het onderdeel terug te vinden in InvenTree.

5.  Plaats geen inloggegevens in de QR-code. Deze bevat uitsluitend de
    URL van het onderdeel. Indien nodig vraagt de webapp de gebruiker om
    zelf in te loggen.

## 3. Gebruik tijdens de les

Wanneer een bakje leeg of bijna leeg is, kan een gebruiker de volgende
stappen uitvoeren:

1.  **Scan de QR-code:** neem een telefoon en scan de QR-code op de
    achterkant van het bakje.
2.  **Bekijk de onderdeelinfo:** de webapp toont de naam, SKU,
    leverancier (Farnell), bestellijst en het voorgestelde aantal.
3.  **Meld aan:** log in met het leerkracht- of werkbankaccount via HTTP
    Basic Authentication.
4.  **Controleer en bevestig:** de app toont hoeveel eenheden besteld
    zullen worden. Het aantal wordt bepaald door `QR_QUANTITY` en houdt
    rekening met de verpakkingsgroottes van Farnell.
5.  **Bevestig de bestelling:** met één druk op de knop wordt de
    bestelregel toegevoegd aan de PO in InvenTree.

**Belangrijke aandachtspunten:**

-   Alleen scannen verandert niets aan de bestellijst. Pas na
    bevestiging wordt een bestelregel toegevoegd.
-   Wanneer het onderdeel al op de bestellijst staat, wordt er geen
    extra hoeveelheid toegevoegd. De bestaande bestelregel blijft
    ongewijzigd.
-   De status van de PO wordt niet aangepast. De app voegt uitsluitend
    bestelregels toe.
-   Er wordt nooit rechtstreeks bij Farnell besteld. De PO blijft in
    InvenTree staan, zodat de beheerder de bestelling zelf kan
    controleren en plaatsen.

## 4. Beheer -- Van bestellijst naar voorraad

De beheerder is verantwoordelijk voor het controleren van de
bestellijst, het plaatsen van bestellingen en het aanvullen van de
bakjes.

Hiervoor worden de volgende stappen gevolgd:

1.  Controleer de openstaande Purchase Order (`PO-0001`) in InvenTree.
2.  Controleer de gevraagde onderdelen en plaats de bestelling bij
    Farnell.
3.  Verwerk de binnengekomen materialen en vul de bijbehorende bakjes in
    de oranje kast aan.
4.  Controleer of de ontvangen hoeveelheden overeenkomen met de bestelde
    verpakkingen (`pack_quantity`). Meer informatie hierover staat in
    [docs/component_verification.md](component_verification.md).

## 5. Onderhoud

  -----------------------------------------------------------------------
  Situatie                            Actie
  ----------------------------------- -----------------------------------
  Bakje volledig leeg                 De QR-code blijft bruikbaar.
                                      Wanneer het onderdeel al op de
                                      bestellijst staat, wordt geen
                                      nieuwe bestelregel toegevoegd.

  QR-sticker beschadigd               Print een nieuwe sticker met
                                      hetzelfde script. De IPN op het
                                      bakje dient als reserve.

  Onderdeel hernoemd of verplaatst    De IPN blijft ongewijzigd, waardoor
                                      de bestaande QR-URL geldig blijft.

  Nieuw onderdeel                     Maak het onderdeel eerst aan in
                                      InvenTree met een IPN. Genereer
                                      daarna de bijbehorende QR-code met
                                      `generate_qr.py`.

  Verkeerd onderdeel besteld          De beheerder verwijdert de
                                      verkeerde bestelregel handmatig uit
                                      de PO. De app verwijdert zelf nooit
                                      bestelregels.
  -----------------------------------------------------------------------

## 6. Netwerkvereisten

Om de QR-webapp correct te kunnen gebruiken, moet aan de volgende
voorwaarden voldaan zijn:

-   De telefoon moet verbonden zijn met het **VIVES-wifi/VLAN** en
    verbinding kunnen maken met de VM via **TCP-poort 8443**. Meer
    informatie staat in [docs/qr_vm_dry_run.md](qr_vm_dry_run.md).
-   Het CA-certificaat (`CA-root.crt`) van de QR-proxy moet op de
    telefoon geïnstalleerd zijn.
-   De applicatie gebruikt één gedeelde SQLite-database om de gegevens
    van het bestelsysteem bij te houden (zie
    [docs/qr_order_system.md](qr_order_system.md)).

## 7. Praktische tips en testen

-   **Test de scanafstand** met de testtelefoon voordat de stickers
    definitief worden aangebracht. Houd de telefoon ongeveer 10 tot 20
    cm van de achterkant van het bakje.
-   **Test eerst met dry-run:** zolang de live-test niet expliciet is
    goedgekeurd, moet de applicatie in `QR_DRY_RUN=true` blijven staan.
    In deze modus worden er geen wijzigingen in InvenTree opgeslagen,
    ook niet wanneer een gebruiker de bestelling bevestigt.
-   **Schakel live-modus pas in na goedkeuring van de docent.** Meer
    informatie over de configuratie en werking staat in
    `docs/qr_order_system.md`.
