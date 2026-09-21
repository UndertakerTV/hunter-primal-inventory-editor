# theHunter: Primal – Savegame & Inventory GUI Editor

Ein professioneller, nativer GUI-Editor für *theHunter: Primal* (`tHPsave.sav` / JSON), der das Ingame-Inventarsystem mit authentischer Dark-Military-Grafik, interaktiven Drag-and-Drop-Slots, Echtzeit-Validierung, visuellem Outfit-Manager, Loadout-Presets und automatischer Sicherheitskopie detailgetreu nachbildet.

![theHunter: Primal GUI - Ausrüstung](assets/images/screenshot_equipment.png)

---

## Inhaltsverzeichnis
- [Highlights & Neue Funktionen](#highlights--neue-funktionen)
- [Programmansichten](#programmansichten)
- [Detaillierte Slot-Erklärung (mit Referenzbildern)](#detaillierte-slot-erklärung-mit-referenzbildern)
  - [Ausrüstung & Rucksack (Slots 1–12)](#ausrüstung--rucksack-slots-112)
  - [Kleidung & Körperzonen (Slots 18–24)](#kleidung--körperzonen-slots-1824)
- [Tastenkürzel & Bedienung](#tastenkürzel--bedienung)
- [Installation & Start](#installation--start)
- [Savegame-Sicherheit](#savegame-sicherheit)

---

## Highlights & Neue Funktionen

- **Authentisches Dark-Military UI**:
  - Scharfe, skalierbare Vektor-Panels im Stil der Spieloberfläche.
  - Echte Drop-Slots mit dezenten Platzhalter-Silhouetten (Waffen, Munition, Visiere, Kleidung, Tools).
  - Dynamisches Drag-and-Drop-Feedback: Neon-Grün (`#2ECC71`) bei gültigen Slots, Warn-Rot (`#E74C3C`) bei ungültigen Slots.
  - Automatisches Einrasten und synchrone Aktualisierung des Savegames.

- **Echtzeit Item-Katalog Seitenleiste (`F2`)**:
  - Aufklappbare Seitenleiste am rechten Fensterrand mit Zugriff auf alle 82+ Ingame-Gegenstände.
  - Live-Textsuche nach Item-Name oder Item-ID.
  - Schnellfilter nach Kategorien (*Waffen*, *Munition*, *Scopes*, *Kleidung*, *Tools*).
  - **Drag & Drop**: Gegenstände direkt aus dem Katalog auf freie Slots oder in den Rucksack ziehen.
  - **Doppelklick**: Rüstet das Item automatisch in den ersten passenden freien Slot oder Rucksack aus.

- **1-Klick-Outfits mit visuellem Icon-Menü**:
  - Im Tab *Kleidung* öffnet `[ 👔 Outfit wählen ▾ ]` ein maßgeschneidertes Popup-Menü mit echten Ingame-Icons aller Set-Teile (Hut, Brille, Oberteil, Handschuhe, Hose, Schuhe).
  - Aktives Set-Highlighting (grüner Haken `✓` und Hervorhebung des getragenen Sets).
  - Option `[✓] Vorherige Kleidung in Rucksack verschieben` verhindert das versehentliche Löschen vorheriger Kleidung.
  - Enthaltene Sets: *Pioneer Gear*, *Settler Gear*, *Merc Navy*, *Merc Grunt*, *Merc Spec Ops*, *Noble Hunting (Khaki)*, *Noble Hunting (Camo)* und *XenoCorps*.

- **Preset-System (Loadout-Manager)**:
  - Sichere dein gesamtes Inventar (Slots 1–24) mit einem Klick als wiederverwendbares Preset in `data/presets.json`.
  - Schnellzugriff über den Header-Button `[ ⚡ Presets ▾ ]` oder das Menü `Bearbeiten -> Presets`.
  - Beliebig viele eigene Loadouts erstellen (z. B. *"Sniper-Jagd"*, *"Bogen-Pirsch"*, *"Schwere Kampfausrüstung"*).
  - Kein Zwang zu vorgegebenen Profilen – du verwaltest exakt deine eigenen Presets.
  - Preset-Löschfunktion zum sauberen Entfernen veralteter Vorlagen.

- **Inventar komplett leeren ("Von 0 starten")**:
  - Schneller Neustart über den Header-Button `[ 🗑 Inventar leeren ]` oder `Ctrl+Shift+Delete`.
  - Sicherheitsabfrage schützt vor versehentlichem Leeren.
  - Entfernt alle Gegenstände aus Waffen, Munition, Scopes, Kleidung und Rucksack in einem Zug.

- **Ground / Wegwerf-Zone (Steine)**:
  - Authentisches steiniges Ablagefeld auf der linken Seite.
  - Items einfach auf das Ground-Feld ziehen, um sie schnell und unkompliziert aus dem Inventar zu löschen.

- **Spieler-Werte direkt im Header anpassen**:
  - **Tokens (Credits G)**
  - **XP / Level**
  - **Spieler-Gesundheit (Health)**
  - **Steine (Rocks)**

---

## Programmansichten

### Ausrüstungs- & Rucksack-Ansicht
Die primäre Arbeitsfläche für Waffen, Visiere, Munition, Tools und den 10x3-Rucksack:
![Ausrüstung Screenshot](assets/images/screenshot_equipment.png)

### Kleidung & Puppen-Layout
Symmetrisches Ankleide-Layout mit Körper-Silhouette und visueller Outfit-Auswahl:
![Kleidung Screenshot](assets/images/screenshot_clothing.png)

### Visuelles Outfit-Auswahlmenü
Jedes Set zeigt die echten Ingame-Icons aller enthaltenen Kleidungsstücke:
![Outfit Menü Screenshot](assets/images/screenshot_outfit_menu.png)

### Ausklappbarer Item-Katalog (`F2`)
Schnelles Suchen, Filtern und Hinzufügen beliebiger Items per Drag & Drop oder Doppelklick:
![Katalog Screenshot](assets/images/screenshot_catalog.png)

---

## Detaillierte Slot-Erklärung (mit Referenzbildern)

In *theHunter: Primal* wird jedem Ausrüstungs- und Kleidungsplatz im Savegame eine feste numerische **Slot-ID** zugewiesen. Die folgenden Referenzbilder veranschaulichen die Zuordnung exakt anhand der roten Ziffern.

### Ausrüstung & Rucksack (Slots 1–12)

Das folgende Referenzbild zeigt die Positionen der Ausrüstungs-Slots im Spiel:

![Referenz Ausrüstungs-Slots](assets/images/ref_equipment.png)

| Slot-ID | Bezeichnung | Zulässige Gegenstände | Beschreibung & Funktion |
|:---:|---|---|---|
| **1** | **Rucksack (Backpack)** | Alle Gegenstände | Der Hauptspeicher für Gegenstände. Wird im Editor als scrollbares Raster mit 10 Spalten x 3 Reihen (30 Items pro Seite) mit Kategoriefiltern dargestellt. |
| **2** | **Primärwaffe (Waffe 1)** | Gewehre, Schrotflinten, Bögen, Handfeuerwaffen, Nahkampf | Hauptwaffe auf Schnellwahltaste 1. Unterstützt horizontale 2x1-Darstellung im Canvas. |
| **3** | **Sekundärwaffe (Waffe 2)** | Gewehre, Schrotflinten, Bögen, Handfeuerwaffen, Nahkampf | Zweitwaffe auf Schnellwahltaste 2. |
| **4** | **Tertiärwaffe (Waffe 3)** | Gewehre, Schrotflinten, Bögen, Handfeuerwaffen, Nahkampf, Macheten | Drittwaffe / Nahkampfwaffe auf Schnellwahltaste 3. |
| **8** | **Munition für Waffe 1** | Patronen, Schrot, Pfeile, Bolzen | Munitions-Slot, der direkt Waffe 1 (Slot 2) zugeordnet ist. Erlaubt Anpassung der Stapelgröße. |
| **9** | **Munition für Waffe 2** | Patronen, Schrot, Pfeile, Bolzen | Munitions-Slot für Waffe 2 (Slot 3). |
| **10** | **Munition für Waffe 3** | Patronen, Schrot, Pfeile, Bolzen | Munitions-Slot für Waffe 3 (Slot 4). |
| **5** | **Visier / Scope für Waffe 1** | Zielfernrohre, Reflexvisiere | Visieraufsatz, der auf Waffe 1 montiert wird. |
| **6** | **Visier / Scope für Waffe 2** | Zielfernrohre, Reflexvisiere | Visieraufsatz für Waffe 2. |
| **7** | **Visier / Scope für Waffe 3** | Zielfernrohre, Reflexvisiere | Visieraufsatz für Waffe 3. |
| **11** | **Schnellzugriff 1 (Tool 1)** | Medizinflaschen, Ferngläser, Lockrufer, Sender | Werkzeug / Verbrauchsgut auf Schnellwahltaste 4. |
| **12** | **Schnellzugriff 2 (Tool 2)** | Medizinflaschen, Ferngläser, Lockrufer, Sender | Werkzeug / Verbrauchsgut auf Schnellwahltaste 5. |

---

### Kleidung & Körperzonen (Slots 18–24)

Das folgende Referenzbild zeigt die Positionen der Kleidungs-Slots an der Körpersilhouette:

![Referenz Kleidung-Slots](assets/images/ref_clothing.png)

| Slot-ID | Bezeichnung | Körperzone | Erlaubte Gegenstände |
|:---:|---|---|---|
| **24** | **Brille (Glasses)** | Augen / Gesicht | Sonnenbrillen, Schutzbrillen |
| **21** | **Hut / Helm (Hat / Helmet)** | Kopf | Kappen, Boonie-Hüte, Cowboyhüte, Helme |
| **18** | **Oberteil / Jacke (Shirt)** | Oberkörper / Brust | T-Shirts, Langarmhemden, Jacken, Tarnanzüge |
| **22** | **Handschuhe (Gloves)** | Hände | Taktische Handschuhe, Lederhandschuhe |
| **19** | **Hose (Pants)** | Beine / Unterkörper | Cargohosen, Tarnhosen, Rüstungshosen |
| **20** | **Schuhe / Stiefel (Boots)** | Füße | Wanderschuhe, Kampfstiefel |

> [!TIP]
> Verwende den Button **`[ 👔 Outfit wählen ▾ ]`** im Kleidung-Tab, um ein komplettes Outfit mit einem Klick anzulegen. Bestehende Kleidungsstücke werden dabei automatisch sicher in den Rucksack (Slot 1) verschoben.

---

## Tastenkürzel & Bedienung

| Taste / Aktion | Bereich | Funktion |
|---|---|---|
| **Strg + O** | Datei | Savegame manuell über Dateidialog öffnen |
| **Strg + Shift + O** | Datei | Savegame automatisch aus dem Steam-Pfad erkennen und laden |
| **Strg + S** | Datei | Speichern (erstellt automatisch ein zeitgestempeltes Backup) |
| **Ctrl + Shift + Del** | Bearbeiten | **Gesamtes Inventar leeren** (mit Sicherheitsabfrage) |
| **F2** | Ansicht | **Item-Katalog Seitenleiste** ein- / ausblenden |
| **1** | Ansicht | Zum **Ausrüstungs-Tab** wechseln |
| **2** | Ansicht | Zum **Kleidungs-Tab** wechseln |
| **F** | Canvas | Ansicht zentrieren & an Fenstergröße anpassen (*Fit to View*) |
| **Mausrad (mit Strg)** | Canvas | Stufenlos Hinein- / Herauszoomen |
| **Mittlere Maustaste** | Canvas | Ansicht verschieben (*Pan*) |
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

## Savegame-Sicherheit

Der Editor wurde mit Fokus auf maximale Datensicherheit entwickelt:
1. **Automatischer Steam-Pfad**:
   Der Editor sucht standardmäßig unter:
   `...\Steam\userdata\[DEINE_ID]\322920\remote\tHPsave.sav`
2. **Automatisches Backup vor jedem Schreibvorgang**:
   Beim Klick auf *Speichern* wird eine Sicherheitskopie im Format:
   `tHPsave.sav.bak_YYYYMMDD_HHMMSS`
   im selben Verzeichnis angelegt.
3. **Erhalt aller weiteren Spieldaten**:
   Alle nicht im Editor berührten JSON-Daten (Spielerkoordinaten, Weltzustand, Dinosaurier-Kills, Spawn-Punkte etc.) bleiben vollständig unangetastet erhalten.
