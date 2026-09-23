# theHunter: Primal – Savegame & Inventory GUI Editor

Ein professioneller, nativer GUI-Editor für *theHunter: Primal* (`tHPsave.sav` / JSON), der das Ingame-Inventarsystem mit authentischer Dark-Military-Grafik, interaktiven Drag-and-Drop-Slots, Echtzeit-Validierung, visuellem Outfit-Manager, interaktiver 4K-Weltkarte, Charakterauswahl, Loadout-Presets und vollständiger Spieler- & Weltverwaltung detailgetreu nachbildet.

![theHunter: Primal GUI - Inventar & Ausrüstung](assets/images/screenshot_page_inventory.png)

---

## Inhaltsverzeichnis
- [Highlights & Kernfunktionen](#highlights--kernfunktionen)
- [Die 4 Hauptansichten](#die-4-hauptansichten)
  - [1. 🎒 Inventar & Ausrüstung](#1--inventar--ausrüstung)
  - [2. 👤 Charakterauswahl](#2--charakterauswahl)
  - [3. 🗺 Karte & Spawnpunkte](#3--karte--spawnpunkte)
  - [4. ⚙️ Spieler- & Welteinstellungen](#4-️-spieler--welteinstellungen)
- [Spezialfunktionen im Detail](#spezialfunktionen-im-detail)
  - [1-Klick-Outfits & Kleidungssets](#1-klick-outfits--kleidungssets)
  - [Echtzeit Item-Katalog (F2)](#echtzeit-item-katalog-f2)
  - [Preset-System (Loadout-Manager)](#preset-system-loadout-manager)
  - [Nebel des Krieges (Fog of War) & Savegame-Aufdeckung](#nebel-des-krieges-fog-of-war--savegame-aufdeckung)
- [Detaillierte Slot-Erklärung (mit Referenzbildern)](#detaillierte-slot-erklärung-mit-referenzbildern)
  - [Ausrüstung & Rucksack (Slots 1–12)](#ausrüstung--rucksack-slots-112)
  - [Kleidung & Körperzonen (Slots 18–24)](#kleidung--körperzonen-slots-1824)
- [Tastenkürzel & Bedienung](#tastenkürzel--bedienung)
- [Installation & Start](#installation--start)
- [Savegame-Sicherheit & Backup-System](#savegame-sicherheit--backup-system)

---

## Highlights & Kernfunktionen

- **Aufgeräumte 4-Seiten-Navigation**:
  - Großzügige, unkomprimierte Navigations-Tabs im oberen Header:
    `[ 🎒 Inventar ]` `[ 👤 Charakter ]` `[ 🗺 Karte & Spawnpunkte ]` `[ ⚙️ Spieler & Welt ]`
  - Direkte Shortcuts `Strg+1` bis `Strg+4` für blitzschnellen Wechsel.
  - Rechtsbündige Schnell-Aktionen: `[ ⚡ Presets ▾ ]` und `[ 🗑 Inventar leeren ]`.

- **Umfassendes Spieler- & Welteinstellungen-Dashboard ("⚙️ Spieler & Welt")**:
  - **Spieler-Attribute**: Tokens (`tokens`), Erfahrungspunkte (`xp`), Gesundheit (`health`), Steine (`collectable.rock`) mit Max- & Heil-Schnelltasten.
  - **Intro überspringen**: 1-Klick-Checkbox für `seen_intro`, um direkt am gewählten Spawnpunkt zu starten.
  - **Freigeschaltete Baupläne / Items**: Interaktive Checkliste für `unlocked_items` (Transmitter, Axt, Armbrust, Munition etc.) mit Schnellwahltasten `[ Alle freischalten ]` und `[ Alle sperren ]`.
  - **Welt & Umwelt**: Stufenloser Schieberegler für Tageszeit (`world.time_of_day`) von 0.0 bis 24.0 Uhr mit Schnellwahl (*Morgen*, *Mittag*, *Abend*, *Nacht*) sowie Sturmstärke (`world.severity`).
  - **Jagd-Statistiken**: Kill-Zähler für alle 6 Dinosaurier-Spezies (*T-Rex*, *T-Rex Primal Apex*, *Triceratops*, *Utahraptor*, *Velociraptor*, *Quetzalcoatlus*).

- **Interaktive Insel-Weltkarte & Spawnpunkt-Manager ("🗺 Karte & Spawnpunkte")**:
  - Gestochen scharfe, voll zoombare und verschiebbare 4096×4096 px Satellitenkarte von *Primal Eden*.
  - Alle 25 offiziellen Lager und Außenposten mit authentischen Karten-Icons nach **6 offiziellen Kategorien**: *Krone (Crown)*, *Forschung (Research)*, *Militär (Military)*, *Pionier (Pioneer)*, *Behelfsmäßig (Makeshift)* und *Tribal*.
  - 2-Stufen-Spawnauswahl: Klick zur Vorschau (rotes Fadenkreuz) und Commit-Button `[ 📍 Als Spawnpunkt festlegen ]` zur dauerhaften Übernahme ins Savegame.
  - Grüner Positionsmarker zeigt immer den aktuellen Spieler-Spawnpunkt im Spiel.
  - **Nebel des Krieges (Fog of War) Steuerung**: 3 Savegame-Aufdeckmodi (*Insel*, *Block*, *Reset*) plus lokale App-Sicht-Umschaltung.

- **Visuelle Charakterauswahl ("👤 Charakter")**:
  - Wähle deinen Überlebenden aus allen 4 Ingame-Charakteren (2 männliche, 2 weibliche Pioniere).
  - Interaktive, animierte Auswahlkarten mit Neon-Leuchtramen und automatischer Synchronisation der Avatar-ID (`1000000`–`1000003`).

- **Authentisches Dark-Military Inventar-Canvas ("🎒 Inventar")**:
  - Scharfe, skalierbare Vektor-Panels mit echten Drop-Slots und Platzhalter-Silhouetten.
  - Echtes 2-Spalten-Waffenlayout (2x1 Spans) für Langwaffen und Großkaliber.
  - Dynamisches Drag-and-Drop-Feedback: Neon-Grün (`#2ECC71`) bei gültigen Slots, Warn-Rot (`#E74C3C`) bei ungültigen Slots.

---

## Die 4 Hauptansichten

### 1. 🎒 Inventar & Ausrüstung
Die primäre Arbeitsfläche für Waffen, Visiere, Munition, Werkzeuge, den 10×3-Rucksack sowie das Puppen-Kleidungsraster:
![Inventar & Ausrüstung](assets/images/screenshot_page_inventory.png)

---

### 2. 👤 Charakterauswahl
Wähle deinen Überlebenden mit einem Klick aus den 4 detaillierten Charakterkarten aus:
![Charakterauswahl](assets/images/screenshot_page_character.png)

---

### 3. 🗺 Karte & Spawnpunkte
Vollständig navigierbare 4K-Inselkarte zur Auswahl und Speicherung deines Spawnpunktes an einem der 25 Camps sowie Steuerung des Nebels des Krieges:
![Karte & Spawnpunkte](assets/images/screenshot_page_map.png)

- **25 Camps in 6 Kategorien**: Alle Außenposten mit offiziellen Ingame-Icons (*Krone*, *Forschung*, *Militär*, *Pionier*, *Behelfsmäßig / Makeshift*, *Tribal*).
- **Interaktiver Fog of War**: Schnellumschaltung zwischen den 3 verifizierten Savegame-Bitmask-Modi (*Insel*, *Block*, *Reset*) und visueller App-Vorschau.

---

### 4. ⚙️ Spieler- & Welteinstellungen
Zentrales Dashboard für Währung, XP, Gesundheit, freigeschaltete Ausrüstung, Tageszeit, Wetter, Dinosaurier-Kills und Fog-of-War-Schnellzugriff:
![Spieler- & Welteinstellungen](assets/images/screenshot_page_player_world.png)

---

## Spezialfunktionen im Detail

### 1-Klick-Outfits & Kleidungssets
Im Tab *Kleidung* der Inventaransicht öffnet `[ 👔 Outfit wählen ▾ ]` ein visuelles Popup-Menü mit echten Icons aller Set-Teile:
![Outfit Menü](assets/images/screenshot_outfit_menu.png)

- **Enthaltene Sets**: *Pioneer Gear*, *Settler Gear*, *Merc Navy*, *Merc Grunt*, *Merc Spec Ops*, *Noble Hunting (Khaki)*, *Noble Hunting (Camo)* und *XenoCorps*.
- **Intelligente Rucksack-Verlagerung**: Bestehende Kleidung wird automatisch in den Rucksack verschoben, sodass keine Ausrüstung verloren geht.

### Echtzeit Item-Katalog (`F2`)
Die am rechten Fensterrand ausklappbare Schublade bietet direkten Zugriff auf alle 82+ Ingame-Items:
![Item-Katalog](assets/images/screenshot_catalog.png)

- **Live-Suche & Filter**: Nach Name, ID oder Kategorie (*Waffen*, *Munition*, *Scopes*, *Kleidung*, *Tools*).
- **Drag & Drop**: Gegenstände direkt aus dem Katalog auf freie Slots oder in den Rucksack ziehen.
- **Doppelklick**: Rüstet das Item automatisch in den ersten passenden freien Slot aus.

### Preset-System (Loadout-Manager)
- Speichere komplette Ausrüstungs-Layouts mit einem Klick in `data/presets.json`.
- Schneller Aufruf über `[ ⚡ Presets ▾ ]` im Header oder das Menü `Bearbeiten -> Presets`.
- Beliebig viele eigene Profile (*"Sniper-Jagd"*, *"Bogen-Pirsch"*, *"Schwere Expedition"* etc.).

### Nebel des Krieges (Fog of War) & Savegame-Aufdeckung
Der Editor bietet eine vollständige Steuerung über das `world_map`-Bitmaskenfeld (512 Bytes komprimiert) des Savegames, mit sauberer Trennung zwischen lokaler GUI-Ansicht und Savegame-Modi:

1. **Lokale App-Sicht (`[ 👁️ Nebel anzeigen ]`)**:
   - Schaltet die visuelle Nebel-Ebene in der interaktiven Kartenansicht des Editors ein oder aus.
   - Dient rein der visuellen Übersicht beim Planen von Routen und Spawnpunkten und verändert **nicht** das Savegame.

2. **Die 3 Savegame-Aufdeckmodi (Bitmask-Optionen)**:
   - **Insel (Organisch)** (`[ 🏝️ Insel (Organisch) ]`): Exakt kalibrierte 512-Byte-Bitmaske, die die gesamte Insel mit allen 25 Lagern und Küstenlinien organisch aufdeckt (2.615 Zellen / ~63,8% der Karte) – identisch zum Look nach vollständiger Ingame-Erkundung.
   - **Block (64×64)** (`[ ⬛ Block (64×64) ]`): Schreibt alle 4.096 Rasterzellen als vollständig aufgedeckt (`0xFF`) in das 512-Byte-Array für maximale Aufdeckung inklusive der Randbereiche.
   - **Reset** (`[ 🔄 Reset ]`): Setzt alle 512 Bytes auf `0x00` zurück (vollständiger Nebel des Krieges) für einen frischen Erkundungslauf.

| Modus: Insel (Organisch) | Modus: Block (64×64) | Modus: Reset (Vollständiger Nebel) |
|:---:|:---:|:---:|
| ![Insel aufgedeckt](assets/images/screenshot_map_island.png) | ![Block aufgedeckt](assets/images/screenshot_map_box.png) | ![Nebel Reset](assets/images/screenshot_map_reset.png) |

---

## Detaillierte Slot-Erklärung (mit Referenzbildern)

In *theHunter: Primal* wird jedem Ausrüstungs- und Kleidungsplatz im Savegame eine feste numerische **Slot-ID** zugewiesen:

### Ausrüstung & Rucksack (Slots 1–12)

![Referenz Ausrüstungs-Slots](assets/images/ref_equipment.png)

| Slot-ID | Bezeichnung | Zulässige Gegenstände | Beschreibung & Funktion |
|:---:|---|---|---|
| **1** | **Rucksack (Backpack)** | Alle Gegenstände | Hauptspeicher für Gegenstände. Im Editor als scrollbares Raster mit 10 Spalten × 3 Reihen dargestellt. |
| **2** | **Primärwaffe (Waffe 1)** | Gewehre, Schrotflinten, Bögen, Handfeuerwaffen, Nahkampf | Hauptwaffe auf Schnellwahltaste 1. Unterstützt horizontale 2x1-Darstellung im Canvas. |
| **3** | **Sekundärwaffe (Waffe 2)** | Gewehre, Schrotflinten, Bögen, Handfeuerwaffen, Nahkampf | Zweitwaffe auf Schnellwahltaste 2. |
| **4** | **Tertiärwaffe (Waffe 3)** | Gewehre, Schrotflinten, Bögen, Handfeuerwaffen, Nahkampf, Macheten | Drittwaffe / Nahkampfwaffe auf Schnellwahltaste 3. |
| **8** | **Munition für Waffe 1** | Patronen, Schrot, Pfeile, Bolzen | Munitions-Slot direkt für Waffe 1 (Slot 2). |
| **9** | **Munition für Waffe 2** | Patronen, Schrot, Pfeile, Bolzen | Munitions-Slot für Waffe 2 (Slot 3). |
| **10** | **Munition für Waffe 3** | Patronen, Schrot, Pfeile, Bolzen | Munitions-Slot für Waffe 3 (Slot 4). |
| **5** | **Visier / Scope für Waffe 1** | Zielfernrohre, Reflexvisiere | Visieraufsatz für Waffe 1. |
| **6** | **Visier / Scope für Waffe 2** | Zielfernrohre, Reflexvisiere | Visieraufsatz für Waffe 2. |
| **7** | **Visier / Scope für Waffe 3** | Zielfernrohre, Reflexvisiere | Visieraufsatz für Waffe 3. |
| **11** | **Schnellzugriff 1 (Tool 1)** | Medizinflaschen, Ferngläser, Lockrufer, Sender | Werkzeug / Verbrauchsgut auf Schnellwahltaste 4. |
| **12** | **Schnellzugriff 2 (Tool 2)** | Medizinflaschen, Ferngläser, Lockrufer, Sender | Werkzeug / Verbrauchsgut auf Schnellwahltaste 5. |

---

### Kleidung & Körperzonen (Slots 18–24)

![Referenz Kleidung-Slots](assets/images/ref_clothing.png)

| Slot-ID | Bezeichnung | Körperzone | Erlaubte Gegenstände |
|:---:|---|---|---|
| **24** | **Brille (Glasses)** | Augen / Gesicht | Sonnenbrillen, Schutzbrillen |
| **21** | **Hut / Helm (Hat / Helmet)** | Kopf | Kappen, Boonie-Hüte, Cowboyhüte, Helme |
| **18** | **Oberteil / Jacke (Shirt)** | Oberkörper / Brust | T-Shirts, Langarmhemden, Jacken, Tarnanzüge |
| **22** | **Handschuhe (Gloves)** | Hände | Taktische Handschuhe, Lederhandschuhe |
| **19** | **Hose (Pants)** | Beine / Unterkörper | Cargohosen, Tarnhosen, Rüstungshosen |
| **20** | **Schuhe / Stiefel (Boots)** | Füße | Wanderschuhe, Kampfstiefel |

---

## Tastenkürzel & Bedienung

| Taste / Aktion | Bereich | Funktion |
|---|---|---|
| **Strg + 1** | Navigation | Zu **Inventar & Ausrüstung** wechseln |
| **Strg + 2** | Navigation | Zu **Charakterauswahl** wechseln |
| **Strg + 3** | Navigation | Zu **Karte & Spawnpunkte** wechseln |
| **Strg + 4** | Navigation | Zu **Spieler- & Welteinstellungen** wechseln |
| **Strg + O** | Datei | Savegame manuell über Dateidialog öffnen |
| **Strg + Shift + O** | Datei | Savegame automatisch aus dem Steam-Pfad erkennen und laden |
| **Strg + S** | Datei | Speichern (erstellt automatisch ein zeitgestempeltes Backup) |
| **Strg + Shift + Entf** | Bearbeiten | **Gesamtes Inventar leeren** (mit Sicherheitsabfrage) |
| **F2** | Ansicht | **Item-Katalog Seitenleiste** ein- / ausblenden |
| **F** | Canvas / Karte | Ansicht zentrieren & an Fenstergröße anpassen (*Fit to View*) |
| **Mausrad** | Canvas / Karte | Stufenlos Hinein- / Herauszoomen |
| **Mittlere Maustaste** | Canvas / Karte | Ansicht verschieben (*Pan*) |
| **Drag & Drop** | Items | Items zwischen Slots, Rucksack und Ground verschieben |
| **Doppelklick** | Katalog | Item aus dem Katalog automatisch in passenden Slot ausrüsten |
| **Rechtsklick** | Item | Kontextmenü öffnen (Menge/Zustand bearbeiten, in Rucksack legen, Löschen) |

---

## Installation & Start

### Voraussetzungen
- Python 3.10 oder neuer
- PyQt6

```bash
# Repository klonen oder herunterladen
git clone https://github.com/UndertakerTV/hunter-primal-inventory-editor.git
cd hunter-primal-inventory-editor

# Abhängigkeiten installieren
pip install -r requirements.txt
```

### Starten der Anwendung
```bash
python main.py
```

### Tests ausführen
```bash
python tests/test_editor.py
```

---

## Savegame-Sicherheit & Backup-System

Der Editor wurde mit Fokus auf maximale Datensicherheit und Integrität entwickelt:
1. **Automatischer Steam-Pfad**:
   Der Editor sucht standardmäßig unter:
   `...\Steam\userdata\[DEINE_ID]\322920\remote\tHPsave.sav`
2. **Automatisches Sicherheits-Backup**:
   Beim Klick auf *Speichern* wird automatisch eine Kopie im Format:
   `tHPsave.sav.bak_YYYYMMDD_HHMMSS`
   im selben Verzeichnis angelegt.
3. **Vollständige Datenerhaltung**:
   Alle JSON-Strukturen und Parameter bleiben unangetastet erhalten und werden mit den vom Spiel geforderten Datentypen (z. B. Fließkomma für XP, Health, Tageszeit) serialisiert.
