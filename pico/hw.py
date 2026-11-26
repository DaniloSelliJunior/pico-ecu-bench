# hw.py - acesso ao hardware: entradas, atuadores e painel
from machine import ADC, Pin, PWM, I2C
import time

import config as C

ESCALA = 100.0 / 65535.0


class Pedal:
    """Potenciometro rotativo fazendo o papel do sensor de pedal (APPS)."""

    def __init__(self):
        self.adc = ADC(C.ADC_PEDAL)

    def ler(self):
        return self.adc.read_u16() * ESCALA


class Servo:
    """Borboleta eletronica. Protocolo da Licao 13: PWM de 100 Hz,
    duty_u16 = 4000 + angulo/180 * 13000."""

    def __init__(self):
        self.pwm = PWM(Pin(C.PINO_SERVO))
        self.pwm.freq(100)
        self.ang = None

    def tps(self, tps):
        ang = C.SERVO_ANG_FECHADA + (C.SERVO_ANG_ABERTA - C.SERVO_ANG_FECHADA) * tps / 100.0
        if self.ang is None or abs(ang - self.ang) >= 0.5:
            self.pwm.duty_u16(int(4000 + ang / 180.0 * 13000))
            self.ang = ang


class Ignicao:
    """Som do motor + LED da centelha.

    O buzzer e o LED da centelha estao na mesma fatia de PWM do RP2040, entao
    compartilham a frequencia: f = RPM/60 * cilindros/2 (4 tempos). O periferico
    gera um pulso curto por centelha sozinho; a CPU so ajusta a frequencia e
    zera o duty quando a ultima centelha nao queimou (falha ou limitador)."""

    def __init__(self):
        self.buz = PWM(Pin(C.PINO_BUZZER))
        self.led = PWM(Pin(C.PINO_LED_CENTELHA))
        self.buz.duty_u16(0)
        self.led.duty_u16(0)
        self.f = 0
        self.duty = 0

    def atualizar(self, rpm, combustao, dfco):
        f = int(rpm / 60.0 * C.CILINDROS / 2.0 + 0.5)
        if f < C.PWM_FREQ_MIN:
            duty = 0
        elif combustao:
            duty = C.SOM_DUTY
        elif dfco:
            duty = C.SOM_DUTY_DFCO
        else:
            duty = 0          # falha de combustao ou corte do limitador: silencio
        mudou_f = False
        if f >= C.PWM_FREQ_MIN and abs(f - self.f) > max(0, self.f // 50):
            # buzzer e LED estao na mesma fatia de PWM: ajustar nos dois e
            # redundante no RP2040, mas mantem o LED certo se o pino mudar
            self.buz.freq(f)
            self.led.freq(f)
            self.f = f
            mudou_f = True
        if duty != self.duty or mudou_f:
            # reaplica o duty: ele e relativo ao periodo, que mudou com a frequencia
            self.buz.duty_u16(duty)
            self.led.duty_u16(duty)
            self.duty = duty

    def desligar(self):
        self.buz.duty_u16(0)
        self.led.duty_u16(0)


class LedInjetor:
    """LED do bico injetor: um pulso por ciclo (2 voltas), com a largura do
    tempo de injecao. O brilho medio e o duty do injetor."""

    def __init__(self):
        self.pwm = PWM(Pin(C.PINO_LED_INJETOR))
        self.pwm.duty_u16(0)
        self.f = 0
        self.duty = -1

    def atualizar(self, rpm, duty_frac):
        f = int(rpm / 120.0 + 0.5)
        if f < C.PWM_FREQ_MIN:
            duty = 0
        else:
            duty = int(duty_frac * 65535)
            if abs(f - self.f) > max(0, self.f // 50):
                self.pwm.freq(f)
                self.f = f
                self.duty = -1  # forca reaplicar o duty no novo periodo
        if duty != self.duty:
            self.pwm.duty_u16(duty)
            self.duty = duty

    def desligar(self):
        self.pwm.duty_u16(0)


class Botao:
    """Debounce por tempo; devolve 'curto' ao soltar ou 'longo' ao segurar."""

    def __init__(self):
        self.pin = Pin(C.PINO_BOTAO, Pin.IN, Pin.PULL_DOWN)
        self.estavel = 0
        self.bruto = 0
        self.t_mud = 0
        self.t_aperto = 0
        self.longo = False

    def ler(self, agora):
        v = self.pin.value()
        if v != self.bruto:
            self.bruto = v
            self.t_mud = agora
        if v != self.estavel and time.ticks_diff(agora, self.t_mud) >= C.DEBOUNCE_MS:
            self.estavel = v
            if v:
                self.t_aperto = agora
                self.longo = False
            elif not self.longo:
                return "curto"
        if (self.estavel and not self.longo and
                time.ticks_diff(agora, self.t_aperto) >= C.TOQUE_LONGO_MS):
            self.longo = True
            return "longo"
        return None


class Painel:
    """LCD 16x2: so reescreve as linhas que mudaram (cada escrita I2C custa tempo)."""

    def __init__(self):
        from lcd1602 import LCD1602
        i2c = I2C(C.PINO_I2C_ID, scl=Pin(C.PINO_SCL), sda=Pin(C.PINO_SDA), freq=400000)
        self.lcd = LCD1602(i2c, 2, 16)
        self.lcd.display()
        self.lcd.clear()
        self.linhas = ["", ""]
        self.pagina = 0

    def escrever(self, l1, l2=""):
        for r, txt in enumerate((l1, l2)):
            txt = (txt + " " * 16)[:16]
            if txt != self.linhas[r]:
                self.lcd.setCursor(0, r)
                self.lcd.print(txt)
                self.linhas[r] = txt

    def proxima(self):
        self.pagina = (self.pagina + 1) % 4

    def desenhar(self, ecu, motor, laco_max, perdidos):
        p = self.pagina
        if p == 0:
            l1 = "%5d rpm  T%3d%%" % (int(motor.rpm), int(ecu.tps))
            l2 = "L%.2f %s" % (motor.sonda, ecu.nome_modo)
        elif p == 1:
            tr = int(ecu.trim * 100)
            l1 = "Inj%5.2fms %s%d%%" % (ecu.inj, "+" if tr >= 0 else "-", abs(tr))
            l2 = "Avanco %4.1f grau" % ecu.avanco
        elif p == 2:
            l1 = "Bico %3d%% ciclo" % int(ecu.duty_injetor(motor.rpm) * 100)
            l2 = ecu.estado()
        else:
            l1 = "Falhas %d" % motor.falhas
            l2 = "Laco%dms Perd%d" % (laco_max, perdidos)
        self.escrever(l1, l2)
