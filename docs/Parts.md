# Onderdelencategorieën

Indeling van de onderdelen en het labomateriaal per hoofdcategorie en subcategorie. Bekende modellen en specificaties staan onder de bijbehorende subcategorie.

In InvenTree staan alle onderstaande hoofdcategorieën onder `Electronics`. Onderdelen staan in de meest specifieke subcategorie. Schakel in de onderdelenlijst het filter `Cascade Categories` in om ook onderdelen uit onderliggende categorieën te tonen.

Alle 50 artikelen hebben een vaste IPN in de reeks `VIVES-000001` tot en met `VIVES-000050`. Nieuwe artikelen krijgen het volgende vrije volgnummer; nummers worden niet hergebruikt. Een verplaatsing of categorieaanpassing verandert de IPN niet.

InvenTree controleert het formaat `VIVES-` plus zes cijfers en weigert dubbele IPN's. Het volgende vrije nummer na deze migratie is `VIVES-000051`; de nummering wordt niet automatisch toegekend.

De voorraadlocaties **B303** en **A308** bestaan afzonderlijk. Er zijn bij deze migratie geen onderdelen, standaardlocaties of voorraadaantallen aan gekoppeld.

Farnell-ordercodes staan bij de leveranciersartikelen onder **Purchasing**. Fabrikant en MPN staan bij de fabrikantartikelen. De parameters **EAN**, **Identificatiestatus** en, waar van toepassing, **Farnell-kandidaat** maken de aanvullende gegevens zichtbaar op het artikel. Een kandidaat is nog geen bestelbare leverancierskoppeling. De [catalogus-CSV](../data/vives_components.csv) bevat de huidige gegevens; de [IPN-mapping](../data/vives_ipn_mapping.csv) bewaart de overgang van de oude codes.

Op **18 december 2026** zijn op verzoek voor 34 onvoldoende gespecificeerde artikelen concrete Farnell-varianten gekozen. Deze staan hieronder als **voorlopige cataloguskeuze**: dit beschrijft de gekozen bestelvariant en bevestigt niet welk materiaal fysiek aanwezig is. De IPN blijft gelijk. De gekozen specificaties en bron staan bij **Parameters → Cataloguskeuze** en **Specificaties catalogusvariant**. Er zijn nu 46 actieve Farnell-koppelingen. Pololu-modules en de drie specifiek opgegeven voedingen hebben nog geen betrouwbare Farnell-match.

## Elektronische componenten

### Weerstanden

- Resistor 220R — 220 Ω, 0,25 W, ±5%, through-hole; IPN VIVES-000001
- Resistor 1K — 1 kΩ, 0,25 W, ±5%, through-hole; IPN VIVES-000002
- Resistor 10K — 10 kΩ, 0,25 W, ±5%, through-hole; IPN VIVES-000003

### Leds

- LED Red 5mm — rode led, 5 mm, through-hole; IPN VIVES-000004
- LED Green 5mm — groene led, 5 mm, through-hole; IPN VIVES-000005
- LED Yellow 5mm — gele led, 5 mm, through-hole, 20 mA, 2 V, 590 nm; IPN VIVES-000006

## Prototypemateriaal

### Breadboards

- Breadboard 400 — 400 contactpunten; IPN VIVES-000010

## Schermen en randapparatuur

### Computerschermen

- Computermonitor - Raspberry Pi SC1228, 15,6 inch Full HD **(voorlopige cataloguskeuze)**; IPN VIVES-000011

### Displaymodules

- LCD 16x2 I2C - MIDAS MCCOG21605B6W-FPTLWI **(voorlopige cataloguskeuze)**; IPN VIVES-000012

### Invoerapparatuur

- USB-toetsenbord - CHERRY JK-0800EU-2, zwart **(voorlopige cataloguskeuze)**; IPN VIVES-000013
- USB-muis - Logitech B100, zwart **(voorlopige cataloguskeuze)**; IPN VIVES-000014

## Kabels en verbindingsmateriaal

### USB-kabels

- USB A-B-kabel 2 m - PRO SIGNAL PSG91412 **(voorlopige cataloguskeuze)**; IPN VIVES-000015
- USB A-Micro-B-kabel 1 m - MULTICOMP PRO MC000948 **(voorlopige cataloguskeuze)**; IPN VIVES-000016
- USB A-Mini-B-kabel 2 m - PRO SIGNAL PSG91574 **(voorlopige cataloguskeuze)**; IPN VIVES-000017
- USB A-Micro-B-kabel 2 m - MULTICOMP PRO MC000950 **(voorlopige cataloguskeuze)**; IPN VIVES-000018

### Beeld- en audiokabels

- DisplayPort 1.4-kabel 2 m - STARTECH DP14MM2M **(voorlopige cataloguskeuze)**; IPN VIVES-000019
- HDMI-kabel 2 m - PRO SIGNAL PSG01095 **(voorlopige cataloguskeuze)**; IPN VIVES-000020
- DVI-D-kabel 2 m - PRO SIGNAL PSG04007 **(voorlopige cataloguskeuze)**; IPN VIVES-000021
- Audiokabel 3,5 mm stereo 2 m - MULTICOMP PRO PSG03439 **(voorlopige cataloguskeuze)**; IPN VIVES-000022

### Netwerkkabels

- Ethernet Cat6-kabel 2 m - TUK SP2BK **(voorlopige cataloguskeuze)**; IPN VIVES-000023

### Verbindingsdraden voor elektronica

- Jumperdraden M-M - ADAFRUIT 759, 40 x 75 mm **(voorlopige cataloguskeuze)**; IPN VIVES-000007
- Jumper Wires M-F — male-female, set van 40, 150 mm, 28 AWG; IPN VIVES-000008

### Connectoren en pinheaders

- Male Pin Headers — steek 2,54 mm, through-hole, één rij van 40 contacten; IPN VIVES-000009

## Microcontrollers en singleboardcomputers

### STM32

- STM32 NUCLEO-L476RG **(voorlopige cataloguskeuze)**; IPN VIVES-000024
- NUCLEO-WB55RG — STM32WB55RG ([foto](screenshots/parts/stm32-nucleo-wb55rg-ontwikkelborden.png)); IPN VIVES-000025

### Arduino

- Arduino Uno Rev3; IPN VIVES-000026

### Mbed

- Mbed LPC1768; IPN VIVES-000027
- NXP FRDM-K64F (Mbed) **(voorlopige cataloguskeuze)**; IPN VIVES-000028

Oorspronkelijke labels bij de Mbed-borden: LPC1768 **11** en K64F **14**, **04**, **23**. De betekenis van deze nummers is nog onbekend.

### Raspberry Pi

#### Microcontrollerborden

- Raspberry Pi Pico - RP2040, zonder headers **(voorlopige cataloguskeuze)**; IPN VIVES-000029

#### Singleboardcomputers

- Raspberry Pi Zero W - 512 MB **(voorlopige cataloguskeuze)**; IPN VIVES-000030
- Raspberry Pi 3 Model B+ - 1 GB **(voorlopige cataloguskeuze)**; IPN VIVES-000031
- Raspberry Pi 4 Model B - 4 GB **(voorlopige cataloguskeuze)**; IPN VIVES-000032
- Raspberry Pi 5 - 4 GB **(voorlopige cataloguskeuze)**; IPN VIVES-000033

### Overige microcontrollers en ontwikkelborden

- STM32 NUCLEO-F401RE **(voorlopige cataloguskeuze)**; IPN VIVES-000034

## Uitbreidingsborden en modules

### Raspberry Pi-uitbreidingen

- Raspberry Pi Sense HAT **(voorlopige cataloguskeuze)**; IPN VIVES-000035

### Mbed-uitbreidingen

- Mbed Application Shield - KEIL MBED-016.1 **(voorlopige cataloguskeuze)**; IPN VIVES-000036

### Pololu-modules

- Pololu-modules (type nog te bepalen); IPN VIVES-000037

## Voedingen en batterijen

### USB-netvoedingen

- JOY-IT JT-POWER 2.0 — 5 V / 2 A ([foto](screenshots/parts/joy-it-jt-power-2-0-usb-voeding.png)); IPN VIVES-000038

### Netadapters

- HNP06-090 — 9 V (Antratek-verpakking); IPN VIVES-000039
- SONOFF KZ0501200V — 5 V DC / 1,2 A; IPN VIVES-000040
- [Foto van beide verpakkingen](screenshots/parts/antratek-hnp06-090-sonoff-voedingen.png)

### Laboratoriumvoedingen

- Laboratoriumvoeding 30 V / 5 A - MULTICOMP PRO MP710503 **(voorlopige cataloguskeuze)**; IPN VIVES-000041

### Batterijen

- AA-batterijen 1,5 V - DURACELL MN1500, pak van 8 **(voorlopige cataloguskeuze)**; IPN VIVES-000042

## Meetapparatuur en meetaccessoires

### Multimeters

- Laboratoriummultimeter - MULTICOMP PRO MP730424 EU-UK **(voorlopige cataloguskeuze)**; IPN VIVES-000043

### Oscilloscopen en accessoires

- Oscilloscoop - RIGOL DS1054Z, 4 kanalen, 50 MHz **(voorlopige cataloguskeuze)**; IPN VIVES-000044
- Oscilloscoopprobe - TESTEC TT-LX 312, 150 MHz **(voorlopige cataloguskeuze)**; IPN VIVES-000045

## Netwerkapparatuur

- Netwerkswitch - STARTECH DS52000, 5 poorten, 2,5 GbE **(voorlopige cataloguskeuze)**; IPN VIVES-000046
- Router - PHOENIX CONTACT 2700639 mGuard smart **(voorlopige cataloguskeuze)**; IPN VIVES-000047

## Soldeermateriaal

### Soldeerapparatuur

- Soldeerstation - WELLER WE1010, 70 W, EU **(voorlopige cataloguskeuze)**; IPN VIVES-000048

### Verbruiksmateriaal en toebehoren

- Loodvrij soldeerdraad - DURATOOL D01685, 0,7 mm, 100 g **(voorlopige cataloguskeuze)**; IPN VIVES-000049
- Desoldeerlitze - MULTICOMP PRO MP740695, 2,5 mm x 1,5 m **(voorlopige cataloguskeuze)**; IPN VIVES-000050
