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

# Nastavení pinů pro Raspberry Pi Pico
RESET_PIN = 15
SDA_PIN = 4
SCL_PIN = 5
I2C_BUS = 0
RDS = Pin(16, Pin.IN, Pin.PULL_UP)
PRESET = Pin(17, Pin.IN, Pin.PULL_UP)

# Seznam předvoleb: (frekvence, název stanice)
PRESETS = [
    (951, "R-ZURNAL"),   # 95,1 MHz - ČRo Radiožurnál
    (876, "IMPULS"),     # 87,6 MHz - Rádio Impuls
    (1065, "CRO BRNO"),  # 106,5 MHz - ČRo Brno
    (1055, "EVROPA 2"),  # 105,5 MHz - Evropa 2
    (1045, "RADIO F1"),  # 104,5 MHz - Frekvence 1
    (904, "VLTAVA"),     # 90,4 MHz - ČRo Vltava
    (1030, "KROKODYL"),  # 103,0 MHz - Rádio Krokodýl
]

preset_idx = 0

# Fyzický start I2C a hardwarový reset (SDIO na chvíli LOW)
sda = Pin(SDA_PIN, Pin.OUT, value=0)
reset = Pin(RESET_PIN, Pin.OUT, value=0)
time.sleep_ms(10)
reset.value(1)
time.sleep_ms(10)

# Inicializace sběrnice
i2c = I2C(I2C_BUS, sda=Pin(SDA_PIN), scl=Pin(SCL_PIN), freq=400000)

# Start rádia
frekvence = 0
trans_hlasitost = 0

# Sledování vstupů z REPL konzole
poll_obj = select.poll()
poll_obj.register(sys.stdin, select.POLLIN)

oled = SH1106_I2C(i2c)
rotary_encoder.setup()

# Potenciometr GP26
pot = ADC(26)

freq = 876
step_size = 10
stanice = "Impuls"
pisnicka = " "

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
    global freq, step_size, scroll_pos, last_scroll, stanice, pisnicka, preset_idx
    
    radio = Si4703(i2c, reset)
    radio.set_volume(0)
    last_volume = -1

    while True:
        # Potenciometr a nastavení hlasitosti
        current_volume = read_volume(pot)
        changed = False

        if current_volume != last_volume:
            radio.set_volume(current_volume)
            last_volume = current_volume
            changed = True
             
        # Enkoder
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
            
        # Buttons
        if poll_obj.poll(0):
            ch = sys.stdin.read(1).lower()

            if ch == 'a':
                freq = 951   # CRo Radiozurnal Brno (spolehlive posila nazev pisnicky v RT)
                radio.set_channel(freq)
                stanice, pisnicka = "", ""
                scroll_pos = 0
                changed = True

        # Presety
        if PRESET.value() == 0:
            freq, stanice = PRESETS[preset_idx]
            preset_idx = (preset_idx + 1) % len(PRESETS)
            
            radio.set_channel(freq)
            pisnicka = ""
            scroll_pos = 0
            changed = True
            print(f"Preset -> {stanice} ({freq / 10:.1f} MHz)")

            while PRESET.value() == 0:  # debounce
                time.sleep_ms(20)

        # Načtení RDS dat po stisku tlačítka na GP16
        if RDS.value() == 0:
            print("Nacteni RDS dat...")
            new_station, new_song = radio.read_rds(7000)
            if new_station:
                stanice = new_station
            pisnicka = new_song if new_song else "Bez RDS textu"
            scroll_pos = 0
            print(f"RDS stanice: {stanice or '---'} | Pisnicka: {pisnicka}")
            changed = True
            while RDS.value() == 0:
                time.sleep_ms(20)

        # Posun textu každých 300 ms
        if time.ticks_diff(time.ticks_ms(), last_scroll) >= 300:
            scroll_pos += 1
            last_scroll = time.ticks_ms()
            changed = True

        if changed:
            update_display(oled, freq/10, step_size/10, round(last_volume,1), stanice, pisnicka, scroll_pos)

            time.sleep_ms(1)
            
            #print(f"Hlasitost: {last_volume}")
            #print(f"Frekvence: {round(freq,1)}")



if __name__ == "__main__":
    main()
    
