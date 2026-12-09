"""
Soubor:  test_si4703.py
Ucel:    Test knihovny Si4703Library.py pro FM tuner SI4703 (I2C) v MicroPythonu
Autori:  Jakub Dibelka, Martin Doucha, Matej Jurka
Datum:   9.12.2026
"""

import time
from machine import Pin, I2C
from Si4703Library import Si4703

# ==========================================
# KONFIGURACE PINU
# ==========================================
SDA_PIN = 4
SCL_PIN = 5
RST_PIN = 15

# ==========================================
# RESET SEKVENCE PRO PREPNUTI DO I2C REZIMU
# ==========================================
rst = Pin(RST_PIN, Pin.OUT, value=0)
sda = Pin(SDA_PIN, Pin.OUT, value=0)
time.sleep_ms(10)
rst.value(1)
time.sleep_ms(10)

# Inicializace I2C sbernice
i2c = I2C(0, scl=Pin(SCL_PIN), sda=Pin(SDA_PIN), freq=100000)
print("Nalezene I2C adresy:", [hex(a) for a in i2c.scan()])

# ==========================================
# INICIALIZACE A ZAKLADNI TEST TUNERU
# ==========================================
radio = Si4703(i2c, rst)

print("Nastavuji hlasitost na 5...")
radio.set_volume(5)

print("Ladim frekvenci 95.1 MHz...")
radio.set_channel(951)
print(f"Naladeno: {radio.get_channel() / 10:.1f} MHz")

# Volitelny test automatickeho vyhledavani (odkomentuj pro vyzkouseni)
# print("Hledam dalsi stanici nahoru...")
# nalezeno = radio.seek_up()
# print(f"Nalezena stanice: {nalezeno / 10:.1f} MHz" if nalezeno else "Nic nenalezeno")

# ==========================================
# HLAVNI SMYCKA PRO CTENI RDS (STANICE + TEXT)
# ==========================================
print("\nSpoustim cteni RDS (ukonci pomoci Ctrl+C)...\n")

while True:
    aktualni = radio.get_channel() / 10
    # Nova verze knihovny vraci n-tici (nazev_stanice, radiotext)
    stanice, text = radio.read_rds(timeout_ms=4000)
    
    vypis_stanice = stanice if stanice else "---"
    vypis_text = text if text else "---"
    
    print(f"Frekvence: {aktualni:.1f} MHz | Stanice: {vypis_stanice:<8} | RT: {vypis_text}")
    time.sleep(1)
