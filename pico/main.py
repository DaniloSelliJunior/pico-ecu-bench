# main.py - ECU de bancada (hardware-in-the-loop) para Raspberry Pi Pico
# AOC2 / UFSCar - Projeto Final (Opcao 2)
#
# Um Timer de hardware gera ticks de 5 ms; a interrupcao so incrementa um
# contador e todo o trabalho roda no laco principal (ISR curta +
# processamento adiado). Por tick:
#   200 Hz  modelo do motor + som e LED da centelha
#   100 Hz  ECU (pedal, borboleta, mapas, correcao lambda, limites) + LED do bico
#    50 Hz  servo da borboleta
#    10 Hz  telemetria pela serial
# Tarefas lentas (LCD, flash, estatisticas) rodam por tempo, entre os ticks.
from machine import Timer, idle
import time
import gc

try:
    from random import getrandbits
except ImportError:
    from urandom import getrandbits

import config as C
from motor import Motor
from ecu import ECU
from hw import Pedal, Servo, Ignicao, LedInjetor, Botao, Painel
import logger

DT = C.TICK_MS / 1000.0
DT_ECU = DT * C.ECU_A_CADA

_contador = 0


def _isr(_t):
    global _contador
    _contador += 1


def _aleatorio():
    return getrandbits(16) / 65536.0


def run(max_ticks=None):
    painel = Painel()
    painel.escrever("ECU de bancada", "AOC2 - iniciando")

    ecu = ECU()
    motor = Motor(_aleatorio, C.CILINDROS)
    pedal = Pedal()
    servo = Servo()
    ign = Ignicao()
    led_inj = LedInjetor()
    botao = Botao()
    log = logger.Logger()

    corte = False
    laco_max = 0
    laco_soma = 0
    laco_n = 0
    perdidos = 0
    agora = time.ticks_ms()
    t_lcd = t_log = t_stats = agora

    logger.serial_evento(agora, "INICIO " + ecu.nome_modo)
    print("H," + logger.CABECALHO)

    n = 0
    timer = Timer(period=C.TICK_MS, mode=Timer.PERIODIC, callback=_isr)
    try:
        while True:
            alvo = _contador
            if alvo == n:
                idle()
                continue
            t0 = time.ticks_ms()
            if alvo - n > C.MAX_ATRASO_TICKS:
                perdidos += alvo - n - 1
                n = alvo - 1

            while n < alvo:
                n += 1
                agora = time.ticks_ms()

                # motor simulado (200 Hz); som e LED da centelha
                motor.passo(DT, ecu.tps, ecu.inj, ecu.avanco, corte)
                ign.atualizar(motor.rpm, motor.combustao, ecu.dfco)

                # ECU (100 Hz)
                if n % C.ECU_A_CADA == 0:
                    falha_ant = ecu.falha_pedal
                    ecu.entrada_pedal(pedal.ler(), C.TICK_MS * C.ECU_A_CADA)
                    corte = ecu.atualizar(DT_ECU, motor.rpm, motor.sonda)
                    led_inj.atualizar(motor.rpm, ecu.duty_injetor(motor.rpm))
                    if ecu.falha_pedal != falha_ant:
                        logger.serial_evento(agora, "FALHA_PEDAL" if ecu.falha_pedal
                                             else "PEDAL_OK")

                if n % C.SERVO_A_CADA == 0:
                    servo.tps(ecu.tps)

                ev = botao.ler(agora)
                if ev == "curto":
                    painel.proxima()
                elif ev == "longo":
                    logger.serial_evento(agora, "MODO " + ecu.proximo_modo())

                if n % C.REGISTRO_A_CADA == 0:
                    l = logger.linha(agora, ecu, motor)
                    logger.serial_dados(l)
                    if time.ticks_diff(agora, t_log) >= C.LOG_A_CADA_MS:
                        t_log = agora
                        log.gravar(l)

                if max_ticks is not None and n >= max_ticks:
                    raise KeyboardInterrupt

            # ---------- tarefas lentas, por tempo ----------
            agora = time.ticks_ms()
            if time.ticks_diff(agora, t_lcd) >= C.LCD_PERIODO_MS:
                t_lcd = agora
                painel.desenhar(ecu, motor, laco_max, perdidos)
            if time.ticks_diff(agora, t_stats) >= C.STATS_PERIODO_MS:
                t_stats = agora
                logger.serial_stats("%d,%d,%.2f,%d,%d" % (
                    agora, laco_max, laco_soma / max(1, laco_n), perdidos, gc.mem_free()))

            dt = time.ticks_diff(time.ticks_ms(), t0)
            laco_soma += dt
            laco_n += 1
            if dt > laco_max:
                laco_max = dt
    except KeyboardInterrupt:
        pass
    finally:
        timer.deinit()
        ign.desligar()
        led_inj.desligar()
        servo.tps(0)
        log.fechar()
        painel.escrever("ECU parada", "log salvo")
        logger.serial_evento(time.ticks_ms(), "FIM")


if __name__ == "__main__":
    run()
