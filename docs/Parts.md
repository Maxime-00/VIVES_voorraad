# Onderdelencategorieën

Indeling van de onderdelen en het labomateriaal per hoofdcategorie en subcategorie. Bekende modellen en specificaties staan onder de bijbehorende subcategorie.

In InvenTree staan alle onderstaande hoofdcategorieën onder `Electronics`. Onderdelen staan in de meest specifieke subcategorie. Schakel in de onderdelenlijst het filter `Cascade Categories` in om ook onderdelen uit onderliggende categorieën te tonen.

Alle 50 artikelen hebben een vaste IPN in de reeks `VIVES-000001` tot en met `VIVES-000050`. Nieuwe artikelen krijgen het volgende vrije volgnummer; nummers worden niet hergebruikt. Een verplaatsing of categorieaanpassing verandert de IPN niet.

InvenTree controleert het formaat `VIVES-` plus zes cijfers en weigert dubbele IPN's. Het volgende vrije nummer na deze migratie is `VIVES-000051`; de nummering wordt niet automatisch toegekend.

De voorraadlocaties **B303** en **A308** bestaan afzonderlijk. Er zijn bij deze migratie geen onderdelen, standaardlocaties of voorraadaantallen aan gekoppeld.

Farnell-ordercodes staan bij de leveranciersartikelen onder **Purchasing**. Fabrikant en MPN staan bij de fabrikantartikelen. De parameters **EAN**, **Identificatiestatus** en, waar van toepassing, **Farnell-kandidaat** maken de aanvullende gegevens zichtbaar op het artikel. Een kandidaat is nog geen bestelbare leverancierskoppeling. De [catalogus-CSV](../data/vives_components.csv) bevat de huidige gegevens; de [IPN-mapping](../data/vives_ipn_mapping.csv) bewaart de overgang van de oude codes.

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

- Computermonitoren; IPN VIVES-000011

### Displaymodules

- LCD-displaymodules; IPN VIVES-000012

### Invoerapparatuur

- Toetsenborden; IPN VIVES-000013
- Computermuizen; IPN VIVES-000014

## Kabels en verbindingsmateriaal

### USB-kabels

- USB Type-A naar Type-B; IPN VIVES-000015
- USB Micro-B; IPN VIVES-000016
- Overige USB-kabels (aansluitingen nog te bepalen); IPN VIVES-000017
- USB Micro-B met kabelverdikking (vermoedelijk ferrietkern); IPN VIVES-000018

### Beeld- en audiokabels

- DisplayPort-kabels; IPN VIVES-000019
- HDMI-kabels; IPN VIVES-000020
- DVI-kabels; IPN VIVES-000021
- Audiokabels; IPN VIVES-000022

### Netwerkkabels

- Ethernetkabels; IPN VIVES-000023

### Verbindingsdraden voor elektronica

- Jumper Wires M-M — male-male, set van 40; IPN VIVES-000007
- Jumper Wires M-F — male-female, set van 40, 150 mm, 28 AWG; IPN VIVES-000008

### Connectoren en pinheaders

- Male Pin Headers — steek 2,54 mm, through-hole, één rij van 40 contacten; IPN VIVES-000009

## Microcontrollers en singleboardcomputers

### STM32

- STM32L476 (exact bordmodel nog onbekend); IPN VIVES-000024
- NUCLEO-WB55RG — STM32WB55RG ([foto](screenshots/parts/stm32-nucleo-wb55rg-ontwikkelborden.png)); IPN VIVES-000025

### Arduino

- Arduino Uno Rev3; IPN VIVES-000026

### Mbed

- Mbed LPC1768; IPN VIVES-000027
- Mbed K64F; IPN VIVES-000028

Oorspronkelijke labels bij de Mbed-borden: LPC1768 **11** en K64F **14**, **04**, **23**. De betekenis van deze nummers is nog onbekend.

### Raspberry Pi

#### Microcontrollerborden

- Raspberry Pi Pico (exacte uitvoering nog te bepalen); IPN VIVES-000029

#### Singleboardcomputers

- Raspberry Pi Zero; IPN VIVES-000030
- Raspberry Pi 3; IPN VIVES-000031
- Raspberry Pi 4; IPN VIVES-000032
- Raspberry Pi 5; IPN VIVES-000033

### Overige microcontrollers en ontwikkelborden

- Overige microcontrollers en ontwikkelborden (nog te identificeren); IPN VIVES-000034

## Uitbreidingsborden en modules

### Raspberry Pi-uitbreidingen

- Sensor-HATs voor Raspberry Pi; IPN VIVES-000035

### Mbed-uitbreidingen

- Mbed Application Boards; IPN VIVES-000036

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

- Laboratoriumvoedingen; IPN VIVES-000041

### Batterijen

- Batterijen; IPN VIVES-000042

## Meetapparatuur en meetaccessoires

### Multimeters

- Laboratoriummultimeters; IPN VIVES-000043

### Oscilloscopen en accessoires

- Oscilloscopen; IPN VIVES-000044
- Oscilloscoopprobes en meetkabels; IPN VIVES-000045

## Netwerkapparatuur

- Netwerkswitches; IPN VIVES-000046
- Routers; IPN VIVES-000047

## Soldeermateriaal

### Soldeerapparatuur

- Soldeerbouten en soldeerstations; IPN VIVES-000048

### Verbruiksmateriaal en toebehoren

- Soldeerdraad (soldeertin); IPN VIVES-000049
- Overige soldeerbenodigdheden; IPN VIVES-000050
