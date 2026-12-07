# FM Radio receiver with digital tuning 
![Platform](https://img.shields.io/badge/Platform-Raspberry%20Pi%20Pico-C51A4A?logo=raspberrypi&logoColor=white)
![Language](https://img.shields.io/badge/Language-MicroPython-3776AB?logo=micropython)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Projekt digitálně laděného FM přijímače založeného na mikrokontroléru **Raspberry Pi Pico W** a rádiovém modulu **Si4703**. Zařízení umožňuje ladění stanic pomocí rotačního enkodéru, ukládání předvoleb a zobrazování provozních parametrů i RDS informací na grafickém displeji.

### Týmové rozdělení

| Člen týmu | Role a hlavní zaměření |
| :--- | :--- |
| **Jakub Dibelka** | Finální dokumentace projektu, demo video, ladění |
| **Martin Doucha** | Ladění programu v MicroPythonu, testování periferií |
| **Matěj Jurka** | Architektura a vývoj hlavního programu v MicroPythonu, ladění |


### Základní funkce
- **Příjem a demodulace FM** (Si4703) s výstupem do sluchátek nebo reproduktoru.
- **Digitální ladění** (87,5 – 108,0 MHz) pomocí rotačního enkodéru.
- **Ovládání hlasitosti a předvoleb** pomocí tlačítek.
- **Zobrazení údajů na OLED:** frekvence, hlasitost a **RDS** (název stanice, RadioText).

## Obsah
- [Lab1: Proposal and architecture](#lab1-proposal-and-architecture)
- [Lab2: Device modules](#lab2-device-modules)
- [Lab3: System integration](#lab3-system-integration)
- [Lab4: Verification and polish](#lab4-verification-and-polish)



## Lab1: Proposal and architecture

V rámci prvního cvičení jsme rozdělili role v týmu, seznámili se s dostupnými hardwarovými moduly a navrhli základní blokovou architekturu celého systému.

### Použitý hardware
| Modul / součástka | Rozhraní | Účel v projektu |
| :--- | :---: | :--- |
| **Raspberry Pi Pico W** | — | Hlavní řídicí mikrokontrolér (RP2040, MicroPython) |
| **Si4703 FM Tuner** | `I2C` | Příjem FM vysílání, demodulace audia a čtení RDS/RSSI |
| **OLED displej SH1106** | `I2C` | Grafické zobrazení frekvence, hlasitosti, RSSI a RDS |
| **Rotační enkodér** | `GPIO` | Plynulé ladění frekvence a pohyb v menu |
| **Potenciometr B10K** | `ADC` / analog | Regulace hlasitosti (nebo nastavení kontrastu / vstupu) |
| **Tlačítka** | `GPIO` | Výběr oblíbených stanic a potvrzování voleb |

### Blokové schéma

![Block diagram of the FM receiver](img/DE2_navrh_v4.png)




## Lab2: Device modules
Ověření funkčnost jednotlivých periferií samostatně před jejich spojením do finální aplikace.

### Schéma a tabulka zapojení (Pinout)

Všechny připojené moduly jsou napájeny z větve **3,3 V** a mají společnou zem **GND**.


![Connection of modules](img/DE2_zapojeni_v2.png)

| Modul | Pin modulu | Pin na Pico W | Fyzický pin | Poznámka / konfigurace |
| :--- | :---: | :---: | :---: | :--- |
| **OLED SH1106** | `SDA` | `GP4` | 6 | Sběrnice I2C (`SoftI2C` / `I2C0`), adresa `0x3C` |
| **OLED SH1106** | `SCL` | `GP5` | 7 | Sběrnice I2C (`SoftI2C` / `I2C0`) |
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
| **Tlačítko 1 (BTN1)** | `1` / `2` | `GP16` / `GND` | 21 / 23 | Vstup `Pin.IN, Pin.PULL_UP`, spíná proti `GND` (aktivní `LOW`) |
| **Tlačítko 2 (BTN2)** | `1` / `2` | `GP17` / `GND` | 22 / 23 | Vstup `Pin.IN, Pin.PULL_UP`, spíná proti `GND` (aktivní `LOW`) |


### Zamýšlené časování úloh (Task timing)

Časově kritické vstupy jsou řešeny přes přerušení (IRQ), ostatní periferie periodicky v hlavní smyčce pomocí `time.ticks_ms()` a `time.ticks_diff()`.

| Úloha (Task) | Způsob spouštění | Perioda / debounce | Popis činnosti |
| :--- | :---: | :---: | :--- |
| **Otáčení enkodéru (`CLK`/`DT`)** | Hardwarové IRQ (`hard=True`) | Debounce `2 ms` | Okamžité vyhodnocení směru a změna kroku |
| **Stisk tlačítka (`SW`)** | Softwarové IRQ (`IRQ_FALLING`) | Debounce `200 ms` | Nastavení pro přepnutí kroku ladění (`0,1` / `1,0 MHz`) |
| **Obsluha kroků a přeladění** | Hlavní smyčka | `20 ms` (`50 Hz`) | Vyčtení nastřádaných kroků, kontrola pásma a volání `set_channel()` |
| **Čtení potenciometru (hlasitost)** | Periodicky (`ticks_ms`) | `200 ms` (`5 Hz`) | Průměrování 10 vzorků ADC, volání `set_volume()` jen při změně |
| **Překreslení displeje** | Událostně / periodicky | Při změně / max. `500 ms` | Aktualizace frekvence, kroku, hlasitosti, RSSI a RDS |
| **Vyčítání RDS a RSSI** | Periodicky (`ticks_ms`) | `40 ms` / `1 s` | Kontrola příznaku `RDSR` v registru `STATUSRSSI` a aktualizace textu |
| **Stisk tlačítek (`BTN1`/`BTN2`)** | Softwarové IRQ (`IRQ_FALLING`) | Debounce `200 ms` | Přepínání předvoleb / vyhledávání stanic (příp. dlouhý stisk pro uložení) |

### Použité knihovny a prostředí

* **Verze MicroPythonu:** `MicroPython v1.2x.x` pro Raspberry Pi Pico W
* **Vestavěné moduly:** `machine` (`Pin`, `I2C`, `SoftI2C`, `ADC`), `framebuf`, `time`

| Soubor knihovny | Původ / autor | Popis a historie změn |
| :--- | :--- | :--- |
| `lib/sh1106_oled.py` | Převzato z výukových materiálů (DE2) | Ovladač OLED SH1106 (`SH1106_I2C`); doplněna funkce `update_display()` pro frekvenci a krok |
| `lib/rotary_encoder.py` | Vlastní implementace týmu | Obsluha enkodéru a tlačítka přes IRQ s debouncingem |
| `lib/si4703.py` | Adaptováno z knihovny SparkFun / datasheetu Si4703 | Ovládání registrů Si4703 přes I2C, nastavení pro evropské pásmo, hlasitost a RDS |
| `lib/potentiometer.py` | Vlastní implementace týmu | Čtení ADC (`GP26`), průměrování šumu a převod na rozsah hlasitosti `0 – 15` |

### Struktura programů v repozitáři

```text
fm-radio-pico/
├── img/                          # Složka pro obrázky
├── src/
│   ├── main.py                   # Hlavní program
│   ├── rotary_encoder.py         # Obsluha rotačního enkodéru a tlačítka
│   ├── Si4703Library.py          # Ovladač FM tuneru Si4703
│   └── sh1106_oled.py            # Ovladač OLED displeje SH1106
├── tests/
│   ├── test_display_oled.py      # Samostatný test OLED displeje
│   ├── test_rotary_encoder.py    # Samostatný test enkodéru
│   ├── test_potentiometer.py     # Samostatný test potenciometru
│   └── test_si4703.py            # Samostatný test FM modulu
├── LICENSE
└── README.md
```

## Lab3: System integration
Sloučení samostatně otestovaných modulů do jednoho hlavního programu (`main.py`) a ověření jejich společné komunikace v reálném provozu.

### Integrace periferií do hlavního programu
- [x] **Sdílená I2C sběrnice:** Správné nastavení (reset Si4703 před spuštěním OLED SH1106 na `GP4`/`GP5`).
- [x] **Ladění a ovládání:** Propojení rotačního enkodéru s přelaďováním Si4703 a přepínáním kroku (`0,1` / `1,0 MHz`).
- [x] **Řízení hlasitosti:** Periodické čtení potenciometru (`GP26`) a aktualizace hlasitosti tuneru bez blokování smyčky.
- [x] **Uživatelské rozhraní:** Vykreslování aktuální frekvence, kroku, hlasitosti, RSSI a RDS na OLED displeji.
- [ ] **Získávání RDS:** Vyčítání RDS zobrazení na OLED displeji (zatím v main.py hodnoty pouze pro test OLED)

> [!NOTE]
> **Stav po cvičení (Lab3):**
> - **Hotovo:** Byly opraveny chyby v knihovnách jednotlivých periferií, vytvořen hlavní program `main.py` a úspěšně zprovozněno ovládání FM tuneru (ladění, hlasitost, displej).
> - **Zbývá dořešit:** Aktuálně se nedaří vyčítat reálná RDS data ze Si4703 (na displeji se zatím zobrazují pouze zástupné testovací hodnoty). Dekódování RDS bude doladěno v dalším cvičení.

### Architektura hlavního programu (`main.py`)

<details>
<summary>Rozbalit kód <code>main.py</code></summary>

```python
import sys
import select
import time
from machine import I2C, Pin, ADC
from Si4703Library import Si4703
import rotary_encoder
from display_oled import SH1106_I2C, update_display

# ==========================================
# INICIALIZACE PERIFERIÍ
# ==========================================

# Nastavení pinů pro Raspberry Pi Pico W
RESET_PIN = 15
SDA_PIN = 4
SCL_PIN = 5
I2C_BUS = 0
adc = ADC(26)

# Fyzický start I2C a hardwarový reset (SDIO na chvíli LOW)
sda = Pin(SDA_PIN, Pin.OUT, value=0)
reset = Pin(RESET_PIN, Pin.OUT, value=0)
time.sleep_ms(10)
reset.value(1)
time.sleep_ms(10)

# Inicializace sběrnice
i2c = I2C(I2C_BUS, sda=Pin(SDA_PIN), scl=Pin(SCL_PIN), freq=100000)

# Start rádia
frekvence = 0
trans_hlasitost = 0

# Sledování vstupů z REPL konzole
poll_obj = select.poll()
poll_obj.register(sys.stdin, select.POLLIN)

i2c = I2C(sda=Pin(4), scl=Pin(5), freq=400000)
oled = SH1106_I2C(i2c)
rotary_encoder.setup()

# Potenciometr pro hlasitost na GP26 (ADC0)
pot = ADC(Pin(26))

freq = 876
step_size = 0.1
stanice = "Impuls"
pisnicka = "Never Gonna Give You Up"

scroll_pos = 0
last_scroll = time.ticks_ms()

print("\n\nSi4703 Radio (MicroPython - Sjednocena verze)")
print("===========================")
print("a b     Oblibene stanice nastavene v programu")
print("n d     Zmena frekvence nahoru/dolu")
print("r       Nacteni RDS dat (15 sekund timeout)\n")



# ==========================================
# DEFINICE FUNKCÍ
# ==========================================

def zobraz_info():
    print(f"Frekvence: {frekvence} | Hlasitost: {trans_hlasitost}")

def transformace_hlasitosti(value, from_low, from_high, to_low, to_high):
    return (value - from_low) * (to_high - to_low) / (from_high - from_low) + to_low

def read_volume(pot, samples=8):
    """Přečte průměr z ADC a převede ho na rozsah 0–15."""
    total = 0
    for _ in range(samples):
        total += pot.read_u16()
    avg = total // samples
    return min(15, (avg * 16) // 65536)


# ==========================================
# HLAVNÍ PROGRAM
# ==========================================

def main():
    global freq, step_size, scroll_pos, last_scroll
    
    radio = Si4703(i2c, reset)
    radio.set_volume(0)


    while True:
        # Potenciometr a nastavení hlasitosti
        raw = adc.read_u16()
        trans_hlasitost = transformace_hlasitosti(raw, 300, 65535, 0, 15)
        radio.set_volume(int(trans_hlasitost))

        changed = False
        
        # Čtení enkóderu
        step = rotary_encoder.get_step()
        if rotary_encoder.is_button_pressed():
            step_size = 10 if step_size == 1 else 1
            changed = True

        if step != 0:
            freq += step * step_size
            if freq > 1080:
                freq = 875

            elif freq < 875:
                freq = 1080

            #freq = round(freq, 1)
            radio.set_channel(freq)
            scroll_pos = 0
            changed = True
            

        if poll_obj.poll(0):
            ch = sys.stdin.read(1).lower()
    
            if ch == 'a':
                frekvence = 910
                radio.set_channel(frekvence)
                zobraz_info()

            elif ch == 'b':
                frekvence = 1055
                radio.set_channel(frekvence)
                zobraz_info()

            elif ch == 'r':
                print("Nacteni RDS dat...")
                rds_text = radio.read_rds(15000)
                print("RDS: ", rds_text if rds_text else "Nenalezeno")

        # Posun textu každých 300 ms
        if time.ticks_diff(time.ticks_ms(), last_scroll) >= 300:
            scroll_pos += 1
            last_scroll = time.ticks_ms()
            changed = True

        if changed:
            update_display(oled, freq/10, step_size/10, round(trans_hlasitost,1), stanice, pisnicka, scroll_pos)

            time.sleep_ms(50)
            
            print(f"Hlasitost: {round(trans_hlasitost,1)}")
            print(f"Frekvence: {round(freq,1)}")



if __name__ == "__main__":
    main()
    
##################################################

        #elif ch == '+':
        #    hlasitost += 1
        #    if hlasitost > 15: hlasitost = 15
        #    radio.set_volume(hlasitost)
        #    zobraz_info()

        #elif ch == '-':
        #    hlasitost -= 1
        #    if hlasitost < 0: hlasitost = 0
        #    radio.set_volume(hlasitost)
        #    zobraz_info()

        # Čtení hlasitosti z potenciometru
        #new_volume = read_volume(pot)
        #if new_volume != volume:
        #    volume = new_volume
        #    changed = True

        #if ch == 'n':
        #    frekvence = radio.seek_up()
        #    zobraz_info()
    
        #elif ch == 'd':
        #    frekvence = radio.seek_down()
        #    zobraz_info()
```

</details>


## Lab4: Verification and polish
Finální ověření funkčnosti celého systému, odstranění chyb v kódu i dokumentaci a doladění uživatelského rozhraní.

### Provedené opravy a finální doladění
- [x] **Oprava programu:** Oprava několika řádku pros právné fungovaání programu.
- [x] **Ladění programu:** Oprava kódu aby běžel rychle a nebyl zatěžován zbytečnými cykly.
- [x] **Zprovoznění RDS:** Na hodině jsme zprovoznili čtění RDS a jeho správné zobrazení<!-- DOPLŇTE ZDE: např. Oprava vyčítání a dekódování RDS dat ze Si4703 / stabilizace signálu / úprava vykreslování na OLED -->

> [!NOTE]
> **Stav po dokončení projektu (Lab4):**
> - **Podařilo se opravit:** Hodnoty z RDS občas nefungují správně (mohlo být způsobeno sílou signálu)<!-- DOPLŇTE ZDE: stručný popis toho, co se ve finále podařilo rozchodit a opravit -->
