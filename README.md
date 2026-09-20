# theHunter: Primal – Savegame & Inventory GUI Editor

Ein nativer GUI-Editor für *theHunter: Primal* (`tHPsave.sav` / JSON), der das Ingame-Inventarsystem mit authentischer Grafik, Drag-and-Drop-Slots, Item-Validierung und automatischer Backup-Funktion nachbildet.

![theHunter: Primal GUI](assets/images/bg_equipment.png)

---

## Funktionen

- **100% Natives Dark-Theme UI (Military/Survival-Stil)**:
  - Vollständige Ablösung statischer Screenshot-Hintergründe durch scharfe, skalierbare Vektor-Panels.
  - Echte Drop-Slots mit dezenten Platzhalter-Silhouetten (Waffen, Munition, Visiere, Kleidung, Tools) bei leeren Feldern.
  - Visuelles Hover-Feedback: Neon-Grün (`#2ECC71`) bei erlaubtem Slot, Warn-Rot (`#E74C3C`) bei falschem Slot.
  - Automatisches Einrasten und Aktualisieren des `slot`-Werts im JSON-Savegame.
- **Drei dedizierte Hauptbereiche**:
  - **Ground / Wegwerfen (links)**: Großzügige Drop-Zone zum schnellen Ablegen und Löschen nicht benötigter Gegenstände.
  - **Ausstattung (rechts oben)**:
    - *Ausrüstungs-Tab*: 3 Zeilen für Waffen (Slots 2, 3, 4) mit direkt zugehörigen Munitions- (Slots 8, 9, 10) und Scope-Slots (Slots 5, 6, 7) sowie 2 Schnellzugriffs-Toolslots (Slots 11, 12).
    - *Kleidungs-Tab*: Symmetrisches Puppen-Layout mit stilisierter Silhouette für Brille (24), Hut (21), Oberteil (18), Handschuhe (22), Hose (19) und Schuhe (20).
  - **Rucksack / Backpack (rechts unten, Slot 1)**:
    - Großzügiges, ungestauchtes Raster (Grid) mit **10 Spalten x 3 Reihen (30 Items pro Seite)**.
    - Direkt integrierte Schnellfilter (*Alle*, *Waffen*, *Munition*, *Scopes*, *Kleidung*, *Tools*) und intuitive Blätter-Buttons (`<`, `>`).
- **Original-Texturen**:
  - Jedes Item wird mit seiner authentischen Ingame-Grafik gerendert.
  - Munition und Verbrauchsgegenstände blenden dezente Mengen-Badges ein. Permanente Ausrüstung bleibt sauber ohne störende Zahlen.
- **Neues Item hinzufügen (+)**:
  - Durchsuchbarer Item-Katalog mit Echtzeitsuche nach Name oder Item-ID.
  - Direktes Zuweisen des Ziel-Slots und der Health/Munitionsanzahl.
- **Savegame-Sicherheit**:
  - Erkennt automatisch das Steam-Savegame unter `...\Steam\userdata\[ID]\322920\remote\tHPsave.sav`.
  - Legt beim Speichern automatisch eine zeitgestempelte Sicherheitskopie an (`tHPsave.sav.bak_YYYYMMDD_HHMMSS`).
  - Erhält alle weiteren Spielvariablen (XP, Tokens, Health, Position, Weltstatus, Kills).
- **Spielerwerte anpassen**:
  - Tokens (Credits G)
  - XP / Level
  - Spieler-Gesundheit

---

## Slot-Übersicht

### Ausrüstung (Equipment Tab)
| Slot-ID | Bezeichnung | Erlaubte Items |
|---|---|---|
| **1** | Rucksack (Backpack) | Alle Items |
| **2** | Primärwaffe | Bögen, Gewehre, Schrotflinten, Handfeuerwaffen, Nahkampf |
| **3** | Sekundärwaffe | Bögen, Gewehre, Schrotflinten, Handfeuerwaffen, Nahkampf |
| **4** | Tertiärwaffe / Nahkampf | Bögen, Gewehre, Schrotflinten, Handfeuerwaffen, Nahkampf |
| **8** | Primär-Munition | Passende Munition / Pfeile / Bolzen für Slot 2 |
| **9** | Sekundär-Munition | Passende Munition / Pfeile / Bolzen für Slot 3 |
| **10** | Tertiär-Munition | Passende Munition / Pfeile / Bolzen für Slot 4 |
| **5** | Primär-Zielfernrohr | Zielfernrohre / Visier für Slot 2 |
| **6** | Sekundär-Zielfernrohr | Zielfernrohre / Visier für Slot 3 |
| **7** | Tertiär-Zielfernrohr | Zielfernrohre / Visier für Slot 4 |
| **11** | Zusatzausrüstung 1 | Medizinflaschen, Ferngläser, Lockrufer, Sender |
| **12** | Zusatzausrüstung 2 | Medizinflaschen, Ferngläser, Lockrufer, Sender |

### Kleidung (Clothing Tab)
| Slot-ID | Bezeichnung | Körperteil |
|---|---|---|
| **24** | Brille (Glasses) | Augen / Gesicht |
| **21** | Hut / Helm (Hat/Helmet) | Kopf |
| **18** | Oberteil / Jacke (Shirt) | Oberkörper / Brust |
| **22** | Handschuhe (Gloves) | Hände |
| **19** | Hose (Pants) | Beine / Unterkörper |
| **20** | Schuhe / Stiefel (Boots) | Füße |

---

## Installation & Start

### Voraussetzungen
- Python 3.10+
- PyQt6

```bash
pip install -r requirements.txt
```

### Starten
```bash
python main.py
```

---

## Tastenkürzel & Steuerung

| Taste / Aktion | Funktion |
|---|---|
| **Strg + O** | Savegame-Datei manuell öffnen |
| **Strg + Shift + O** | Savegame automatisch aus Steam-Pfad laden |
| **Strg + S** | Speichern (mit automatischem Backup) |
| **Strg + N** | Neues Item aus der Item-Datenbank hinzufügen |
| **1** / **2** | Zwischen Ausrüstungs- und Kleidungstab umschalten |
| **F** | Canvas-Ansicht an Fenstergröße anpassen |
| **Mausrad (mit Strg)** | Hinein- / Herauszoomen |
| **Mittlere Maustaste** | Canvas verschieben (Pan) |
| **Rechtsklick auf Item** | Kontextmenü (Health/Munition ändern, in Rucksack legen, Löschen) |
