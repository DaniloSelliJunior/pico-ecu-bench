# teste_hardware.py - rode ANTES do main.py para conferir cada modulo.
# Ctrl+C (ou Stop no Thonny) para sair.
from machine import Pin, ADC, I2C, PWM
import time
import config as C

print("1) LCD")
try:
    from lcd1602 import LCD1602
    i2c = I2C(C.PINO_I2C_ID, scl=Pin(C.PINO_SCL), sda=Pin(C.PINO_SDA), freq=400000)
    print("   I2C:", [hex(a) for a in i2c.scan()])
    lcd = LCD1602(i2c, 2, 16)
    lcd.display(); lcd.clear(); lcd.setCursor(0, 0); lcd.print("Teste LCD OK")
    print("   OK se aparecer 'Teste LCD OK'")
except Exception as e:
    print("   FALHOU:", e, "-> LCD na porta I2C1?")

print("2) LED da centelha (D16) e LED do bico (D18): piscam 3 vezes cada")
for pino in (C.PINO_LED_CENTELHA, C.PINO_LED_INJETOR):
    led = Pin(pino, Pin.OUT)
    for _ in range(3):
        led.value(1); time.sleep(0.2); led.value(0); time.sleep(0.2)

print("3) Servo: fechada -> aberta -> fechada")
s = PWM(Pin(C.PINO_SERVO)); s.freq(100)
for ang in (C.SERVO_ANG_FECHADA, C.SERVO_ANG_ABERTA, C.SERVO_ANG_FECHADA):
    s.duty_u16(int(4000 + ang / 180 * 13000)); time.sleep(0.8)

print("4) Som da ignicao + LED da centelha: 1.500 -> 9.500 rpm em 4 s")
b = PWM(Pin(C.PINO_BUZZER)); lc = PWM(Pin(C.PINO_LED_CENTELHA))
for rpm in range(1500, 9501, 100):
    f = int(rpm / 60 * C.CILINDROS / 2 + 0.5)
    b.freq(f); lc.freq(f)
    b.duty_u16(C.SOM_DUTY); lc.duty_u16(C.SOM_DUTY)
    time.sleep(0.05)
b.duty_u16(0); lc.duty_u16(0)
print("   Se nao tocou: troque PINO_BUZZER em config.py (1 <-> 0)")

print("5) LED do bico: brilho de 0% a 80% do ciclo (a 3.000 rpm)")
li = PWM(Pin(C.PINO_LED_INJETOR)); li.freq(25)
for d in range(0, 81, 5):
    li.duty_u16(int(d / 100 * 65535)); time.sleep(0.15)
li.duty_u16(0)

print("6) Pedal e botao (gire o potenciometro de ponta a ponta)")
print("   O curso util e 10% a 90%; abaixo de 3% a ECU entende cabo solto")
pedal = ADC(C.ADC_PEDAL)
bt = Pin(C.PINO_BOTAO, Pin.IN, Pin.PULL_DOWN)
try:
    while True:
        print("   pedal %5.1f%%   botao %d" % (pedal.read_u16() * 100 / 65535, bt.value()))
        time.sleep(0.2)
except KeyboardInterrupt:
    print("fim do teste")
