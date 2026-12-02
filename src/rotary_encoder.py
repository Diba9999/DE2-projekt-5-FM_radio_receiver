"""
Soubor:  rotary_encoder.py
Ucel:    Knihovna pro rotacni encoder pro Micropython
Autori:  Jakub Dibelka, Martin Doucha, Matej Jurka
Datum:   25.11.2026
"""
from machine import Pin
import time

# Promenne pro stav enkoderu
steps = 0
button_pressed = False
last_press = 0
last_step = 0
previous_state = 0

# Inicializace pinu
clk = Pin(12, Pin.IN, Pin.PULL_UP)
dt = Pin(13, Pin.IN, Pin.PULL_UP)
button = Pin(14, Pin.IN, Pin.PULL_UP)

def encoder_handler(pin):
    global steps, previous_state, last_step
    clk_state = clk.value()
    now = time.ticks_ms()

    # Ignorujeme zakmity kratsi než 2 ms pri sepnuti i rozepnuti
    if clk_state != previous_state and time.ticks_diff(now, last_step) > 2:
        if clk_state == 0:
            if clk_state != dt.value():
                steps -= 1
            else:
                steps += 1
        last_step = now
        previous_state = clk_state

def button_handler(pin):
    global button_pressed, last_press
    now = time.ticks_ms()

    if time.ticks_diff(now, last_press) > 200:
        button_pressed = True
        last_press = now

def setup():
    global previous_state
    previous_state = clk.value()
    clk.irq(trigger=Pin.IRQ_RISING | Pin.IRQ_FALLING, handler=encoder_handler, hard=True)
    button.irq(trigger=Pin.IRQ_FALLING, handler=button_handler)

def get_step():
    global steps
    change = steps
    steps = 0
    return change

def is_button_pressed():
    global button_pressed
    if button_pressed:
        button_pressed = False
        return True
    return False
