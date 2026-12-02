"""
Soubor:  Si4703Library.py
Ucel:    Knihovna pro ovladani FM tuneru Si4703
Autori:  Jakub Dibelka, Martin Doucha, Matej Jurka
Datum:   25.11.2026
"""

import time


class Si4703:
    POWERCFG = 0x02
    CHANNEL = 0x03
    SYSCONFIG1 = 0x04
    SYSCONFIG2 = 0x05
    STATUSRSSI = 0x0A
    READCHAN = 0x0B
    RDSB = 0x0D
    RDSC = 0x0E
    RDSD = 0x0F

    def transformace_hlasitosti(self, value, from_low, from_high, to_low, to_high):
        return (value - from_low) * (to_high - to_low) / (from_high - from_low) + to_low

    def __init__(self, i2c, reset_pin):
        self.i2c = i2c
        self.reset = reset_pin
        self.registers = [0] * 16
        self._init_radio()

    def _init_radio(self):
        self.read_registers()
        self.registers[0x07] = 0x8100  # Povoleni oscilatoru
        self.update_registers()
        time.sleep_ms(500)

        self.read_registers()
        self.registers[self.POWERCFG] = 0x4001  # Zapnuti IC
        self.registers[self.SYSCONFIG1] |= (1 << 12)  # Povoleni RDS
        self.registers[self.SYSCONFIG1] |= (1 << 11)  # 50us Europe de-emphasis
        self.registers[self.SYSCONFIG2] |= (1 << 4)   # 100kHz spacing pro Evropu
        self.registers[self.SYSCONFIG2] &= 0xFFF0     # Vynulovani hlasitosti
        self.registers[self.SYSCONFIG2] |= 0x0001     # Nastaveni minimalni hlasitosti
        self.update_registers()
        time.sleep_ms(110)

    def read_registers(self):
        data = self.i2c.readfrom(0x10, 32)
        for i in range(16):
            reg_index = (0x0A + i) % 16
            self.registers[reg_index] = (data[i * 2] << 8) | data[i * 2 + 1]

    def update_registers(self):
        buf = bytearray(12)
        for i in range(6):
            val = self.registers[0x02 + i]
            buf[i * 2] = (val >> 8) & 0xFF
            buf[i * 2 + 1] = val & 0xFF
        self.i2c.writeto(0x10, buf)

    def set_volume(self, volume):
        self.read_registers()
        volume = max(0, min(15, volume))
        self.registers[self.SYSCONFIG2] &= 0xFFF0
        self.registers[self.SYSCONFIG2] |= volume
        self.update_registers()

    def set_channel(self, channel):
        new_channel = int((channel * 10 - 8750) / 10)
        self.read_registers()
        self.registers[self.CHANNEL] &= 0xFE00
        self.registers[self.CHANNEL] |= new_channel
        self.registers[self.CHANNEL] |= (1 << 15)  # TUNE bit
        self.update_registers()

        while True:
            self.read_registers()
            if (self.registers[self.STATUSRSSI] & (1 << 14)) != 0:
                break

        self.read_registers()
        self.registers[self.CHANNEL] &= ~(1 << 15)
        self.update_registers()

        while True:
            self.read_registers()
            if (self.registers[self.STATUSRSSI] & (1 << 14)) == 0:
                break

    def _seek(self, seek_up):
        self.read_registers()
        self.registers[self.POWERCFG] |= (1 << 10)
        if seek_up:
            self.registers[self.POWERCFG] |= (1 << 9)
        else:
            self.registers[self.POWERCFG] &= ~(1 << 9)

        self.registers[self.POWERCFG] |= (1 << 8)
        self.update_registers()

        while True:
            self.read_registers()
            if (self.registers[self.STATUSRSSI] & (1 << 14)) != 0:
                break

        sfbl = self.registers[self.STATUSRSSI] & (1 << 13)
        self.registers[self.POWERCFG] &= ~(1 << 8)
        self.update_registers()

        while True:
            self.read_registers()
            if (self.registers[self.STATUSRSSI] & (1 << 14)) == 0:
                break

        if sfbl:
            return 0
        return self.get_channel()

    def seek_up(self):
        return self._seek(True)

    def seek_down(self):
        return self._seek(False)

    def get_channel(self):
        self.read_registers()
        return (self.registers[self.READCHAN] & 0x03FF) + 875

    def _rds_char(self, code):
        # Zakladni tisknutelne ASCII
        if 32 <= code <= 126:
            return chr(code)
        # Prevod zakladni RDS diakritiky (EBU Latin G0) na ASCII pro OLED
        rds_map = {
            0x81: "a", 0x82: "e", 0x83: "i", 0x84: "o", 0x85: "u",
            0x91: "a", 0x92: "e", 0x93: "i", 0x94: "o", 0x95: "u",
            0xA1: "A", 0xA2: "E", 0xA3: "I", 0xA4: "O", 0xA5: "U",
            0xB1: "A", 0xB2: "E", 0xB3: "I", 0xB4: "O", 0xB5: "U",
            0xC1: "a", 0xC2: "e", 0xC3: "i", 0xC4: "o", 0xC5: "u",
            0xD1: "A", 0xD2: "E", 0xD3: "I", 0xD4: "O", 0xD5: "U",
            0x8A: "c", 0x9A: "C", 0x8B: "d", 0x9B: "D", 0x8C: "e", 0x9C: "E",
            0x8D: "n", 0x9D: "N", 0x8E: "r", 0x9E: "R", 0x8F: "s", 0x9F: "S",
            0x90: "t", 0xA0: "T", 0x96: "u", 0xA6: "U", 0x97: "y", 0xA7: "Y",
            0x98: "z", 0xA8: "Z",
        }
        return rds_map.get(code, " ")

    def read_rds(self, timeout_ms=7000):
        end_time = time.ticks_add(time.ticks_ms(), timeout_ms)
        ps_done = [False] * 4
        ps_buf = [" "] * 8
        ps_locked = False

        rt_buf = [" "] * 64
        rt_done = [False] * 16
        rt_ab_flag = None
        rt_last_seg = None
        last_new_rt = time.ticks_ms()

        while time.ticks_diff(end_time, time.ticks_ms()) > 0:
            self.read_registers()
            if self.registers[self.STATUSRSSI] & (1 << 15):
                b = self.registers[self.RDSB]
                group_type = (b & 0xF000) >> 12

                # Povolime i hardwarove opravene chyby (bler <= 1)
                bler_b = (self.registers[self.STATUSRSSI] & 0x0600) >> 9
                bler_c = (self.registers[self.READCHAN] & 0x0C00) >> 10
                bler_d = (self.registers[self.READCHAN] & 0x0300) >> 8

                # Skupina 0A/0B: Nazev stanice (PS - 8 znaku)
                if group_type == 0 and bler_b <= 1 and bler_d <= 1 and not ps_locked:
                    idx = b & 0x03
                    c1 = self._rds_char((self.registers[self.RDSD] & 0xFF00) >> 8)
                    c2 = self._rds_char(self.registers[self.RDSD] & 0x00FF)
                    if not ps_done[idx]:
                        ps_done[idx] = True
                        ps_buf[idx * 2] = c1
                        ps_buf[idx * 2 + 1] = c2
                    elif ps_buf[idx * 2] != c1 or ps_buf[idx * 2 + 1] != c2:
                        ps_done = [False] * 4
                        ps_buf = [" "] * 8
                        ps_done[idx] = True
                        ps_buf[idx * 2] = c1
                        ps_buf[idx * 2 + 1] = c2

                    if all(ps_done):
                        ps_locked = True

                # Skupina 2A i 2B: RadioText
                elif group_type == 2 and bler_b <= 1 and bler_d <= 1:
                    is_2b = ((b >> 11) & 1) == 1
                    if not is_2b and bler_c > 1:
                        time.sleep_ms(5)
                        continue

                    ab_flag = (b >> 4) & 1
                    if rt_ab_flag is None:
                        rt_ab_flag = ab_flag
                    elif rt_ab_flag != ab_flag:
                        rt_ab_flag = ab_flag
                        rt_buf = [" "] * 64
                        rt_done = [False] * 16
                        rt_last_seg = None

                    seg = b & 0x0F
                    if not rt_done[seg]:
                        if is_2b:
                            codes = [
                                (self.registers[self.RDSD] & 0xFF00) >> 8,
                                self.registers[self.RDSD] & 0x00FF,
                            ]
                            step = 2
                        else:
                            codes = [
                                (self.registers[self.RDSC] & 0xFF00) >> 8,
                                self.registers[self.RDSC] & 0x00FF,
                                (self.registers[self.RDSD] & 0xFF00) >> 8,
                                self.registers[self.RDSD] & 0x00FF,
                            ]
                            step = 4

                        for i, c in enumerate(codes):
                            pos = seg * step + i
                            if pos < 64:
                                if c == 0x0D:
                                    rt_last_seg = seg
                                    rt_buf[pos:] = [" "] * (64 - pos)
                                    break
                                else:
                                    rt_buf[pos] = self._rds_char(c)
                        rt_done[seg] = True
                        last_new_rt = time.ticks_ms()

                # Ukoncit, kdyz mame cely PS a bud vsechny segmenty RT po 0x0D,
                # nebo 1.5 s neprisel zadny novy segment RT (stanice neposila 0x0D)
                if ps_locked and any(rt_done):
                    if rt_last_seg is not None and all(rt_done[:rt_last_seg + 1]):
                        break
                    if time.ticks_diff(time.ticks_ms(), last_new_rt) > 1500:
                        break

                time.sleep_ms(5)
            else:
                time.sleep_ms(5)

        station = "".join(ps_buf).strip() if ps_locked else ""
        # Slouceni vicenasobnych mezer v RadioTextu do jedne
        raw_song = "".join(rt_buf).strip() if any(rt_done) else ""
        song = " ".join(raw_song.split())
        return station, song
