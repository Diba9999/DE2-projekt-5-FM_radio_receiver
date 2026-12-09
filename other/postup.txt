FM RADIO RECEIVER - SETUP & ACTIVATION GUIDE
============================================

1. FIRMWARE & IDE SETUP
- Flash MicroPython firmware (tested on v1.29.0) onto your Raspberry Pi Pico W.
- Open Visual Studio Code with the "MicroPico" extension installed.

2. WIRING (ALL MODULES POWERED BY 3.3 V)
- OLED SH1106 (I2C0, 0x3C):  SDA -> GP4 (Pin 6), SCL -> GP5 (Pin 7), VCC -> 3V3 (Pin 36), GND -> GND (Pin 3)
- Si4703 Tuner (I2C0, 0x10): SDIO -> GP4 (Pin 6), SCLK -> GP5 (Pin 7), RST -> GP15 (Pin 20), 3.3V -> 3V3 (Pin 36), GND -> GND (Pin 18)
- Rotary Encoder:            CLK -> GP12 (Pin 16), DT -> GP13 (Pin 17), SW -> GP14 (Pin 19), + -> 3V3 (Pin 36), GND -> GND (Pin 3)
- Potentiometer (B10K):      SIG -> GP26/ADC0 (Pin 31), VCC -> 3V3 (Pin 36), GND -> GND (Pin 23)
- Buttons (active LOW):      RDS -> GP16 (Pin 21) & GND, Preset -> GP17 (Pin 22) & GND

3. UPLOAD FILES TO PICO W
- Extract this ZIP archive and open the folder in VS Code.
- Connect the Pico W via USB, open Command Palette (Ctrl+Shift+P), and run "MicroPico: Configure project".
- Select all 4 Python files (main.py, rotary_encoder.py, display_oled.py, Si4703Library.py), and choose "Upload selected files to Pico".

4. RUN & CONTROLS
- Plug headphones into the Si4703 module first (the audio cable acts as the FM antenna).
- Open main.py and run the program.

Controls:
- Rotate encoder:      Tune frequency (87.5 - 108.0 MHz)
- Press encoder (GP14): Toggle tuning step (0.1 / 1.0 MHz)
- Potentiometer (GP26): Adjust volume (0 - 15)
- RDS button (GP16):    Fetch RDS station name and RadioText
- Preset button (GP17): Cycle through 7 saved FM presets
