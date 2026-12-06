# theHunter: Primal – Konsolidierte Reverse-Engineering- & Projekt-Referenz

> **Zweck dieses Dokuments:** Zentrale, verifizierte Referenz für zukünftige Chats rund um *theHunter: Primal* (`thehunterprimal.exe`), den Savegame- & Live-Editor sowie den 32-Bit-Trainer. Alle Widersprüche aus älteren Notizen wurden gegen den aktuellen Editor-Code und den laufenden Spielprozess via Cheat Engine abgeglichen und bereinigt.

---

## 1. Spiel-Binary, Engine & Savegame-Grundlagen
- **Executable:** `thehunterprimal.exe` (32-Bit x86 ohne ASLR, ImageBase `0x00400000`, Größe `0x1026000` / `16.932.864` Bytes; `.text` `0x00401000`, `.rdata` `0x00BD6000`, `.data` `0x00D9C000`).
- **Engine / Laufzeit:** Avalanche Apex-Engine mit Havok-Physik, Direct3D 9 (`d3d9.dll`, `d3dx9_42.dll`), FMOD (`fmodex.dll`, `fmod_event.dll`), CEF (`libcef.dll`), MSVC8-Runtime (`MSVCR80.dll`, `MSVCP80.dll`), eingebettetes Python 2.7 (`python27.dll`), Steam AppID `322920`.
- **Savegame-Pfad:** `Steam\userdata\<SteamID>\322920\remote\tHPsave.sav` (JSON-Format; aktive Steam-ID unter Windows via Registry `ActiveUser`).
- **Savegame-Struktur (`tHPsave.sav`):**
  - **Überlebende (`avatar_id`):** `1000000`–`1000003` (4 spielbare Charaktere).
  - **Inventar-Slots:**
    - `1` = Rucksack (10×3 Raster), `2` = Primärwaffe, `3` = Sekundärwaffe, `4` = Tertiärwaffe/Nahkampf.
    - `5–7` = Visiere/Scopes für Waffe 1–3, `8–10` = Munition für Waffe 1–3, `11–12` = Schnellzugriff-Tools.
    - `18` = Oberteil, `19` = Hose, `20` = Schuhe, `21` = Hut/Helm, `22` = Handschuhe, `24` = Brille.
  - **Fog of War (`world_map`):** `64×64`-Bitmaske (4096 Zellen = 512 Bytes), `zlib`-komprimiert und Base64-kodiert (organische Insel-Maske: 2.615 Zellen / ~63,8 %).
  - **Weitere Felder:** `unlocked_items` (7 Baupläne), `seen_intro`, 25 Lager-Spawnpunkte.
- **Spieler-VTable-Signatur:** `0x00CFD20C` (zur Unterscheidung Spieler vs. Dino/NPC bei geteilten Engine-Funktionen).
- **Debug-Tipp:** Bei fehlgeschlagenen Metrik-Uploads schreibt das Spiel JSON-Logs ins Spielverzeichnis (`*_trackKillAnimal_error.err`, `*_trackConfirmKill_error.err`) mit exakten Feldern wie `share`, `xp_gained`, `tokens_gained`, `score`, `trophy_integrity`.

---

## 2. Statische Manager-Pointer (32-Bit, verifiziert inkl. RTTI)
Alle Pointer liegen im statischen `.data`/`.bss`-Bereich von `thehunterprimal.exe` (`0x012631EC`–`0x01263244`):

| Adresse | RTTI-Klassenname | Funktion / Inhalt |
|---|---|---|
| `0x012631EC` | `NGraphicsEngine::CCameraManager` | `+0x40..+0x7F`: 4×4 Kamera-Weltmatrix (`+0x40` Right, `+0x50` Up, `+0x60` Back, `+0x70` Pos); `+0x100`: `view_proj` (16× float für 3D-ESP). Blickrichtung 2D: `yaw_deg = atan2(-back_x, back_z)` |
| `0x012631F0` | `NGraphicsEngine::CRenderBlockFactory` | RenderBlock-Factory der Engine |
| `0x012631F4` | `CWorldTime` | `+0x20` (float): Tageszeit `[0.0 .. 24.0)`; `+0x24` (float): Time-Scale (Standard `12.0`, `0.0` = eingefroren) |
| `0x01263200` | `CPhysicsSystem` | `+0x30` (3× float): World-to-Physics Origin-Offset (für Live-Teleport nötig!) |
| `0x01263204` | `CPlayerGroupManager` | Gruppen-/Multiplayer-Verwaltung |
| `0x01263208` | `CCharacterManager` | `+0x78..+0x7C`: `std::vector<CPlayer*>` (lokaler Spieler = erstes Element) |
| `0x01263214` | `CTerrainMap` | `+0x331008`: `512×512` `uint16` globale Heightmap (`WORLD_SIZE = 32768.0`, `WORLD_HALF = 16384.0`, `HEIGHT_SCALE = 2200.0`) |
| `0x0126321C` | `CItemManager` | `+0xB0..+0xB4`: `std::vector<InventoryItem>` (Stride `0xC0` / 192 Bytes) |
| `0x01263220` | `CReserve` *(ehem. `CAnimalManager`)* | `+0x28` PopulationManager → `+0x30..+0x34` `std::vector<Bucket*>` (`Bucket+0x04` = `AnimalDef*`, `+0x30..+0x34` = `std::vector<CAnimal*>`) |
| `0x01263230` | `CLandscapeManager` | `+0x2C` Sky → `+0xDE8` WeatherObject (`+0x1B8` weather_time, `+0x1C0` severity `0.0..2.0`, `+0x1D4` target_sev, `+0x1D8` trans_time, `+0x222` uint8 trans_active) |
| `0x01263244` | `CChestSpawnSystem` | `+0x108..+0x10C` Gruppen (Stride `0x44`) → `+0x30..+0x34` SpawnPoints (Stride `0x24`: `+0x00 == 1` gespawnt, `+0x14` `CChestSpawnPoint*`, `+0x18` `boost::sp_counted_impl_p*`, `+0x74` Pos, `+0xF0..+0xF4` Items mit Stride `0x28`: `+0x04` Name-`std::string`, `+0x1C` Item-ID, `+0x24` Qty) |

**Welt- ↔ 4K-Karten-Umrechnung (`4096×4096 px`):**
- Weltgröße `32768.0` (`±16384.0`): `map_x = 2048.0 + world_x / 8.0`, `map_y = 2048.0 + world_z / 8.0`.

---

## 3. Spieler-Struktur (`CPlayer`, `CCharacter`, `CPlayerProgress`, `CHunterMate`)
Ausgehend von `CPlayer* = [[[0x01263208] + 0x78]]`:

| Basis | Offset | Typ | Bedeutung |
|---|---|---|---|
| `CPlayer` | `+0x1C` | `ptr` | `CCharacter` Base-Subobjekt (`+0x100` → `CPfxCharacterInstance` → `+0x84` `hkpCharacterProxy` → `+0x10` Velocity 3× float, `+0x30` `hkpShapePhantom` → `+0x18` `hkMotionState` → `+0x30` lokale Physik-Pos) |
| `CPlayer` | `+0x15D4` | `ptr` | `CCharacter*` (`+0xA4` MaxHP `f32`, `+0xA8` CurHP `f32`, `+0x480` → `CInventory*`) |
| `CPlayer` | `+0x192C` | `ptr` | Health-Mirror-Pointer (`+0x1C`) |
| `CPlayer` | `+0x1934` | `ptr` | `CPlayerProgress*` (`+0x3C` Survival-Bonus `f32`, `+0x40` Max-Bonus `f32`, `+0x48` Tokens `i32`, `+0x4C` Level `i32`) |
| `CPlayer` | `+0x1950` | `i32` | Aktuelle Steine (Rocks) |
| `CInventory` | `+0x34` | `ptr` | `CHunterMate*` → `+0x13C` Map-Widget (`+0x53C` letzte FOW-Pos, `+0x54C` Ptr auf 512-Byte FOW-Bitmaske, `+0x6FC` Marker-Vektor `+0x04/+0x08` → Marker `+0x04` 3× float Pos, `+0x2C` uint8 active, `+0xC8` uint32 order) |

---

## 4. Inventar- & Item-System (`CItemManager`) & Main-Thread-Ausführung

### Korrektur: `InventoryItem` (RAM-Vektor) vs. `ItemParams` (`AddItem`-Aufruf)
> **Wichtig:** Im älteren Dokument waren die `guid`-Offsets zwischen `InventoryItem` und `ItemParams` vermischt. Beide sind 192 Bytes (`0xC0`) groß, unterscheiden sich aber um **4 Bytes** beim `std::string` (MSVC8 Allocator-Proxy):

- **`InventoryItem` im RAM (`[CItemManager + 0xB0 .. +0xB4]`, verifiziert am lebenden Prozess):**
  - `+0x00` (`int32`): `item_id` (interne Avatar-Parts haben `>= 1000000`, gelöschte `<= 0`)
  - `+0x04` (`int32`): `count` (`-2` / `0xFFFFFFFE` für Waffen, Scopes, Kleidung & Tools; positive Werte für Munition/Verbrauch)
  - `+0x08` (`int32`): `equip_slot` (`1` = Rucksack)
  - `+0x0C` (`uint32`): MSVC8 `std::string` Allocator-Proxy
  - `+0x10..+0x1F`: `guid` inline SSO-Buffer (oder Heap-Pointer bei `cap >= 16`)
  - `+0x20` (`uint32`): `guid` Länge (`len`)
  - `+0x24` (`uint32`): `guid` Kapazität (`cap = 15` für SSO)
  - `+0x28` (`int32`): `local_id` (**muss eindeutig und `> 0` sein**, sonst schlägt `EquipItem` fehl!)

- **`ItemParams` für `CItemManager::AddItem` (`0x006123C0`, `__stdcall(mgr, params)`):**
  - `+0x00..+0x08`: `item_id`, `count`, `slot`
  - `+0x0C..+0x1B`: `guid` ASCII-Bytes (kein Proxy-Feld)
  - `+0x1C` (`uint32`): `len`, `+0x20` (`uint32`): `cap = 15`
  - `+0x28` (`int32`): `local_id`, `+0x80..+0x88` (3× float): `(1.0, 1.0, 1.0)`

### Relevante Engine-Funktionen (`CItemManager` / Waffen)
- `FN_EQUIP_ITEM`: `0x00611680` (ruft intern `0x00612B60` auf)
- `FN_REFRESH_WEAPONS`: `0x00611CF0` (wichtig beim Live-Refresh ausgerüsteter 3D-Waffenmodelle)
- `FN_ADD_ITEM`: `0x006123C0`
- `FN_REMOVE_ITEM`: `0x00612970`
- `FN_SWITCH_WEAPON_SLOT`: `0x00645290`
- `FN_HOLSTER_WEAPON`: `0x006476A0`

### Sichere Main-Thread-Ausführung (`PeekMessageA` IAT-Hook)
- `CreateRemoteThread` kann unter WoW64 fehlschlagen oder Race-Conditions mit Engine-Managern auslösen.
- **Lösung:** Temporärer Hook am statischen IAT-Slot `0x00BD66B4` (`USER32.dll!PeekMessageA`): RWX-Buffer mit Flag, `pushad; mov eax, stub; call eax; popad; mov eax, orig_peek; jmp eax` schreiben, IAT-Slot per `VirtualProtectEx` kurzzeitig umleiten, auf Flag-Reset warten, IAT wiederherstellen und Buffer nach kurzem Delay (`~20 ms`) freigeben.

---

## 5. Schadens-, Blutungs-, Score- & Trophy-System (`CAnimal` & `AnimalDef`)

### Ablauf bei einem Treffer
1. **`CAnimal::OnHit` (`0x005E2090`):** Prüft `[animal_def + 0x248]` (Dinos nutzen das Blutungs-System, legt Wunde über `0x005E50E0` im Vektor `[animal + 0x1404..0x1408]`, Stride `0xC8`, an).
2. **`CAnimal::ProcessWounds` (`0x005E2C60`):** Iteriert unverarbeitete Wunden (`byte [wound+0x00] == 0`), liest Sofort-Schaden `[wound+0x14]` (`0x005E2D51`), ruft `AddPlayerDamage` (`0x005E7ED0`) und `InflictDamage` (`0x005E2F90`) auf. Bei normalen Dino-Körpertreffern ist `[wound+0x14]` oft `0.0f`.
3. **`WoundBleed` (`0x006CEC60`):** `bleed_dmg = bleed_rate * dt` (`0x006CED1A`), addiert auf `[ebx+0x10]` (`InflictDamage` `0x005E2F5C`) und ruft `AddPlayerDamage` (`0x006CED73`) auf. `[esp+0x24]` ist `CAnimal*` (`NULL` beim Spieler).
4. **`CAnimal::AddPlayerDamage` (`0x005E7ED0`):** Speichert `{float dmg, uint32 attacker_id}` in `[animal + 0x14F0]` und Gesamtschaden in `[animal + 0x1500]`; clampt automatisch auf `MaxHP - [animal + 0x1500]`.
5. **`GetDamageShare` (`0x006A6B80`, Aufruf `0x006A6E30`):** `share = min(1.0, ceil((player_damage / max_hp) * 100.0) * 0.01)` – multipliziert Geld und XP.
6. **`OnAnimalKilled` (`0x005E5530` → `0x005E57C0`) & `CAnimal::CalculateScore` (`0x005E7CF0`, `edx = CAnimal*`):**
   - `wound_time` → `[animal + 0x1370]`, `trophy_integrity` (`0.0–1.0`, aus Summe `[wound+0xC0] / [animal_def+0x274BC]`) → `[animal + 0x1374]`, Score → `[animal + 0x1378]`.
   - Formel: `Score = (def->m_scoreBase * 100.0) + ((weight - min_w) / (max_w - min_w)) * trophyIntegrity * 250.0`.

### Wichtige Offsets (`CAnimal` & `AnimalDef`)
| Struct | Offset | Typ | Bedeutung |
|---|---|---|---|
| `CAnimal` | `+0x11FC` | `ptr` | Normalisierte Weltkoordinaten `[0..1]` (`nx, nz, nx, nz`) |
| `CAnimal` | `+0x1200` | `ptr` | Quetzalcoatlus-Flugbahn-State (`+0x8C..+0x94` aktuelle Flugpos X, Y, Z) |
| `CAnimal` | `+0x121C` | `uint32` | Status-Flags (`0x80` = im 3D-Streaming gespawnt, `0x200` = ausgeweidet/harvested) |
| `CAnimal` | `+0x1220` / `+0x1318` | `ptr` | DefWrapper / Population-Bucket (`[+0x04]` → `AnimalDef*`) |
| `CAnimal` | `+0x1234` | `uint32` | Geschlecht (`0` = ♂, `1` = ♀) |
| `CAnimal` | `+0x126C` | `ptr` | Render-Komponente (`+0x0C` → `+0x150` Renderable-Entry; Model-Objekt `+0x10A` Liniendicke `uint8`, `+0x10C` RGBA, `+0x114` Flag `0x01`) |
| `CAnimal` | `+0x128C` / `+0x1290` | `uint32` | Aktueller / vorheriger AI-State (`1` Idle, `6` Dead, `0x0A` Aggro, `0x0D` Ragdoll/Harvestable) |
| `CAnimal` | `+0x134C` | `float` | Current HP (**zuverlässiges Tot-Kriterium:** `<= 0.0f`) |
| `CAnimal` | `+0x1350` | `float` | Custom Max HP (falls `> 0`, sonst `AnimalDef+0x1CC`) |
| `CAnimal` | `+0x1354` | `float` | Weight (kg) |
| `CAnimal` | `+0x1370` / `+0x1374` / `+0x1378` | `float` | Wound Time / Trophy Integrity / Trophy Score |
| `CAnimal` | `+0x1404..+0x1408` | `vec` | Wunden-Vektor (Stride `0xC8`, `+0x14` Sofort-Schaden, `+0xC0` Trophy-Damage) |
| `CAnimal` | `+0x141C` | `uint32` | Variations-ID (`1` = Normal, `0` oder `2` = Spezial/Selten – **fällt beim Tod/Schlaf oft auf 0**, nicht als Lebend-Flag nutzen!) |
| `CAnimal` | `+0x1458` / `+0x1464` | `3× float` | `pos_prev` / `pos` (X, Y, Z) |
| `CAnimal` | `+0x14F0` / `+0x1500` | `vec` / `float` | Player-Damage-Vektor (`{dmg, attacker_id}`) / Gesamtschaden |
| `AnimalDef` | `+0x10` | `std::string` | Interner Artname (`+0x10` Buf, `+0x20` Len, z. B. `animal.t_rex_agent`) |
| `AnimalDef` | `+0x2C/+0x30` | `vec` | Modell-/Variations-Tabelle (`68 B`/Eintrag: `+0x04` Male `.cdoll`, `+0x20` Female `.cdoll`) |
| `AnimalDef` | `+0x1CC` | `float` | Default Max HP |
| `AnimalDef` | `+0x1D0/+0x1D4`, `+0x1DC/+0x1E0` | `float` | Male / Female Min/Max Weight |
| `AnimalDef` | `+0x248` | `bool` | Nutzt Blutungs-System |
| `AnimalDef` | `+0x274BC` / `+0x274C0` | `float` | Trophy-Integrity-Faktor / Score-Basis (`* 100.0`) |

---

## 6. Verifizierte Live-Cheats & AOBs (13 Cheats, Stand `trainer_cheats.py`)

> **Bereinigter Widerspruch:** Der ältere Hinweis, `godmode` und `stamina` würden in der aktuellen Steam-Version 0 Treffer liefern, ist **falsch** – beide AOBs treffen im laufenden Prozess eindeutig. Außerdem wurde der alte `INJECT_HAVOK_SPEED` (`0x007A6EB4`) im Editor durch einen ruckelfreien **Horizontal-Velocity-Speedhack** (`0x0071D60B`) ersetzt.

| Cheat | AOB-Signatur (Auszug) | Verifizierte Adresse | Patch / Mechanik |
|---|---|---|---|
| **Unlimited Health** | `D9 91 A8 00 00 00 D9 81 A4 00 00 00 DE D9 DF E0` | `0x006CE410` | Kopiert `[ecx+0xA4]` (MaxHP) nach `[ecx+0xA8]` |
| **Unlimited Stamina** | `DD D9 D9 5C 24 08 D9 44 24 08 D9 59 40 59 C2 04 00` | `0x006A9A34` (`+0x0A`) | Überspringt `fstp [ecx+0x40]`, wenn neuer Wert `< [ecx+0x40]` |
| **Speedhack (Glitch-Free)** | `D9 47 08 88 44 24 50 D9 5C 24 68 88 8C 24 90 00 00 00` | `0x0071D60B` (`+0x0B`) | Multipliziert `[esp+0x64]` & `[esp+0x6C]` (X/Z), wenn `[[ebx+0x0C]] == 0x00CFD20C` |
| **Fly Skript** | `8B FB B9 10 00 00 00 8B F0 F3 A5 5F 5E 5B 8B E5 5D` | `+0x09` | Prüft `[edi-0xE0] == 0x00CFD20C`, liest `GetAsyncKeyState`, synct `cave+0x04..0x0C` |
| **MaxSlope & Wall Climb** | `8B 45 08 D9 44 24 04 8B 88 84 00 00 00 D9 99 A4 00 00 00 ...` & `8D 4C 24 30 51 8B 8B 84 00 00 00 E8 40 56 30 00` | `+0x0D` & `+0x05` | Schreibt `-1.0f` nach `[ecx+0xA4]` und skaliert Wandkletter-Velocity |
| **No Reload** | `8B 8B 34 01 00 00 8B C1 C1 E8 08 83 E8 01 C1 E0 08 33 C1` | `+0x0B` | `83 E8 01` → `83 E8 00` (bitgepackte Magazin-Muni in `[ebx+0x134]`) |
| **Unlimited Ammo** | `51 56 8B 70 2C 57 8B 7E 50 57 E8 61 62 58 00 ...` & `8B 7C 24 4C 29 7B 04 68 84 54 CE 00 ...` | `+0x00` & `+0x04` | Blockiert Save-Abzug (`[esp+0x08] < 0`) und RAM-Abzug (`edi > 0`) |
| **No Recoil** | `D9 81 C0 01 00 00 D9 81 BC 01 00 00 ...` & `DD D8 8B C1 D9 80 B8 01 00 00 ...` | `+0x00` & `+0x04` | Nullt `[ecx/eax + 0x1AC..0x1CC]` (9 DWords) |
| **No Sway** | `D9 00 5F D8 44 24 0C 5E D9 18 D9 45 00 D8 44 24 0C ...` | `+0x03` & `+0x0D` | `90 90 90 90` an beiden Stellen |
| **One Hit Kill** | Instant: `8B 97 04 14 00 00 D9 44 2A 14 ...`<br>Bleed: `8B 73 04 D9 44 37 04 D8 4C 24 20 ...` | `0x005E2D4B` (`+0x06`)<br>`0x006CED17` (`+0x03`) | Setzt `999999.0f` vor `AddPlayerDamage` (nur wenn `[esp+0x24] != 0` bei Bleed) → 100 % Share |
| **Max Trophy Score** | `D9 5C 24 04 D9 44 24 0C D9 04 24 ...` & `DE C1 D9 5C 24 0C D9 44 24 0C 83 C4 10 C3` | `+0x04` & `+0x02` | Setzt `max_w` & `trophyIntegrity = 1.0f`, multipliziert `st(0)` mit `score_mult` |
| **Dinos einfrieren** | Boden: `89 96 34 01 00 00 74 58 D9 86 38 01 00 00 ...`<br>Flug: `D9 83 58 01 00 00 ...` & `D9 45 0C DD 05 48 77 D2 00 ...` | `0x007A6C3F`<br>+ 2× `fldz` | Nullt alle 3 Achsen (`+0x12C..+0x134`) + Spline-Speed & Lerp-`dt` (Spawning bleibt aktiv) |
| **Friedliche Dinos & Stealth** | 3× Aggro (`Angry`, `FindTargetPlayer`, `EatPlayer`) + 3× `CThreatenedSense` (`Smell` `0x0068071E`, `Hearing`, `Vision`) | div. | Einzeln oder als Ghost-Gruppe schaltbar |

---

## 7. Native 3D-Outlines, Dino-Varianten, KI & 3D-Assets
- **Native 3D-Outlines:** `CAnimal::UpdateOutline` (`0x005E6350`, Original `55 8B EC`) mit `C2 0C 00` (`ret 0x0C`) patchen; Flags/Dicke/RGBA an `CAnimal + 0x126C → +0x0C → +0x150` (`+0x20` Bit `0x04`) bzw. Model-Objekt (`+0x10A` Dicke `1–20`, `+0x10C` RGBA, `+0x114` Flag `0x01`).
- **22 Dino-Modelle (`variation` `+0x141C` × `gender` `+0x1234`):** Änderungen vor Betreten der ~200 m Streaming-Distanz greifen beim Laden sofort. `t_rex_05_male.cdoll` (Alpha / Egg-Mama, 350k HP) lässt sich per In-Place-Patch (`19 Bytes`) im normalen T-Rex-Bucket (`Var 0 ♀`) freischalten.
- **KI / Behavior-Tree:** 19 Stellen schreiben direkt in `[animal+0x128C]` (inkl. Rudel-Setter), `CAnimal::Update` (`0x005E3430`), ActionConditions (`0x00699A20`, `0x00699BD0`, `0x00699F70`, `0x0069A490`, `0x0069A5C0`), `OnAttack` (`0x005EC580`).
- **Archive & Meshes:** `game\archives\pc0..pc2.tab/.arc` (Alignment 2048, 12-Byte `(hash, offset, size)` → zlib-SARC v2); `RBMDL v1.13.0` (`*_lod1-a.rbm`, Blocktyp `0x5E657F20`, Sentinel `0x89ABCDEF`, Cornea-Flag `0x4` braucht `alphaMode: "BLEND"`).

---

## 8. Build-, WoW64- & UI-Fallstricke
- **WoW64 (64-Bit Python → 32-Bit Spiel):** `TH32CS_SNAPMODULE | TH32CS_SNAPMODULE32` (mit Retries bei `ERROR_BAD_LENGTH = 24`); 32-Bit-Exports (z. B. `GetAsyncKeyState`) aus der PE-EAT des Zielprozesses lesen; vor `.text`-Patches `VirtualProtectEx(..., PAGE_EXECUTE_READWRITE)`.
- **`keystone-engine`:** `rep movsd` wirft `KS_ERR_ASM_MNEMONICFAIL` → `rep movsd dword ptr es:[edi], dword ptr [esi]` oder `.byte 0xF3, 0xA5` nutzen; PyInstaller braucht `--add-binary=<keystone_dir>\keystone.dll;keystone`.
- **Windows / PyQt6:** `Path.is_dir()`/`glob()` auf RAW-Laufwerken in `try ... except OSError:` kapseln (`WinError 1005`); `RegisterHotKey` mit `MOD_NOREPEAT` (`0x4000`) & `Ctrl+F1..F10`; `QSlider`/`QDoubleSpinBox` in `QScrollArea` mit `wheelEvent` ignore; `.ico` mit `bitmap_format="bmp"`; ESP-Overlay erfordert Fenster-/Borderless-Modus + Division durch `devicePixelRatioF()`.
