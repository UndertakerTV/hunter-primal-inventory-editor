# theHunter: Primal – Savegame & Inventory GUI Editor

Ein professioneller, nativer GUI-Editor für *theHunter: Primal* (`tHPsave.sav` / JSON), der das Ingame-Inventarsystem mit authentischer Dark-Military-Grafik, interaktiven Drag-and-Drop-Slots, Echtzeit-Validierung, visuellem Outfit-Manager, interaktiver 4K-Weltkarte, Charakterauswahl, Loadout-Presets und vollständiger Savegame- & Welteinstellungen detailgetreu nachbildet.

![theHunter: Primal GUI - Inventar & Ausrüstung](assets/images/screenshot_page_inventory.png)

---

## Inhaltsverzeichnis
- [Highlights & Kernfunktionen](#highlights--kernfunktionen)
- [Live-Modus (Laufendes Spiel)](#live-modus-laufendes-spiel)
- [Die 5 Hauptansichten](#die-5-hauptansichten)
  - [1. 🎒 Inventar & Ausrüstung](#1--inventar--ausrüstung)
  - [2. 🗺 Karte & Spawnpunkte](#2--karte--spawnpunkte)
  - [3. 👤 Charakterauswahl](#3--charakterauswahl)
  - [4. ⚙️ Spieler- & Welteinstellungen](#4-️-spieler--welteinstellungen)
  - [5. ⚡ Live-Cheats, Dino-ESP & Live-Weltsteuerung](#5--live-cheats-dino-esp--live-weltsteuerung)
- [Spezialfunktionen im Detail](#spezialfunktionen-im-detail)
  - [1-Klick-Outfits & Kleidungssets](#1-klick-outfits--kleidungssets)
  - [Echtzeit Item-Katalog (F2) & Waffen-Zuordnung](#echtzeit-item-katalog-f2--waffen-zuordnung)
  - [Savegame-Verwaltung, Backup-System & Schnell-Boost](#savegame-verwaltung-backup-system--schnell-boost)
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

- **Live-Modus & Savegame-Automatik**:
  - **Spiel geschlossen:** Lädt und speichert wie gewohnt direkt deine `tHPsave.sav`-Datei (inklusive automatischem Backup).
  - **Spiel gestartet (`thehunterprimal.exe`):** Wechselt automatisch in den `[LIVE: theHunterPrimal.exe]`-Modus, liest das aktuelle Inventar alle 1,5 Sekunden aus dem RAM und überträgt Änderungen per `Strg + S` direkt ins laufende Spiel.

- **Intuitive 5-Seiten-Navigation**:
  - Ergonomische Tab-Reihenfolge im oberen Header:
    `[ 🎒 Inventar ]` `[ 🗺 Karte & Spawnpunkte ]` `[ 👤 Charakter ]` `[ ⚙️ Spieler & Welt ]` `[ ⚡ Cheats ]`
  - Direkte Shortcuts:
    * **Strg + 1**: Inventar & Ausrüstung
    * **Strg + 2**: Karte & Spawnpunkte
    * **Strg + 3**: Charakterauswahl
    * **Strg + 4**: Spieler & Welt
    * **Strg + 5**: Live-Cheats & Dino-ESP
  - Rechtsbündige Schnell-Aktionen: `[ ⚡ Presets ▾ ]` und `[ 🗑 Inventar leeren ]`.

- **Interaktive 4K-Weltkarte, Live-Radar & Spawnpunkt-Manager ("🗺 Karte & Spawnpunkte")**:
  - Gestochen scharfe, voll zoombare und verschiebbare 4096×4096 px Satellitenkarte von *Primal Eden* mit **einheitlicher, überlappungsfreier Top-Toolbar** (`🦖 Dinos`, `★ Spezial`, `📦 Kisten`, `🏕 Lager`, `🧭 Spieler`, aufklappbarer `Filter`-Drawer sowie Zoom- & Nebelsteuerung).
  - **Live-Dino- & Kisten-Radar:** Zeigt alle gespawnten Dinos (mit offiziellen HunterMate-Silhouetten, goldener Hervorhebung für Spezial-Varianten) und Ausrüstungs-Kisten in Echtzeit auf der Karte.
  - **Visuelles Kisten-Popup:** Linksklick auf eine Kiste öffnet ein Popup mit den **echten Item-Bildern**, deutschen Namen, Stückzahlen und 1-Klick-Teleport.
  - **Drehbare Spieler-Blickrichtung:** Der grüne Spieler-Marker zeigt Position, Sichtkegel und aktuelle Blickrichtung live aus dem Spiel.
  - **Rechtsklick-Aktionen:** Rechtsklick auf einen Dino öffnet den **3D-Skin-Picker** oder teleportiert direkt dorthin; Rechtsklick auf eines der 25 Lager erlaubt **Live-Teleport** oder **Spawnpunkt im Savegame festlegen** (inkl. visuellem Toast-Feedback).
  - **Zentrale Steuerung des Nebels des Krieges (Fog of War):** Exklusiv auf dieser Seite gebündelt mit 3 Savegame-Aufdeckmodi (*Insel*, *Block 64×64*, *Reset*) und lokaler Sicht-Umschaltung `👁 Nebel`.

- **Aufgeräumtes Spieler- & Welteinstellungen-Dashboard ("⚙️ Spieler & Welt")**:
  - **Spieler-Attribute & Ressourcen**: Tokens (`tokens`), Erfahrungspunkte (`xp`), Gesundheit (`health`), Steine (`collectable.rock`) mit Max- & Heil-Schnelltasten.
  - **Intro überspringen**: 1-Klick-Checkbox für `seen_intro`, um direkt am gewählten Spawnpunkt ohne Fallschirmsequenz zu starten.
  - **Freigeschaltete Baupläne / Items**: Interaktive Checkliste für `unlocked_items` (Transmitter, Axt, Armbrust, Munition etc.) mit Schnellwahltasten `[ Alle freischalten ]` und `[ Alle sperren ]`.
  - **Welt & Umwelt**: Aufgeräumtes, fokussiertes Design mit stufenlosem Schieberegler für Tageszeit (`world.time_of_day`) von 0.0 bis 24.0 Uhr mit 4 Schnellwahl-Buttons (*Morgen*, *Mittag*, *Abend*, *Nacht*) sowie Sturmstärke (`world.severity`, *Ruhig*, *Normal*, *Starker Sturm*).
  - **Neue Savegame-Verwaltung & Datei-Info**: Ersetzt die toten, ungenutzten Ingame-Dino-Kills vollständig. Bietet Anzeige von Pfad (mit Ellipsis bei Überlänge), Dateigröße, letzter Änderungszeit, 1-Klick-Öffnen im Windows Explorer, manuelle Zeitstempel-Backups und Sofort-Maximierung aller Werte.

- **Visuelle Charakterauswahl ("👤 Charakter")**:
  - Wähle deinen Überlebenden aus allen 4 Ingame-Charakteren (2 männliche, 2 weibliche Pioniere).
  - Interaktive, animierte Auswahlkarten mit Neon-Leuchtrahmen und automatischer Synchronisation der Avatar-ID (`1000000`–`1000003`).

- **Authentisches Dark-Military Inventar-Canvas ("🎒 Inventar")**:
  - Scharfe, skalierbare Vektor-Panels mit echten Drop-Slots und Platzhalter-Silhouetten.
  - Echtes 2-Spalten-Waffenlayout (2x1 Spans) für Langwaffen und Großkaliber.
  - Vollflächiger vertikaler `KATALOG`-Schubladen-Button über die gesamte Fensterhöhe am rechten Rand.
  - Dynamisches Drag-and-Drop-Feedback: Neon-Grün (`#2ECC71`) bei gültigen Slots, Warn-Rot (`#E74C3C`) bei ungültigen Slots.

---

## Live-Modus (Laufendes Spiel)

Sobald *theHunter: Primal* (`thehunterprimal.exe`) gestartet ist und sich ein Charakter im Spiel befindet, erkennt der Editor den Prozess automatisch über die Windows-API (`src/core/live_memory.py`):

- **Automatische Synchronisation:** Alle 1,5 Sekunden gleicht der Editor das Inventar im Hintergrund mit dem Spiel ab – pausiert jedoch sofort, sobald du im Editor ungespeicherte Änderungen hast oder ein Item ziehst.
- **Direktes Speichern (`Strg + S`):** Änderungen an Waffen, Munition, Scopes, Tools, Kleidung und Rucksack werden über einen Main-Thread-Hook direkt in den `CItemManager` des laufenden Spiels geschrieben (inklusive automatischem Ausblenden alter 3D-Waffenmodelle und Neuladen der ausgerüsteten Slots).
- **Nahtloser Fallback:** Wird das Spiel beendet (oder befindet es sich noch im Hauptmenü), wechselt der Editor automatisch zurück in den klassischen `tHPsave.sav`-Dateimodus.
- **Komfort-Option beim Ablegen/Löschen:** Die Sicherheitsabfrage beim Ablegen auf den Boden bietet eine Checkbox *„Dieses Fenster nicht mehr anzeigen“* (dauerhaft gespeichert über `QSettings`).

---

## Die 5 Hauptansichten

### 1. 🎒 Inventar & Ausrüstung
Die primäre Arbeitsfläche für Waffen, Visiere, Munition, Werkzeuge, den 10×3-Rucksack sowie das Puppen-Kleidungsraster. Am rechten Rand erstreckt sich der Ausklapp-Button für den Item-Katalog über die volle Fensterhöhe:
![Inventar & Ausrüstung](assets/images/screenshot_page_inventory.png)

---

### 2. 🗺 Karte & Spawnpunkte
Vollständig navigierbare 4K-Inselkarte mit einheitlicher Top-Leiste, Live-Dino- & Kisten-Radar, 3D-Skin-Auswahl, visuellem Kisten-Inhalt-Popup, Rechtsklick-Lager-Steuerung und zentralem Nebel des Krieges:
![Karte & Spawnpunkte](assets/images/screenshot_page_map.png)

- **Live-Radar & Layer-Pills:** Einheitliche Umschalter für *Dinos*, *Spezial*, *Kisten*, *Lager* und *Spieler* plus ausklappbarem Filter für Dino-Arten, Icon-Größe (`16–60 px`) und Savegame-Nebel.
- **Kisten-Inhalt mit echten Item-Bildern:** Linksklick auf eine Kiste zeigt alle enthaltenen Gegenstände inkl. offizieller Item-Icons, Stückzahl und direktem Teleport-Button; Doppelklick teleportiert sofort.
- **Lager & Spawnpunkte (25 Camps):** Rechtsklick auf ein Lager bietet Live-Teleport sowie *„Als Spawnpunkt im Savegame festlegen“* mit grünem Toast-Feedback.
- **Zentraler Fog of War:** Schnellumschaltung zwischen den 3 verifizierten Savegame-Bitmask-Modi (*Insel*, *Block 64×64*, *Reset*) und lokaler Sicht-Umschaltung `👁 Nebel`.

---

### 3. 👤 Charakterauswahl
Wähle deinen Überlebenden mit einem Klick aus den 4 detaillierten Charakterkarten aus:
![Charakterauswahl](assets/images/screenshot_page_character.png)

---

### 4. ⚙️ Spieler- & Welteinstellungen
Fokussiertes Dashboard für Währung, XP, Gesundheit, freigeschaltete Baupläne, Tageszeit, Wetter sowie die neue Savegame-Verwaltung:
![Spieler- & Welteinstellungen](assets/images/screenshot_page_player_world.png)

- **Keine toten Dino-Kills**: Da das Spiel die Kill-Statistiken weder auswertet noch speichert, wurde die Kachel entfernt und durch echte Dateiverwaltung ersetzt.
- **Keine Nebel-Dopplung**: Die Nebel-Steuerung liegt nun aufgeräumt und interaktiv ausschließlich auf Seite 2 bei der Weltkarte.

---

### 5. ⚡ Live-Cheats, Dino-ESP & Live-Weltsteuerung
Eingebetteter 32-Bit-x86-Trainer mit AOB-Code-Caves, Live-Parametern, globalen Hotkeys, nativen 3D-Ingame-Outlines, Kisten-ESP sowie Live-Steuerung für Tageszeit, Wetter, Karten-Teleport und Fog of War:
![Live-Cheats & Dino-ESP](assets/images/screenshot_page_cheats.png)

#### Dino- & Kisten-ESP (`Ctrl+F11`)
![Native 3D-Ingame-Outlines im Spiel](assets/images/screenshot_esp_outlines.jpg)

- **Native 3D-Ingame-Outlines (Silhouetten):** Nutzt den echten Fernglas-Spotting-Shader der Engine direkt auf den 3D-Dino-Modellen – gestochen scharfe Silhouetten (auch durch Vegetation) mit live einstellbarer Liniendicke (`1–20 px`, Standard `2 px`) und Farbcodierung nach Dino-Art.
- **Visueller 3D-Skin-Picker (`🎨 Skin-Vorschau…`):** Zeigt gerenderte 3D-Vorschaubilder aller **22 Dino-Varianten** (inkl. automatischer Freischaltung des **Alpha-/Mama-T-Rex `t_rex_05`** für normale T-Rexe) – ein Klick setzt Variante und Geschlecht (`♂/♀`) automatisch.
- **Spezial-/Seltene Dinos (`★ Nur Spezial`):** Erkennt seltene Farb-/Primal-Varianten automatisch, hebt sie golden hervor und zeigt in den Nametags zusätzlich Geschlecht (`♂/♀`) und HP an.
- **Flexible Darstellung:** **Ingame-Outlines**, **3D-Boxen** und **Nametags** lassen sich einzeln ein- oder ausschalten; tote (bzw. ausgeweidete) Dinos werden sauber gefiltert.
- **Kisten-ESP mit Live-Inhalt:** Zeigt alle gespawnten, noch nicht geleerten Ausrüstungs-Kisten im Umkreis inklusive exakter Item-Liste und Stückzahl an.
- **Dino-Teleport (`Ctrl+F12`):** Teleportiert alle ausgewählten (lebenden) Dinos – inklusive fliegender *Quetzalcoatlus* – 20 m vor dich.

#### Welt & Wetter (Live im laufenden Spiel)
- **Tageszeit & Zeit einfrieren:** Stufenloser 0–24-Uhr-Regler mit Presets (*Morgen*, *Mittag*, *Abend*, *Nacht*) und *Zeit einfrieren*.
- **Wetterstärke:** Live-Regler von *Klar / Sonnig (0.0)* bis *Sturm (2.0)* ohne Neustart oder Neuladen.
- **Karten-Marker-Teleport (`Ctrl+T`):** Teleportiert dich direkt an den Punkt, den du auf der Ingame-Karte (HunterMate / Tab) markiert hast – inklusive automatischer Geländehöhen-Berechnung und automatischer Synchronisation mit aktivem **Fly-Skript**.
- **Karte komplett aufdecken (Live):** Entfernt den schwarzen Fog-of-War-Schleier sofort im laufenden Spiel.

#### 12 Live-Cheats (AOB-Code-Caves)
- **Charakter & Überleben:** *Unlimited Health*, *Unlimited Stamina*
- **Bewegung & Physik:** *Speedhack v.3* (ruckelfrei), *Fly Skript* (kompatibel mit allen Teleports), *90° Wall-Climb / MaxSlope Deactivated*
- **Waffen & Kampf:** *No Reload*, *Unlimited Ammo*, *No Recoil*, *No Sway*, *One Hit Kill*
- **KI & Stealth:** *Dinos einfrieren* (inkl. Quetzalcoatlus-Flugbahn ohne Spawn-Blockade), *Friedliche Dinos & Stealth* (aufklappbare Ghost-Modus-Gruppe: Keine Aggression, Lautlos, Geruchlos & Unsichtbar)

---

## Spezialfunktionen im Detail

### 1-Klick-Outfits & Kleidungssets
Im Tab *Kleidung* der Inventaransicht öffnet `[ 👔 Outfit wählen ▾ ]` ein visuelles Popup-Menü mit echten Icons aller Set-Teile:
![Outfit Menü](assets/images/screenshot_outfit_menu.png)

- **Enthaltene Sets**: *Pioneer Gear*, *Settler Gear*, *Merc Navy*, *Merc Grunt*, *Merc Spec Ops*, *Noble Hunting (Khaki)*, *Noble Hunting (Camo)* und *XenoCorps*.
- **Intelligente Rucksack-Verlagerung**: Bestehende Kleidung wird automatisch in den Rucksack verschoben, sodass keine Ausrüstung verloren geht.

### Echtzeit Item-Katalog (`F2`) & Waffen-Zuordnung
Die am rechten Fensterrand ausklappbare Schublade erstreckt sich über die **volle vertikale Höhe des Fensters** und bietet Direktzugriff auf alle 82+ Ingame-Items:
![Item-Katalog](assets/images/screenshot_catalog.png)

- **Präzise Schrotflinten-Zuordnung**:
  - **ID 9**: 12-GA Crowdflinte (*12-GA Pump Action Shotgun*)
  - **ID 384**: Massaker-Schrotflinte (*Massacre Shotgun*)
- **Live-Suche & Filter**: Nach Name, ID oder Kategorie (*Waffen*, *Munition*, *Scopes*, *Kleidung*, *Tools*).
- **Drag & Drop**: Gegenstände direkt aus dem Katalog auf freie Slots oder in den Rucksack ziehen.
- **Doppelklick**: Rüstet das Item automatisch in den ersten passenden freien Slot aus.

### Savegame-Verwaltung, Backup-System & Schnell-Boost
Die neue Kachel auf Seite 4 bietet zentrale Kontrolle über die Savegame-Datei:
- **Aktiver Pfad & Dateigröße**: Zeigt den absoluten Speicherort (mit Mitten-Ellipsis bei Überlänge und Tooltip) und die genaue Dateigröße in KB und Bytes.
- **Letzte Speicherung**: Exakter Zeitstempel der letzten Dateiänderung.
- **`[ 📁 Im Windows Explorer öffnen ]`**: Öffnet direkt das Verzeichnis der Savegame-Datei und markiert sie.
- **`[ 💾 Sicherheits-Backup erstellen ]`**: Erzeugt manuell eine zeitgestempelte Sicherheitskopie (`tHPsave.sav.bak_YYYYMMDD_HHMMSS`).
- **`[ ⚡ Maximiere Charakter & Ausrüstung ]`**: Setzt Tokens auf **999.999**, HP auf **3.500**, schaltet **alle Baupläne** frei und aktiviert `seen_intro = True`.

### Preset-System (Loadout-Manager)
- Speichere komplette Ausrüstungs-Layouts mit einem Klick in `data/presets.json`.
- Schneller Aufruf über `[ ⚡ Presets ▾ ]` im Header oder das Menü `Bearbeiten -> Presets`.
- Beliebig viele eigene Profile (*"Sniper-Jagd"*, *"Bogen-Pirsch"*, *"Schwere Expedition"* etc.).

### Nebel des Krieges (Fog of War) & Savegame-Aufdeckung
Die Fog-of-War-Steuerung befindet sich zentral und ausschließlich auf der interaktiven Karte (**Seite 2**). Sie manipuliert das `world_map`-Bitmaskenfeld (512 Bytes komprimiert):

1. **Lokale App-Sicht (`[ 👁️ Nebel anzeigen ]`)**:
   - Schaltet die visuelle Nebel-Ebene in der Kartenansicht ein oder aus (rein visuelle Hilfe, kein Savegame-Eingriff).

2. **Die 3 Savegame-Aufdeckmodi (Bitmask-Optionen)**:
   - **Insel (Organisch)** (`[ 🏝️ Insel (Organisch) ]`): Exakt kalibrierte 512-Byte-Bitmaske, die die gesamte Insel mit allen 25 Lagern und Küstenlinien organisch aufdeckt (2.615 Zellen / ~63,8% der Karte) – identisch zum Look nach vollständiger Ingame-Erkundung.
   - **Block (64×64)** (`[ ⏹️ Block (64×64) ]`): Schreibt alle 4.096 Rasterzellen als vollständig aufgedeckt (`0xFF`) in das 512-Byte-Array für maximale Aufdeckung inklusive der Randbereiche.
   - **Reset** (`[ 🌫️ Reset ]`): Setzt alle 512 Bytes auf `0x00` zurück (vollständiger Nebel des Krieges) für einen frischen Erkundungslauf.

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
| **Strg + 2** | Navigation | Zu **Karte & Spawnpunkte** wechseln |
| **Strg + 3** | Navigation | Zu **Charakterauswahl** wechseln |
| **Strg + 4** | Navigation | Zu **Spieler- & Welteinstellungen** wechseln |
| **Strg + 5** | Navigation | Zu **Live-Cheats & Dino-ESP** wechseln |
| **Strg + F11** | Live-ESP | **Dino- & Kisten-ESP** (inkl. Ingame-Outlines) umschalten |
| **Strg + F12** | Live-ESP | Ausgewählte Dinos vor den Spieler teleportieren |
| **Strg + T** | Live-Welt | Direkt zum gesetzten **Karten-Marker** teleportieren |
| **Strg + O** | Datei | Savegame manuell über Dateidialog öffnen |
| **Strg + Shift + O** | Datei | Savegame automatisch aus dem Steam-Pfad erkennen und laden |
| **Strg + S** | Datei | Speichern (schreibt im Live-Modus ins laufende Spiel; sonst in `.sav` mit Backup) |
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

### Option A: Portable Standalone-EXE (ohne Python)
1. Lade das aktuelle Release-Archiv **[`theHunter_Primal_Inventory_Editor_v1.1.0.zip`](https://github.com/UndertakerTV/hunter-primal-inventory-editor/releases/latest)** herunter.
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
Erzeugt automatisch den portablen Build unter `dist/theHunter_Primal_Editor/` sowie das fertige Release-Archiv `theHunter_Primal_Inventory_Editor_v1.1.0.zip`.

### Tests ausführen
```bash
pytest
```

---

## Savegame-Sicherheit, Multi-User-Erkennung & Backup-System

Der Editor wurde mit Fokus auf maximale Datensicherheit und Integrität entwickelt:
1. **Automatische Multi-User Steam-Save-Erkennung**:
   - Der Editor durchsucht automatisch `Steam\userdata\<Steam-ID>\322920\remote\tHPsave.sav`.
   - **Einzelner Account**: Wird direkt beim Programmstart geladen.
   - **Mehrere Steam-Accounts**: Der Editor ermittelt primär den aktuell angemeldeten Steam-Nutzer über die Windows Registry (`HKEY_CURRENT_USER\Software\Valve\Steam\ActiveProcess` -> `ActiveUser`). Ist kein eindeutiger aktiver Account erkennbar, öffnet sich ein komfortabler **Auswahldialog** mit allen gefundenen Steam-IDs und dem jeweiligen letzten Speicherdatum.
2. **Automatisches & Manuelles Sicherheits-Backup**:
   - Beim Klick auf *Speichern* wird automatisch eine Kopie im Format:
     `tHPsave.sav.bak_YYYYMMDD_HHMMSS`
     im selben Verzeichnis angelegt.
   - Über die Kachel *Savegame-Verwaltung & Datei-Info* kann jederzeit mit einem Klick auf `[ 💾 Sicherheits-Backup erstellen ]` ein manuelles Backup generiert werden.
3. **Vollständige Datenerhaltung**:
   Alle JSON-Strukturen und Parameter bleiben unangetastet erhalten und werden mit den vom Spiel geforderten Datentypen (z. B. Fließkomma für XP, Health, Tageszeit) serialisiert.
