# Simula o hardware no PC para testar o main.py da ECU (nao vai para a placa)
import sys, types, time as _rt, random
import gc as _gc
random.seed(7)
SIM = {"t": 0}
TIMERS = []
REG = {20: [], 1: [], 16: [], 18: []}

ft = types.ModuleType("time")
for k in dir(_rt):
    if not k.startswith("__"):
        setattr(ft, k, getattr(_rt, k))
ft.ticks_ms = lambda: SIM["t"]
ft.ticks_diff = lambda a, b: a - b
ft.ticks_add = lambda a, b: a + b
ft.sleep_ms = lambda ms: None
ft.sleep = lambda s: None
if not hasattr(_gc, "mem_free"):
    _gc.mem_free = lambda: 140000

# ---------------- cenario ----------------
def pedal_adc(t):          # % do ADC
    s = t / 1000
    if 4 <= s < 7 or 12 <= s < 15 or 24 <= s < 27: return 90
    if 19.5 <= s < 21.5: return 42
    if 29 <= s < 31 or 33 <= s < 36: return 34
    if 31 <= s < 33: return 0.5       # cabo do pedal solto
    return 10
def botao(t):
    s = t / 1000
    return 1 if (1.0 <= s < 1.2 or 10 <= s < 11.3 or 18 <= s < 19.3 or 40 <= s < 41.3) else 0

m = types.ModuleType("machine")
class Pin:
    IN, OUT, PULL_UP, PULL_DOWN = 0, 1, 2, 3
    def __init__(self, n, *a): self.n = n
    def value(self, v=None):
        if v is not None:
            return
        return botao(SIM["t"]) if self.n == 27 else 0
class ADC:
    def __init__(self, ch): self.ch = ch
    def read_u16(self): return int(max(0, min(100, pedal_adc(SIM["t"]) + random.gauss(0, 0.3))) * 655.35)
class PWM:
    def __init__(self, p): self.p = p.n; self.f = 0
    def freq(self, f): self.f = f
    def duty_u16(self, d):
        REG[self.p].append((SIM["t"], self.f, d))
class I2C:
    def __init__(self, *a, **k): pass
    def scan(self): return [0x3e]
class Timer:
    PERIODIC = 1
    def __init__(self, period, mode, callback):
        self.p, self.cb, self.prox = period, callback, SIM["t"] + period
        TIMERS.append(self)
    def deinit(self): TIMERS.remove(self)
def idle():
    SIM["t"] += 1
    for tm in list(TIMERS):
        if SIM["t"] >= tm.prox:
            tm.prox += tm.p; tm.cb(tm)
m.Pin, m.ADC, m.PWM, m.I2C, m.Timer, m.idle = Pin, ADC, PWM, I2C, Timer, idle

lcdm = types.ModuleType("lcd1602")
class LCD1602:
    TELA = ["", ""]
    def __init__(self, *a): self.r = 0
    def display(self): pass
    def clear(self): pass
    def setCursor(self, c, r): self.r = r
    def print(self, s): LCD1602.TELA[self.r] = s
lcdm.LCD1602 = LCD1602
wsm = types.ModuleType("ws2812")
class WS2812:
    def __init__(self, *a): pass
    def pixels_fill(self, c): pass
    def pixels_show(self): pass
wsm.WS2812 = WS2812
sys.modules.update({"time": ft, "machine": m, "lcd1602": lcdm, "ws2812": wsm})
