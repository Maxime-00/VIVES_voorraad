# Componentenverificatie — 27 november 2026

## Farnell- en QR-controle — 18 december 2026

De fout bij Raspberry Pi is gereproduceerd: de oude draaiende QR-versie gaf
HTTP 409 met `Geen unieke geldige Farnell SupplierPart; bestellen geblokkeerd.`
Alle vijf Raspberry Pi-artikelen misten een actieve leverancierskoppeling.
De eerste GET-controle gaf 12 werkende detailroutes en 38 leveranciersfouten.

Op uitdrukkelijk verzoek zijn voor 34 onvolledig gespecificeerde artikelen
concrete, voorlopige catalogusvarianten gekozen en aan Farnell gekoppeld.
De 12 bestaande koppelingen, artikel-ID's en IPN's zijn behouden. Het totaal is
nu 46 actieve Farnell SupplierParts en 49 ManufacturerParts. Namen en
beschrijvingen tonen de gekozen variant; `Identificatiestatus`, `Cataloguskeuze`
en `Specificaties catalogusvariant` vermelden dat de fysieke uitvoering nog
niet is bevestigd. De eerdere namen en gegevens zijn bewaard in metadata
en in een JSON-snapshot op het persistente InvenTree-datavolume.

| IPN | Voorlopig gekozen Raspberry Pi-variant | Farnell-ordercode | QR-aanvraag |
| --- | --- | --- | --- |
| VIVES-000029 | Pico, RP2040, 264 kB SRAM, 2 MB flash, zonder headers | [3643332](https://be.farnell.com/en-BE/raspberry-pi/raspberry-pi-pico/mcu-board-rpi-pico-264kb-133mhz/dp/3643332) | 1 bord |
| VIVES-000030 | Zero W, 512 MB RAM | [4163985](https://be.farnell.com/en-BE/raspberry-pi/sc0020/single-board-computer-arm-cortex/dp/4163985) | 1 bord |
| VIVES-000031 | Pi 3 Model B+, 1 GB RAM | [2842228](https://be.farnell.com/en-BE/raspberry-pi/rpi3-modbp/sbc-board-raspberry-pi-3-model/dp/2842228) | 1 bord |
| VIVES-000032 | Pi 4 Model B, 4 GB RAM | [4860535](https://be.farnell.com/en-BE/raspberry-pi/rpi4-modbp-4gb-cs/rpi-4-mod-b-computer-4gb-arm-cortex/dp/4860535) | 1 bord |
| VIVES-000033 | Pi 5, 4 GB RAM | [4255998](https://be.farnell.com/en-BE/raspberry-pi/rpi5-4gb-single/rpi-5-board-2-4ghz-4gb-arm-cortex/dp/4255998) | 1 bord |

Ook voor kabels, schermen, invoerapparatuur, STM32/Mbed-borden, de Sense HAT,
een Application Shield, meetapparatuur, netwerkapparatuur en soldeermateriaal
zijn concrete producten gekozen. Het Application Shield is nadrukkelijk de
KEIL MBED-016.1 in Arduino-formaat. Bij de eerdere Micro-B-kabel met verdikking
is een concrete Micro-B-kabel gekozen; een ferrietkern wordt niet als bevestigd
kenmerk overgenomen. Alle gekozen modellen, bron-URL's en bestelcodes staan in
[vives_components.csv](../data/vives_components.csv). `provisional=true`
onderscheidt een gekozen catalogusvariant van een fysiek geverifieerd artikel.

Voor de nieuwe keuzes is één exemplaar per QR-aanvraag ingesteld. De uitzondering
is VIVES-000042: acht AA-batterijen, oftewel één leverancierspak. De overige
artikelen houden hun bestaande aanvraaginstellingen. De reproduceerbare
hoeveelheden staan in [qr-quantities.vives.json](../deploy/qr-quantities.vives.json).

Vier artikelen blijven zonder Farnell-code: **VIVES-000037 Pololu-modules**,
**VIVES-000038 JOY-IT JT-POWER 2.0**, **VIVES-000039 HNP06-090** en
**VIVES-000040 SONOFF KZ0501200V**. Voor Pololu ontbreekt een model en is geen
betrouwbare Farnell-match gevonden. De drie voedingen zijn al specifiek benoemd;
een niet-bevestigde vervanger wordt niet als hetzelfde product opgeslagen.

Bij de herstart voor de hoeveelheidsinstellingen kwam de op de VM al klaargezette
nieuwere QR-image in gebruik. Deze bestaande versie ondersteunt extra
bestelregels zonder leverancierscode. Daarom kunnen alle 50 detailpagina's
laden: 46 met een Farnell-SKU en vier met handmatige leverancierskeuze. Deze
functie is behouden. Testen van aanvragen gebeurt met `dry_run=True`, een
afzonderlijk tijdelijk aanvraagregister en een API-client die uitsluitend GET
toelaat; de bestaande bestellijst en gewone en extra regels worden vergeleken.

Eindresultaat: alle 50 detailroutes laden; 46 tonen een Farnell-SKU en vier
gebruiken de handmatige leverancierskeuze. Alle 50 aanvraagpaden zijn met
uitsluitend GET-aanroepen in dry-run gecontroleerd. De vijf Raspberry Pi's
geven één bord per aanvraag; het batterijartikel geeft acht batterijen als één
verpakking. De bestellijst, gewone regels en extra regels bleven ongewijzigd.
Het actuele OpenAPI-contract en de rechtencontrole slagen. De 52 relevante
catalogus-, label- en QR-tests slagen in de afzonderlijke validatieomgeving.

## Uitgevoerde VIVES-migratie — 11 december 2026

De catalogus op de VM is bijgewerkt: 50 unieke IPN's `VIVES-000001` t/m
`VIVES-000050`, 12 actieve Farnell-leveranciersartikelen (negen bestaande
behouden, drie toegevoegd), 15 fabrikantartikelen en twee externe EAN-koppelingen.
De locaties B303 en A308 blijven leeg en zijn niet als standaardlocatie ingesteld.
Voorraadrecords en bestellijsten zijn bij de migratie ongewijzigd gebleven.
De eerdere verificatie hieronder is historische onderzoeksinformatie;
uitspraken over een nog niet uitgevoerde import beschrijven de situatie vóór deze migratie.

| IPN | Aanvulling | Bron en beperking |
| --- | --- | --- |
| VIVES-000025 | STMicroelectronics NUCLEO-WB55RG; Farnell 3648879 | [Farnell](https://be.farnell.com/en-BE/stmicroelectronics/nucleo-wb55rg/nucleo-64-brd-32bit-arm-cortex/dp/3648879); los bord, geen P-NUCLEO-kit |
| VIVES-000026 | Arduino A000066; Farnell 2075382; EAN 7630049200050 | [Farnell](https://be.farnell.com/en-BE/arduino/a000066/arduino-uno-evaluation-board/dp/2075382), [TME](https://www.tme.eu/nl/details/a000066/oplossingen-van-arduino/arduino/arduino-uno-rev3/); catalogusmatch, originele fysieke uitvoering nog controleren |
| VIVES-000027 | NXP OM11043,598; Farnell 1761179 | [Farnell](https://be.farnell.com/en-BE/nxp/om11043-598/lpc1768-mbed-prototyping-board/dp/1761179), [NXP](https://www.nxp.com/part/OM11043); catalogusmatch op Mbed LPC1768 |
| VIVES-000038 | JOY-IT JT-POWER 2.0; EAN 4250236809182 | [Productcatalogus](https://www.watercoolinguk.co.uk/product/raspberry-pi-micro-usb-power-adapter-black/); model en 5 V / 2 A komen overeen met typeplaatje; geen exacte Farnell-code gevonden |
| VIVES-000039 | HN Electronic Components HNP06-090 | [Fabrikantdatasheet](https://www.hn-electronic.de/pdf/hnp06.pdf); niet gelijkgesteld met de latere HNP06-090L6 |
| VIVES-000040 | SONOFF KZ0501200V | [TME](https://www.tme.eu/en/details/sonoff-tpf-de/building-automation/sonoff/kz0501200v/); geen exacte Farnell-code of EAN bevestigd |

Voor VIVES-000007, VIVES-000024, VIVES-000028 t/m VIVES-000033 staan
Farnell-kandidaten bij de zichtbare artikelparameters. De kandidaat voor de
M-M-jumperdraden is nu ook op de [productpagina](https://be.farnell.com/adafruit/759/wire-gauge-28awg/dp/2816394)
bevestigd als ADAFRUIT 759 / 2816394, 40 draden van 75 mm en 28 AWG.
Lengte en merk van de aanwezige draden ontbreken nog. Kandidaten zijn niet
als actieve leverancierskoppeling toegevoegd. Bij Pi 5 is de gevonden EAN
5056561803319 uitsluitend een kandidaat voor de 4 GB-uitvoering, niet de
barcode van het nog onvoldoende gespecificeerde eigen artikel.

De actuele export staat in [vives_components.csv](../data/vives_components.csv);
de [IPN-mapping](../data/vives_ipn_mapping.csv) bewaart de oude nummers voor naslag.
Bronnen, onzekerheden en identificatiestatus zijn ook in InvenTree bewaard.
Het IPN-formaat is ingesteld op `^VIVES-[0-9]{6}$`; dubbele IPN's zijn
uitgeschakeld. Bestaande artikelen voldoen aan deze instellingen en
`VIVES-000051` is als geldig volgend nummer gecontroleerd zonder een artikel op te slaan.

## Aanwezige onderdelen en labomateriaal

De onderstaande categorieën komen uit [Parts.md](Parts.md). De onderdelen zijn
opgegeven in de inventarislijst; bekende modellen en fotogegevens zijn overgenomen.
Exacte specificaties en aantallen worden later aangevuld.

| Categorie | Opgegeven onderdelen / bekende modellen |
| --- | --- |
| Schermen en randapparatuur | Computermonitoren, LCD-displaymodules, toetsenborden en computermuizen |
| Kabels en verbindingsmateriaal | USB Type-A naar Type-B, USB Micro-B, overige USB-kabels, USB Micro-B met kabelverdikking (vermoedelijk ferrietkern), DisplayPort-, HDMI-, DVI-, audio- en Ethernetkabels; jumperdraden |
| Microcontrollers en ontwikkelborden | STM32L476 (bordmodel onbekend), NUCLEO-WB55RG, Arduino Uno Rev3, Mbed LPC1768, Mbed K64F, Raspberry Pi Pico en overige microcontrollers/ontwikkelborden |
| Uitbreidingsborden en modules | Sensor-HATs voor Raspberry Pi, Mbed Application Boards en Pololu-modules |
| Raspberry Pi-computers | Raspberry Pi Zero, 3, 4 en 5 |
| Voedingen en batterijen | USB-netvoedingen, netadapters, laboratoriumvoedingen en batterijen; bekende modellen hieronder |
| Meetapparatuur en meetaccessoires | Laboratoriummultimeters, oscilloscopen, oscilloscoopprobes en meetkabels |
| Netwerkapparatuur | Netwerkswitches en routers |
| Soldeermateriaal | Soldeerbouten en soldeerstations, soldeerdraad en overige soldeerbenodigdheden |

### Bekende gegevens uit de foto's

| Onderdeel | Bekende identificatie / specificaties | Bron |
| --- | --- | --- |
| USB-netvoeding | JOY-IT JT-POWER 2.0 — uitgang 5 V / 2 A | [Typeplaatje](screenshots/parts/joy-it-jt-power-2-0-usb-voeding.png) |
| Netadapter | HNP06-090 — 9 V, Antratek-verpakking | [Verpakking bovenaan](screenshots/parts/antratek-hnp06-090-sonoff-voedingen.png) |
| Netadapter | SONOFF KZ0501200V — uitgang 5 V DC / 1,2 A | [Verpakking onderaan](screenshots/parts/antratek-hnp06-090-sonoff-voedingen.png) |
| STM32-ontwikkelbord | NUCLEO-WB55RG — STM32WB55RG; zichtbaar label P-NUCLEO-WB55 / MB1355D-01 | [Bordfoto](screenshots/parts/stm32-nucleo-wb55rg-ontwikkelborden.png) en [ST-documentatie](https://www.st.com/resource/en/data_brief/p-nucleo-wb55.pdf) |

De twee netadapters zijn geïdentificeerd op basis van de verpakking.
De Mbed-labels LPC1768 **11** en K64F **14**, **04**, **23** blijven bewaard;
de betekenis van die nummers is nog onbekend.

## Farnell-resultaten voor de aanwezige onderdelen

Opgezocht op **27 november 2026** via de door de webzoektool ontsloten
Farnell-productpagina's. Een gevonden catalogusartikel bevestigt de combinatie
van model en Farnell-ordercode; bij een kandidaat moet nog worden vastgesteld
of jullie exemplaar die uitvoering is. Prijzen en actuele voorraad zijn niet
vastgelegd.

### Herkenbare modellen

| Onderdeel uit Parts.md | Farnell-ordercode en productpagina | Model bij Farnell | Koppeling met jullie materiaal |
| --- | --- | --- | --- |
| NUCLEO-WB55RG | [3648879](https://be.farnell.com/en-BE/stmicroelectronics/nucleo-wb55rg/nucleo-64-brd-32bit-arm-cortex/dp/3648879) | STMicroelectronics NUCLEO-WB55RG | Het losse bordmodel is geïdentificeerd op de foto; oorspronkelijke kitverpakking hieronder apart vermeld |
| P-NUCLEO-WB55, zichtbaar op het bordlabel | [2989052](https://be.farnell.com/fr-BE/stmicroelectronics/p-nucleo-wb55/carte-solution-iot-mcu-arm-cortex/dp/2989052) | STMicroelectronics P-NUCLEO-WB55 | Complete kit met Nucleo-bord en USB-dongle; alleen het bord is op de foto vastgesteld |
| Arduino Uno Rev3 | [2075382](https://be.farnell.com/en-BE/arduino/a000066/arduino-uno-evaluation-board/dp/2075382) | Arduino A000066 — Uno Rev3, ATmega328P | Komt overeen met de opgegeven modelnaam; originele Arduino-uitvoering nog niet met foto bevestigd |
| Mbed LPC1768 | [1761179](https://be.farnell.com/en-BE/nxp/om11043-598/lpc1768-mbed-prototyping-board/dp/1761179) | NXP OM11043,598 — Mbed LPC1768 | Catalogusmodel gevonden voor de opgegeven bordnaam; uitvoering nog vergelijken |
| Raspberry Pi Pico | [3643332](https://be.farnell.com/raspberry-pi/raspberry-pi-pico/mcu-board-rpi-pico-264kb-133mhz/dp/3643332) | Raspberry Pi Pico — RP2040 | Standaard Pico gevonden; controleren of jullie exemplaren Pico, Pico H of Pico W zijn |

De ordercodes **3648879** en **2989052** horen bij verschillende verkoopeenheden:
een los bord en een kit. Ze vertegenwoordigen hier geen twee bevestigde
voorraadartikelen.

### Kandidaten waarvoor de uitvoering nog ontbreekt

| Opgegeven onderdeel | Gevonden Farnell-artikel | Waarom nog een kandidaat? |
| --- | --- | --- |
| STM32L476 | [2493816 — STMicroelectronics NUCLEO-L476RG](https://be.farnell.com/stmicroelectronics/nucleo-l476rg/dev-board-arduino-mbed-nucleo/dp/2493816) | STM32L476 is een microcontrollerfamilie; het aanwezige bordmodel is nog onbekend |
| Mbed K64F | [2406741 — NXP FRDM-K64F](https://be.farnell.com/nxp/frdm-k64f/dev-board-ethernet-usb/dp/2406741) | Logische kandidaat op basis van K64F, maar bordopdruk nog niet bevestigd |
| Raspberry Pi Zero | [4163985 — Raspberry Pi Zero W](https://be.farnell.com/en-BE/raspberry-pi/sc0020/single-board-computer-arm-cortex/dp/4163985) | Zero W is een specifieke uitvoering; jullie lijst noemt alleen Zero |
| Raspberry Pi 3 | [2525225 — Raspberry Pi 3 Model B, 1 GB](https://be.farnell.com/en-BE/raspberry-pi/raspberrypi3-modb-1gb/sbc-raspberry-pi-3-mod-b-1gb-ram/dp/2525225) en [2842228 — Raspberry Pi 3 Model B+](https://be.farnell.com/en-BE/raspberry-pi/rpi3-modbp/sbc-board-raspberry-pi-3-model/dp/2842228) | Model B of B+ nog bepalen |
| Raspberry Pi 4 | [4860535 — RPI4-MODBP-4GB-CS, Pi 4 Model B, 4 GB](https://be.farnell.com/en-BE/raspberry-pi/rpi4-modbp-4gb-cs/rpi-4-mod-b-computer-4gb-arm-cortex/dp/4860535) | Voorbeeld van een gevonden uitvoering; geheugencapaciteit en bestelvariant van jullie borden nog onbekend |
| Raspberry Pi 5 | [4255998 — RPI5-4GB-SINGLE, Pi 5, 4 GB](https://be.farnell.com/en-BE/raspberry-pi/rpi5-4gb-single/rpi-5-board-2-4ghz-4gb-arm-cortex/dp/4255998) | Voorbeeld van een gevonden uitvoering; geheugencapaciteit nog onbekend |

### Nog geen exacte Farnell-koppeling

| Onderdeel / categorie | Resultaat |
| --- | --- |
| JOY-IT JT-POWER 2.0 | Gezocht op modelnaam; geen exacte Farnell-productpagina gevonden |
| HNP06-090, Antratek-verpakking | Gezocht op modelnaam; geen exacte Farnell-productpagina gevonden |
| SONOFF KZ0501200V | Gezocht op modelnaam; geen exacte Farnell-productpagina gevonden |
| Mbed Application Board | Geen exacte Farnell-match bevestigd. Wel gevonden: [2468119 — KEIL MBED-016.1 Application Shield](https://uk.farnell.com/keil/mbed-016-1/application-shield-arduino-dev/dp/2468119); dit is een shield voor Arduino-formaat en mag niet zonder vergelijking met jullie Application Board worden gelijkgesteld |
| Sensor-HATs en Pololu-modules | Productmodel ontbreekt; geen specifieke ordercode toegekend |
| Schermen, randapparatuur, kabels, batterijen, meetapparatuur, netwerkapparatuur en soldeermateriaal | Dit zijn categorieën met meerdere mogelijke producten; zonder model of onderscheidende uitvoering is geen exacte artikelkoppeling mogelijk |

Geen gevonden pagina betekent niet dat Farnell het product nooit heeft verkocht
of geen alternatief heeft. De gevonden ordercodes blijven voorlopig in dit
document; ze zijn niet als geverifieerde matches aan de import-CSV toegevoegd.

## Farnell-verificatie B303

Onderstaande gegevens horen bij de voorbereide importcatalogus
[vives_components.csv](../data/vives_components.csv). De opgegeven jumperdraden
vallen onder dezelfde materiaalcategorie als VIVES-000007 en VIVES-000008; een identiek
merk, model of setformaat is daarmee nog niet bevestigd. De aanwezige onderdelen
hierboven hebben geen nieuwe Farnell-SKU's of importrecords gekregen.

Gegevens zijn opgehaald uit de door de webzoektool ontsloten Farnell België-
productpagina's. Rechtstreeks openen gaf voor verschillende pagina's een cachefout;
dit is geen bevestiging van actuele beschikbaarheid of prijs. Geen bestelling gedaan.
De product-URL per geverifieerd artikel staat in `data/vives_components.csv`.

| IPN | SKU | Fabrikant / MPN | Bevestigde kenmerken | Eenheid / minimum / veelvoud |
|---|---|---|---|---|
| VIVES-000001 | 9339299 | MULTICOMP PRO / MCF 0.25W 220R | 220 ohm, 250 mW, 5%, axiaal | Each / 10 / 10 |
| VIVES-000002 | 9339051 | MULTICOMP PRO / MCF 0.25W 1K | 1 kohm, 250 mW, 5%, axiaal | Each / 10 / 10 |
| VIVES-000003 | 9339060 | MULTICOMP PRO / MCF 0.25W 10K | 10 kohm, 250 mW, 5%, axiaal | Each / 10 / 10 |
| VIVES-000004 | 1703505 | VISHAY / TLHR6400 | rood, 5 mm, THT, 20 mA, 2 V, 625 nm | Each / 5 / 5 |
| VIVES-000005 | 2764981 | WURTH ELEKTRONIK / 151054GS03000 | groen, 5 mm, THT, 20 mA, 3.4 V, 522 nm | Each / 5 / 5 |
| VIVES-000006 | 1712769 | VCC / VAOL-5GCE4 | geel, 5 mm, THT, 20 mA, 2 V, 590 nm | Each / 1 / nog controleren |
| VIVES-000007 | leeg | kandidaat ADAFRUIT / 759, SKU 2816394 | categoriepagina noemt 40 M-M-draden van 75 mm, 28 AWG | productpagina nog bevestigen |
| VIVES-000008 | 2816399 | ADAFRUIT / 826 | set van 40 M-F-draden, 150 mm, 28 AWG | Each (set) / 1 / 1 |
| VIVES-000009 | 3222033 | MOLEX / 90120-0800 | 2.54 mm, 1 rij, 40 contacten, rechte THT-header | Each (headerstrip) / 1 / 1 |
| VIVES-000010 | 4457326 | DFROBOT / FIT0096-C | 400 contacten, 82 x 62 mm, 2 voedingsrails | Each / 1 / 1 |

`pack_quantity=1` volgt uit verkoop per Each, uitgedrukt in cataloguseenheden.
Minimum en bestelveelvoud zijn afzonderlijke bestelvoorwaarden; 10 weerstanden
minimum betekent geen pack_quantity van 10. De toekomstige bestelbackend moet
deze voorwaarden opnieuw controleren. Voor de gele LED is het veelvoud nog open;
dit verandert de bevestigde verkoopeenheid Each niet.

Aanvullende bronnen voor openstaande of aangevulde productgegevens:

- [ADAFRUIT-catalogus bij Farnell](https://be.farnell.com/c/tools-production-supplies/prototyping-tools-breadboards/jumper-wire-assortments?brand=adafruit): kandidaat 759 / 2816394. SKU blijft leeg omdat alleen de categoriepagina betrouwbaar kon worden opgehaald.
- [VCC-catalogus bij Farnell](https://be.farnell.com/en-BE/c/optoelectronics-displays/led-products/standard-single-colour-leds-under-75ma?brand=vcc-visual-communications-company): bevestigt elektrische specificaties, THT en Each van VAOL-5GCE4 aanvullend op de productpagina.

Alle tien interne Parts zijn voorbereid; negen SupplierParts zijn voorbereid.
Ontbreekt nog: productpaginaverificatie voor VIVES-000007, het live OpenAPI-schema
v570, VM-URL/token en een online dry-run. Geen live import uitgevoerd.
