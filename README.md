# FM Radio receiver with digital tuning 
![Platform](https://img.shields.io/badge/Platform-Raspberry%20Pi%20Pico%20W-C51A4A?logo=raspberrypi&logoColor=white)
![Language](https://img.shields.io/badge/Language-MicroPython-3776AB?logo=micropython)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Projekt digitálně laděného FM přijímače založeného na mikrokontroléru **Raspberry Pi Pico W** a rádiovém modulu **Si4703**. Zařízení umožňuje ladění stanic pomocí rotačního enkodéru, ukládání předvoleb a zobrazování provozních parametrů i RDS informací na grafickém displeji.

Při práci byly použity nástroje umělé inteligence (Gemini). Využívána byla k debuggingu programů a vylepšení stylistiky. 

Dále pak Draw.io pro blokové schéma, Circuit Designer IDE pro zapojení a Wokwi pro prvotní simulace modulu.

### Týmové rozdělení

| Člen týmu | Role a hlavní zaměření |
| :--- | :--- |
| **Jakub Dibelka** | Finální dokumentace projektu, demo video, ladění |
| **Martin Doucha** | Ladění programu v MicroPythonu, testování periferií |
| **Matěj Jurka** | Architektura a vývoj hlavního programu v MicroPythonu, ladění |


### Základní funkce
- **Příjem a demodulace FM** (Si4703) s výstupem do sluchátek nebo reproduktoru.
- **Digitální ladění** (87,5 – 108,0 MHz) pomocí rotačního enkodéru s přepínáním kroku (`0,1` / `1,0 MHz`).
- **Ovládání hlasitosti a předvoleb** pomocí tlačítek.
- **Zobrazení údajů na OLED:** frekvence, krok ladění, hlasitost a **RDS** (název stanice, RadioText).

## Obsah
- [Lab1: Proposal and architecture](#lab1-proposal-and-architecture)
- [Lab2: Device modules](#lab2-device-modules)
- [Lab3: System integration](#lab3-system-integration)
- [Lab4: Verification and polish](#lab4-verification-and-polish)
- [Lab5: Demonstration and defense](#lab5-demonstration-and-defense)


## Lab1: Proposal and architecture

V rámci prvního cvičení jsme rozdělili role v týmu, seznámili se s dostupnými hardwarovými moduly a navrhli základní blokovou architekturu celého systému.

### Použitý hardware
| Modul / součástka | Rozhraní | Účel v projektu |
| :--- | :---: | :--- |
| **Raspberry Pi Pico W** | — | Hlavní řídicí mikrokontrolér (RP2040, MicroPython) |
| **Si4703 FM Tuner** | `I2C` | Příjem FM vysílání, demodulace audia a čtení RDS |
| **OLED displej SH1106** | `I2C` | Grafické zobrazení frekvence, kroku, hlasitosti a RDS |
| **Rotační enkodér** | `GPIO` | Plynulé ladění frekvence a přepínání kroku (`0,1` / `1,0 MHz`) |
| **Potenciometr B10K** | `ADC` / analog | Analogová regulace hlasitosti (`0–15`) |
| **Tlačítka** | `GPIO` | Načítání RDS dat (`GP16`) a přepínání předvoleb (`GP17`) |

### Blokové schéma

![Block diagram of the FM receiver](img/DE2_navrh_v5.png)


## Lab2: Device modules
Ověření funkčnost jednotlivých periferií samostatně před jejich spojením do finální aplikace.

### Schéma a tabulka zapojení (Pinout)

Všechny připojené moduly jsou napájeny z větve **3,3 V** a mají společnou zem **GND**.

![Connection of modules](img/DE2_zapojeni_v2.png)

| Modul | Pin modulu | Pin na Pico W | Fyzický pin | Poznámka / konfigurace |
| :--- | :---: | :---: | :---: | :--- |
| **OLED SH1106** | `SDA` | `GP4` | 6 | Sběrnice I2C `I2C0`, adresa `0x3C` |
| **OLED SH1106** | `SCL` | `GP5` | 7 | Sběrnice I2C `I2C0` |
| **OLED SH1106** | `VCC` / `GND` | `3V3` / `GND` | 36 / 3 | Napájení 3,3 V |
| **Si4703 FM Tuner** | `SDIO` (`SDA`) | `GP4` | 6 | Sdílená sběrnice I2C, adresa `0x10` (při resetu v `LOW`) |
| **Si4703 FM Tuner** | `SCLK` (`SCL`) | `GP5` | 7 | Sdílená sběrnice I2C |
| **Si4703 FM Tuner** | `RST` | `GP15` | 20 | Reset pin pro přepnutí čipu do 2-wire (I2C) režimu |
| **Si4703 FM Tuner** | `3.3V` / `GND` | `3V3` / `GND` | 36 / 18 | Striktně 3,3 V |
| **Rotační enkodér** | `CLK` | `GP12` | 16 | Vstup `Pin.IN, Pin.PULL_UP`, IRQ (`hard=True`) |
| **Rotační enkodér** | `DT` | `GP13` | 17 | Vstup `Pin.IN, Pin.PULL_UP` |
| **Rotační enkodér** | `SW` (tlačítko) | `GP14` | 19 | Vstup `Pin.IN, Pin.PULL_UP`, spíná proti `GND` (aktivní `LOW`) |
| **Rotační enkodér** | `+` / `GND` | `3V3` / `GND` | 36 / 3 | Napájení 3,3 V (bezpečné pro logiku RP2040) |
| **Potenciometr** | `SIG` | `GP26` (`ADC0`) | 31 | Analogový vstup `0 – 3,3 V` |
| **Potenciometr** | `VCC` / `GND` | `3V3` / `GND` | 36 / 23 | Referenční napájení 3,3 V |
| **Tlačítko RDS (`BTN1`)** | `1` / `2` | `GP16` / `GND` | 21 / 23 | `Pin.IN, Pin.PULL_UP`, načtení RDS dat (aktivní `LOW`) |
| **Tlačítko Preset (`BTN2`)** | `1` / `2` | `GP17` / `GND` | 22 / 23 | `Pin.IN, Pin.PULL_UP`, přepínání 7 předvoleb (aktivní `LOW`) |


### Zamýšlené časování úloh (Task timing)

Časově kritické vstupy jsou řešeny přes přerušení (IRQ), ostatní periferie periodicky v hlavní smyčce pomocí `time.ticks_ms()` a `time.ticks_diff()`.

| Úloha (Task) | Způsob spouštění | Perioda / debounce | Popis činnosti |
| :--- | :---: | :---: | :--- |
| **Otáčení enkodéru (`CLK`/`DT`)** | Hardwarové IRQ (`hard=True`) | Debounce `2 ms` | Okamžité vyhodnocení směru a akumulace kroků |
| **Tlačítko enkodéru (`SW`)** | Softwarové IRQ (`IRQ_FALLING`) | Debounce `200 ms` | Přepnutí kroku ladění (`0,1` / `1,0 MHz`) |
| **Tlačítko Preset (`GP17`)** | Polling v hlavní smyčce | Debounce `20 ms` (do uvolnění) | Cyklické přepínání 7 uložených FM předvoleb |
| **Tlačítko RDS (`GP16`)** | Polling v hlavní smyčce | Timeout `7 s` / debounce `20 ms` | Načtení názvu stanice a RadioTextu z RDS na vyžádání |
| **Čtení potenciometru (`GP26`)** | Periodicky v hlavní smyčce | `100 ms` (`10 Hz`) | Průměr z 8 vzorků ADC (`0–15`), volání `set_volume()` jen při změně |
| **Posun textu a OLED** | Periodicky (`ticks_diff`) / událostně | `300 ms` / při změně | Scrollování dlouhého RDS textu a překreslení displeje |

### Použité knihovny a prostředí

- **Verze MicroPythonu:** `MicroPython v1.29.0` pro Raspberry Pi Pico W
- **Vestavěné moduly:** `machine` (`Pin`, `I2C`, `ADC`), `framebuf`, `time`, `sys`, `select`

| Soubor ve složce `src/` | Původ / autor | Popis |
| :--- | :--- | :--- |
| `main.py` | Vlastní implementace | Hlavní smyčka, čtení ADC, obsluha tlačítek `GP16`/`GP17`, řízení UI |
| `display_oled.py` | Výukové materiály DE2 + úpravy | Ovladač `SH1106_I2C` a funkce `update_display()` |
| `rotary_encoder.py` | Vlastní implementace | Obsluha rotačního enkodéru a tlačítka `SW` přes IRQ |
| `Si4703Library.py` | Adaptováno ze SparkFun / datasheetu + AI | Řízení registrů Si4703 přes I2C, evropské pásmo, hlasitost a RDS |

### Struktura programů v repozitáři

```text
fm-radio-pico/
├── img/
│   ├── DE2_navrh_v5.png          # Blokové schéma systému
│   └── DE2_zapojeni_v2.png       # Schéma zapojení modulů
├── src/
│   ├── main.py                   # Hlavní program
│   ├── Si4703Library.py          # Ovladač FM tuneru Si4703
│   ├── display_oled.py           # Ovladač OLED displeje SH1106
│   └── rotary_encoder.py         # Obsluha rotačního enkodéru
├── tests/
│   ├── test_display_oled.py      # Test OLED displeje
│   ├── test_potentiometer.py     # Test potenciometru
│   ├── test_rotary_encoder.py    # Test enkodéru
│   └── test_si4703.py            # Test FM modulu
├── LICENSE
└── README.md
```

## Lab3: System integration
Sloučení samostatně otestovaných modulů do jednoho hlavního programu (`main.py`) a ověření jejich společné komunikace v reálném provozu.

### Integrace periferií do hlavního programu
- [x] **Sdílená I2C sběrnice:** Správné nastavení (reset Si4703 před spuštěním OLED SH1106 na `GP4`/`GP5`).
- [x] **Ladění a hlasitost:** Propojení rotačního enkodéru (`0,1` / `1,0 MHz`) a potenciometru (`GP26`) se Si4703.
- [x] **Uživatelské rozhraní:** Vykreslování aktuální frekvence, kroku, hlasitosti a RDS na OLED displeji.
- [ ] **Získávání RDS:** Vyčítání RDS zobrazení na OLED displeji (zatím v main.py hodnoty pouze pro test OLED)

> [!NOTE]
> Nedaří se vyčítat reálná RDS data ze Si4703 (na displeji se zatím zobrazují pouze prvotní testovací hodnoty). Dekódování RDS bude doladěno v dalším cvičení.


## Lab4: Verification and polish
Finální ověření funkčnosti celého systému, odstranění chyb v kódu i dokumentaci a doladění uživatelského rozhraní.

### Provedené opravy a finální doladění
- [x] **Tlačítka předvoleb a RDS:** Doplněno přepínání 7 uložených brněnských FM stanic (`GP17`) a čtení RDS na vyžádání (`GP16`).
- [x] **Zprovoznění RDS:** Dokončeno dekódování názvu stanice a RadioTextu ze Si4703 včetně plynulého posunu textu na OLED displeji.
- [x] **Optimalizace a vyčištění kódu:** Zápis hlasitosti na I2C probíhá pouze při změně hodnoty z potenciometru, byl odstraněn nepoužívaný kód a komentáře byly upraveny bez diakritiky.

> [!NOTE]
> - **Známé omezení:** Úspěšnost a rychlost načtení RDS dat závisí na aktuální síle FM signálu v místnosti (jako anténa slouží kabel připojených sluchátek).

## Lab5: Demonstration and defense

### Domumentace
- Sphinx: [dokumentace](https://diba9999.github.io/DE2-projekt-5-FM_radio_receiver/)

### Materiály k obhajobě
- **Poster A3:** [poster](other/poster.pdf)
- **Demo video:** [Video](https://youtu.be/Ff4dBmJW-40)

### Stáhnutí programu 
- **Stáhnutelný balíček (kódy + návod):** [Balíček odkaz](https://github.com/Diba9999/DE2-projekt-5-FM_radio_receiver/releases/tag/v1)
- **Návod ke spuštění:** [postup](other/README.txt)
- **Stáhnutelný projekt:** [FM_tuner_DE2.zip](other/FM_tuner_DE2.zip)

### Ukázka finálního zapojení
![Hlavní obrázek](img/DE2_setup.png)

| | |
|:---:|:---:|
| ![Levý obrázek](img/DE2_detail_1.png)<br>Detail na OLED displej a rotační enkodér | ![Pravý obrázek](img/DE2_detail_2.png)<br>Detail na FM tuner, potenciometr a tlačítka  |



