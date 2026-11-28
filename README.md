# theHunter: Primal – Savegame Editor & Live-Trainer

Ein nativer Windows-GUI-Editor und Echtzeit-Trainer für *theHunter: Primal* (`tHPsave.sav` & `thehunterprimal.exe`). Entwickelt im aufgeräumten **Console-Design** (Basalt-Anthrazit, Field Amber & Tactical Teal) vereint die App Inventar- & Outfit-Verwaltung, eine interaktive 4K-Live-Karte mit 3D-Dino- & Kisten-Vorschau, ein bildzentriertes Profil-Dashboard sowie einen eingebetteten 32-Bit-x86-Live-Trainer mit nativen 3D-Ingame-Outlines und direktem RAM-Editor für Spielerwerte.

![theHunter: Primal GUI - Inventar & Ausrüstung](assets/images/screenshot_page_inventory.png)

---

## Inhaltsverzeichnis
- [Highlights & Kernfunktionen](#highlights--kernfunktionen)
- [Live-Modus (Laufendes Spiel)](#live-modus-laufendes-spiel)
- [Die 4 Hauptansichten](#die-4-hauptansichten)
  - [1. Inventar & Ausrüstung](#1-inventar--ausrüstung)
  - [2. Karte & Live-Radar](#2-karte--live-radar)
  - [3. Profil (Überlebender, Baupläne & Savegame)](#3-profil-überlebender-baupläne--savegame)
  - [4. Live-Cheats, Dino-ESP & Live-Spielerwerte](#4-live-cheats-dino-esp--live-spielerwerte)
- [Spezialfunktionen im Detail](#spezialfunktionen-im-detail)
  - [1-Klick-Outfits & Kleidungssets](#1-klick-outfits--kleidungssets)
  - [Echtzeit Item-Katalog (F2)](#echtzeit-item-katalog-f2)
  - [Preset-System (Loadout-Manager)](#preset-system-loadout-manager)
  - [Nebel des Krieges (Fog of War)](#nebel-des-krieges-fog-of-war)
- [Detaillierte Slot-Erklärung](#detaillierte-slot-erklärung)
  - [Ausrüstung & Rucksack (Slots 1–12)](#ausrüstung--rucksack-slots-112)
  - [Kleidung & Körperzonen (Slots 18–24)](#kleidung--körperzonen-slots-1824)
- [Tastenkürzel & Bedienung](#tastenkürzel--bedienung)
- [Installation & Start](#installation--start)
- [Savegame-Sicherheit, Multi-User-Erkennung & Backup-System](#savegame-sicherheit-multi-user-erkennung--backup-system)

---

## Highlights & Kernfunktionen

- **Live-Modus & Savegame-Automatik**:
  - **Spiel geschlossen:** Lädt und speichert direkt deine `tHPsave.sav`-Datei inklusive automatischem Zeitstempel-Backup.
  - **Spiel gestartet (`thehunterprimal.exe`):** Wechselt automatisch in den Live-Modus (`• Live`), synchronisiert das Inventar alle 1,5 Sekunden aus dem RAM und schreibt Änderungen per `Strg + S` direkt ins laufende Spiel – bestätigt über einen nicht-blockierenden Speicher-Toast.

- **Klare 4-Tab-Navigation**:
  - Kompakter Header ohne visuelle Überladung:
    `[ Inventar ]` `[ Karte ]` `[ Profil ]` `[ Live-Cheats ]`
  - Direkte Shortcuts: **Strg + 1** (Inventar), **Strg + 2** (Karte), **Strg + 3** (Profil), **Strg + 4** (Live-Cheats).
  - Kontextabhängige Aktionen rechts: `Presets ▾`, `Inventar leeren` (nur im Inventar-Tab), `Speichern` und die Live-Statusanzeige.

- **Interaktive 4K-Weltkarte & Live-Radar**:
  - Voll zoom- und verschiebbare 4096×4096 px Satellitenkarte von *Primal Eden* mit kompakter Top-Leiste (`Dinos`, `Spezial`, `Kisten`, `Lager`, `Spieler`, ausklappbarer `Filter`-Drawer).
  - **Linksklick auf Dinos:** Öffnet ein visuelles **3D-Dino-Popup** mit gerenderter Varianten-Vorschau, Art, Geschlecht (`♂/♀`), HP, Distanz und **1-Klick-Teleport**.
  - **Linksklick auf Kisten:** Öffnet ein visuelles **Kisten-Popup** mit den **echten Item-Bildern**, Stückzahlen und **1-Klick-Teleport**.
  - **Rechtsklick-Menüs:** 3D-Skin-Picker & Live-Teleport für Dinos; Live-Teleport & Savegame-Spawnpunkt für alle 25 Lager.

- **Bildzentriertes Profil-Dashboard**:
  - Vereint die 4 spielbaren Überlebenden, Savegame-Attribute (Tokens, XP, Gesundheit, Steine, *Intro überspringen*, *Alles maximieren*), freigeschaltete Baupläne als visuelle Bildkacheln sowie Savegame-Pfad, Explorer-Shortcut und manuelle Backups auf einer Seite.

- **Eingebetteter Live-Trainer, 3D-ESP & RAM-Werte-Editor**:
  - 13 AOB-Code-Cave-Cheats (inkl. *One Hit Kill* mit 100 % Schadensanteil, *Max Trophy Score* & *Friedliche Dinos & Stealth*), Marker-Teleport (`Strg + T`) und Live-Karte-Aufdecken.
  - **Dino- & Kisten-ESP (`Strg + F11`)** mit frei wählbarer Distanz von **0 bis 10.000 m**, nativen 3D-Ingame-Outlines, exakter Spezial-Varianten-Erkennung und Kisten-Inhalten als echte Item-Icons direkt im Spiel.
  - **Live-Welt & Wetter** (Tageszeit, Zeit einfrieren, Sturmstärke) und dedizierter Bereich **Live-Spielerwerte (RAM)** für **Tokens**, **Gesundheit (HP)**, **Steine**, **Level** und **Survival-Bonus**.

---

## Live-Modus (Laufendes Spiel)

Sobald *theHunter: Primal* (`thehunterprimal.exe`) gestartet ist und sich dein Charakter im Spiel befindet, erkennt der Editor den Prozess automatisch über die Windows-API (`src/core/live_memory.py`):

- **Automatische Synchronisation:** Alle 1,5 Sekunden gleicht der Editor das Inventar im Hintergrund mit dem laufenden Spiel ab – pausiert jedoch sofort, sobald du ungespeicherte Änderungen hast oder ein Item per Drag & Drop bewegst.
- **Direktes Speichern (`Strg + S`):** Änderungen an Waffen, Munition, Scopes, Tools, Kleidung und Rucksack werden über einen Main-Thread-Hook direkt in den `CItemManager` des Spiels geschrieben (inklusive Neuladen ausgerüsteter 3D-Waffenmodelle).
- **Nahtloser Fallback:** Wird das Spiel beendet, wechselt der Editor automatisch zurück in den klassischen `tHPsave.sav`-Dateimodus.

---

## Die 4 Hauptansichten

### 1. Inventar & Ausrüstung
Die primäre Arbeitsfläche für Waffen (2×1-Langwaffen-Slots), Visiere, Munition, Schnellzugriff-Tools, den 10×3-Rucksack mit Kategorie-Filtern sowie das Körperzonen-Kleidungsraster. Am rechten Rand erstreckt sich die `KATALOG`-Schublade über die volle Fensterhöhe:

![Inventar & Ausrüstung](assets/images/screenshot_page_inventory.png)

Wechsle per Klick auf **KLEIDUNG** zur Körperzonen-Ansicht mit dem 1-Klick-Outfit-Menü:

![Inventar - Kleidung & Körperzonen](assets/images/screenshot_clothing.png)

---

### 2. Karte & Live-Radar
Navigierbare 4K-Inselkarte mit aufgeräumter Top-Leiste, Live-Dino- & Kisten-Radar, drehbarer Spieler-Blickrichtung, 3D-Dino-Popup, Kisten-Inhalt-Popup und zentraler Fog-of-War-Steuerung:

![Karte & Live-Radar](assets/images/screenshot_page_map.png)

- **Linksklick auf Dinos:** Zeigt die **3D-Vorschau der exakten Farbvariante**, Art, Geschlecht (`♂/♀`), HP, Spezial-Kennzeichnung und einen **Zum Dino teleportieren**-Button.
- **Linksklick auf Kisten:** Zeigt alle enthaltenen Gegenstände mit **echten Item-Bildern**, Stückzahlen und direktem Teleport-Button; Doppelklick teleportiert sofort.
- **Rechtsklick-Aktionen:** Rechtsklick auf einen Dino öffnet den **3D-Skin-Picker** (22 Varianten inkl. Alpha-T-Rex); Rechtsklick auf eines der 25 Lager bietet **Live-Teleport** oder **Spawnpunkt im Savegame festlegen**.
- **Filter-Drawer (`▸ Filter`):** Bündelt Arten-Filter, Icon-Größe (`16–60 px`) sowie die Savegame-Fog-of-War-Modi (*Insel*, *Block 64×64*, *Reset*) und die lokale Nebel-Ansicht.

---

### 3. Profil (Überlebender, Baupläne & Savegame)
Alle dauerhaften Savegame-Daten übersichtlich vereint: oben die 4 Überlebenden als bildzentrierte Auswahlkarten, links Savegame-Attribute & Backup-Verwaltung, rechts die 7 freischaltbaren Baupläne als visuelle Bildkacheln:

![Profil - Charakter, Baupläne & Savegame](assets/images/screenshot_page_profile.png)

- **Überlebender:** 1-Klick-Auswahl aus allen 4 Ingame-Charakteren (Avatar-ID `1000000`–`1000003`) mit direkter Vorschau.
- **Spieler-Attribute (Savegame):** Tokens, Erfahrung (XP), Gesundheit (HP), Steine, *Intro überspringen* (`seen_intro`) sowie **`Alles maximieren`** (999.999 Tokens, 3.500 HP, alle Baupläne, Intro aus).
- **Freigeschaltete Baupläne:** Visuelle Bildkacheln für alle 7 Baupläne (`unlocked_items`) mit Schnellwahltasten `Alle aktivieren` und `Alle sperren`.
- **Savegame & Backups:** Zeigt Dateipfad, Dateigröße und Änderungszeitstempel inklusive `Im Explorer öffnen` und `Backup erstellen`.

---

### 4. Live-Cheats, Dino-ESP & Live-Spielerwerte
Zweispaltiger 32-Bit-x86-Trainer mit AOB-Code-Caves, Live-Parametern, globalen Hotkeys, 3D-ESP-Overlay, Live-Weltsteuerung und direktem RAM-Editor für Spielerwerte:

![Live-Cheats, Dino-ESP & Live-Spielerwerte](assets/images/screenshot_page_cheats.png)

#### Dino- & Kisten-ESP (`Strg + F11`)
![Native 3D-Ingame-Outlines im Spiel](assets/images/screenshot_esp_outlines.jpg)

- **Native 3D-Ingame-Outlines:** Nutzt den echten Fernglas-Spotting-Shader der Engine direkt auf den 3D-Dino-Modellen – gestochen scharfe Silhouetten mit live einstellbarer Liniendicke (`1–20 px`) und Farbcodierung nach Dino-Art.
- **Reichweite bis 10.000 m:** Stufenlos einstellbare ESP-Distanz von `0 m` (unbegrenzt) bis `10.000 m`.
- **Exakte Spezial-Dino-Erkennung (`Nur Spezial`):** Filtert ausschließlich echte seltene Farb-/Primal-Varianten (ohne Engine-Duplikate), hebt sie golden hervor und zeigt Geschlecht (`♂/♀`) sowie HP in den Nametags.
- **Kisten-ESP mit echten Item-Bildern:** Zeigt alle gespawnten, ungeöffneten Kisten direkt im 3D-Overlay wahlweise mit den echten PNG-Item-Icons und Stückzahlen.
- **Visueller 3D-Skin-Picker (`Skin-Vorschau…`):** Zeigt gerenderte 3D-Vorschaubilder aller **22 Dino-Varianten** (inkl. Alpha-/Mama-T-Rex `t_rex_05`) – ein Klick setzt Variante und Geschlecht automatisch.
- **Dino-Teleport (`Strg + F12`):** Teleportiert alle ausgewählten lebenden Dinos (inkl. fliegender *Quetzalcoatlus*) 20 m vor dich.

#### Live-Spielerwerte (RAM)
Dedizierter Bereich zum Auslesen und direkten Editieren im laufenden Spiel (sofort wirksam ohne Neustart):
- **Tokens (G)** – sofortige Währungsänderung inkl. `Max`-Taste
- **Gesundheit (HP)** – setzt aktuelle & maximale Lebenspunkte live im Spiel
- **Steine** – editiert die aktuelle Stein-Anzahl direkt im Spieler-Objekt (`999`-Schnelltaste)
- **Level** – setzt das Spielerlevel live (`1–999`)
- **Survival-Bonus** – passt den Überlebensmultiplikator live an (`1.0×` bis `20.0×`)

#### Live-Welt & Wetter + Karte & Teleport
- **Tageszeit & Zeit einfrieren:** Stufenloser 0–24-Uhr-Regler mit Schnellwahl (`06:00`, `12:00`, `18:00`, `00:00`) und *Zeit einfrieren*.
- **Wetterstärke:** Live-Regler von *Klar (0.0)* bis *Sturm (2.0)* ohne Neuladen.
- **Karten-Marker-Teleport (`Strg + T`):** Teleportiert dich direkt an den gesetzten Ingame-HunterMate-Marker inkl. Geländehöhen-Berechnung und Fly-Skript-Synchronisation.
- **Karte komplett aufdecken:** Entfernt den Fog of War sofort live im laufenden Spiel.

#### 13 Live-Cheats (AOB-Code-Caves)
- **Charakter & Überleben:** *Unlimited Health*, *Unlimited Stamina*
- **Bewegung & Welt:** *Speedhack v.3* (ruckelfrei), *Fly Skript* (kompatibel mit allen Teleports), *MaxSlope & Wandklettern* (90°-Wände)
- **Waffen & Munition:** *No Reload*, *Unlimited Ammo*, *No Recoil*, *No Sway*
- **Kampf & KI:** *One Hit Kill* (100 % Schadensanteil für volles Geld & volle XP), *Max Trophy Score* (Maximalgewicht, 100 % Trophy Integrity & Live-Score-Multiplikator `1.0×`–`10.0×`), *Dinos einfrieren* (inkl. Quetzalcoatlus-Flugbahn), *Friedliche Dinos & Stealth* (aufklappbare Ghost-Gruppe: Keine Aggression, Lautlos, Geruchlos & Unsichtbar)

---

## Spezialfunktionen im Detail

### 1-Klick-Outfits & Kleidungssets
Im Tab *Kleidung* öffnet `Outfit wählen ▾` ein bildzentriertes 2-Spalten-Menü mit großen Icons aller Set-Teile:

![Outfit Menü](assets/images/screenshot_outfit_menu.png)

- **Enthaltene Sets:** *Pionier-Set*, *Siedler-Set*, *Merc Navy Set*, *Merc Grunt Set*, *Merc Spec-Ops Set*, *Noble Hunting Khaki*, *Noble Hunting Camo* und *XenoCorps Rüstungs-Set*.
- **Intelligente Rucksack-Verlagerung:** Optional wird vorherige Kleidung automatisch in den Rucksack verschoben, sodass nichts verloren geht.

### Echtzeit Item-Katalog (`F2`)
Die am rechten Fensterrand ausklappbare Schublade bietet schnellen Zugriff auf alle 82+ Ingame-Gegenstände:

![Item-Katalog](assets/images/screenshot_catalog.png)

- **Live-Suche & Kategorie-Filter:** Nach Name, ID oder Kategorie (*Waffen*, *Muni*, *Scopes*, *Kleidung*, *Tools*).
- **Drag & Drop & Doppelklick:** Ziehe Items direkt in freie Slots oder rüste sie per Doppelklick automatisch aus.

### Preset-System (Loadout-Manager)
- Speichere komplette Ausrüstungs-Layouts mit einem Klick in `data/presets.json`.
- Schneller Aufruf über `Presets ▾` im Header oder über `Bearbeiten -> Presets`.

### Nebel des Krieges (Fog of War)
Im `▸ Filter`-Drawer auf der **Karte** lässt sich das 512-Byte-`world_map`-Bitmaskenfeld des Savegames gezielt steuern:

- **Insel (Organisch):** Exakt kalibrierte Bitmaske entlang der Küstenlinien (2.615 Zellen / ~63,8 %) – identisch zur vollständigen Ingame-Erkundung.
- **Block (64×64):** Deckt alle 4.096 Rasterzellen (`0xFF`) inklusive der Randbereiche auf.
- **Reset:** Setzt alle 512 Bytes auf `0x00` zurück (vollständiger Nebel des Krieges).

| Modus: Insel (Organisch) | Modus: Block (64×64) | Modus: Reset (Vollständiger Nebel) |
|:---:|:---:|:---:|
| ![Insel aufgedeckt](assets/images/screenshot_map_island.png) | ![Block aufgedeckt](assets/images/screenshot_map_box.png) | ![Nebel Reset](assets/images/screenshot_map_reset.png) |

---

## Detaillierte Slot-Erklärung

In *theHunter: Primal* wird jedem Ausrüstungs- und Kleidungsplatz im Savegame eine feste numerische **Slot-ID** zugewiesen:

### Ausrüstung & Rucksack (Slots 1–12)

![Referenz Ausrüstungs-Slots](assets/images/ref_equipment.png)

| Slot-ID | Bezeichnung | Zulässige Gegenstände | Beschreibung & Funktion |
|:---:|---|---|---|
| **1** | **Rucksack (Backpack)** | Alle Gegenstände | Hauptspeicher (10×3 Raster mit Kategorie-Filtern). |
| **2** | **Primärwaffe (Waffe 1)** | Gewehre, Schrotflinten, Bögen, Pistolen, Nahkampf | Hauptwaffe auf Taste 1 (2×1-Darstellung). |
| **3** | **Sekundärwaffe (Waffe 2)** | Gewehre, Schrotflinten, Bögen, Pistolen, Nahkampf | Zweitwaffe auf Taste 2. |
| **4** | **Tertiärwaffe (Waffe 3)** | Gewehre, Schrotflinten, Bögen, Pistolen, Macheten | Drittwaffe / Nahkampfwaffe auf Taste 3. |
| **8–10** | **Munition für Waffe 1–3** | Patronen, Schrot, Pfeile, Bolzen | Munitions-Slots für die jeweilige Waffe (Slots 2–4). |
| **5–7** | **Visier / Scope für Waffe 1–3** | Zielfernrohre, Reflexvisiere | Visieraufsätze für Waffe 1–3. |
| **11–12** | **Schnellzugriff 1–2 (Tools)** | Medizinflaschen, Ferngläser, Lockrufer, Sender | Werkzeuge & Verbrauchsgüter auf Taste 4 und 5. |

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
| **Strg + 1** | Navigation | Zu **Inventar** wechseln |
| **Strg + 2** | Navigation | Zu **Karte** wechseln |
| **Strg + 3** | Navigation | Zu **Profil** wechseln |
| **Strg + 4** | Navigation | Zu **Live-Cheats** wechseln |
| **Strg + F11** | Live-ESP | **Dino- & Kisten-ESP** (inkl. Ingame-Outlines) umschalten |
| **Strg + F12** | Live-ESP | Ausgewählte Dinos vor den Spieler teleportieren |
| **Strg + T** | Live-Welt | Direkt zum gesetzten **Karten-Marker** teleportieren |
| **Strg + O** | Datei | Savegame manuell über Dateidialog öffnen |
| **Strg + Shift + O** | Datei | Savegame automatisch aus dem Steam-Pfad laden |
| **Strg + S** | Datei | Speichern (schreibt im Live-Modus ins laufende Spiel; sonst in `.sav` mit Backup) |
| **Strg + Shift + Entf** | Bearbeiten | **Gesamtes Inventar leeren** (mit Sicherheitsabfrage) |
| **F2** | Ansicht | **Item-Katalog Seitenleiste** ein- / ausblenden |
| **F** | Canvas / Karte | Ansicht zentrieren & einpassen (*Fit to View*) |
| **Mausrad / Mittlere Maustaste** | Canvas / Karte | Stufenlos Zoomen / Ansicht verschieben (*Pan*) |
| **Drag & Drop / Doppelklick** | Items | Items verschieben bzw. aus dem Katalog ausrüsten |
| **Rechtsklick** | Item / Karte | Kontextmenü (Menge/Zustand, 3D-Skin-Picker, Teleport, Spawnpunkt) |

---

## Installation & Start

### Option A: Portable Standalone-EXE (ohne Python)
1. Lade das aktuelle Release-Archiv **[`theHunter_Primal_Inventory_Editor_v1.3.0.zip`](https://github.com/UndertakerTV/hunter-primal-inventory-editor/releases/latest)** herunter.
2. Entpacke das ZIP-Archiv an einen beliebigen Ort.
3. Starte **`theHunter_Primal_Editor.exe`** – es wird keine Python-Installation benötigt.

### Option B: Aus dem Quellcode starten
- Python 3.10 oder neuer
- PyQt6 & Pillow

```bash
# Repository klonen oder herunterladen
git clone https://github.com/UndertakerTV/hunter-primal-inventory-editor.git
cd hunter-primal-inventory-editor

# Abhängigkeiten installieren
pip install -r requirements.txt

# Anwendung starten
python main.py
```

### Standalone-EXE selbst kompilieren (PyInstaller)
```bash
pip install pyinstaller
python build_exe.py
```
Erzeugt automatisch den portablen Build unter `dist/theHunter_Primal_Editor/` sowie das fertige Release-Archiv `theHunter_Primal_Inventory_Editor_v1.3.0.zip`.

### Tests ausführen
```bash
pytest
```

---

## Savegame-Sicherheit, Multi-User-Erkennung & Backup-System

1. **Automatische Multi-User Steam-Save-Erkennung:** Durchsucht automatisch `Steam\userdata\<Steam-ID>\322920\remote\tHPsave.sav` und erkennt bei mehreren Accounts den aktiven Steam-Nutzer über die Windows Registry (`ActiveUser`) oder bietet einen Auswahldialog.
2. **Automatisches & Manuelles Sicherheits-Backup:** Beim Speichern wird automatisch eine Kopie im Format `tHPsave.sav.bak_YYYYMMDD_HHMMSS` angelegt; zusätzlich jederzeit per Klick auf `Backup erstellen` im Profil-Tab.
3. **Vollständige Datenerhaltung:** Alle JSON-Strukturen und Datentypen des Spiels bleiben beim Speichern vollständig erhalten.
