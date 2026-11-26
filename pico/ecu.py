# ecu.py - logica da ECU (sem acesso a hardware: testavel no PC)
#
# Entradas: pedal (ADC), RPM (sensor de rotacao), lambda (sonda).
# Saidas:   borboleta (servo), tempo de injecao, avanco, corte de ignicao.
import config as C
from filtros import MediaMovel, Histerese
from mapas import Mapa

OK = "OK"


def _lim(x, a, b):
    return a if x < a else b if x > b else x


class ECU:
    def __init__(self):
        self.mapa_ign = Mapa(C.MAPA_IGN)
        self._cache = {}
        self.modo = 0
        self._carregar_modo()

        self.pedal_filtro = MediaMovel(C.PEDAL_JANELA)
        self.pedal_bruto = 0.0   # % do ADC
        self.pedal = 0.0         # % de curso do pedal
        self.falha_pedal = False
        self.falhas_pedal = 0
        self._ms_fora = 0
        self._ms_dentro = 0

        self.tps = 0.0           # borboleta comandada (%)
        self.lenta_int = 0.0
        self.trim = 0.0          # correcao lambda (fracao)
        self.cl_ativo = False
        self.limitador = Histerese(C.LIMITADOR_RPM, C.LIMITADOR_HIST)
        self.dfco = False
        self.t_func = 0.0
        self.cl_espera = 0.0

        self.inj_mapa = 0.0
        self.inj = 0.0
        self.avanco = 0.0

    # ---------------- modos (mapa + sonda) ----------------
    def _carregar_modo(self):
        nome, arq, sonda = C.MODOS[self.modo]
        if arq not in self._cache:
            self._cache[arq] = Mapa(arq)
        self.mapa_inj = self._cache[arq]
        self.sonda_on = sonda
        self.nome_modo = nome
        self.trim = 0.0

    def proximo_modo(self):
        self.modo = (self.modo + 1) % len(C.MODOS)
        self._carregar_modo()
        return self.nome_modo

    # ---------------- pedal (APPS) com diagnostico ----------------
    def entrada_pedal(self, adc_pct, dt_ms):
        self.pedal_bruto = adc_pct
        fora = adc_pct < C.PEDAL_FALHA_BAIXO or adc_pct > C.PEDAL_FALHA_ALTO
        if fora:
            self._ms_fora += dt_ms
            self._ms_dentro = 0
            if not self.falha_pedal and self._ms_fora >= C.PEDAL_FALHA_MS:
                self.falha_pedal = True
                self.falhas_pedal += 1
        else:
            self._ms_dentro += dt_ms
            self._ms_fora = 0
            if self.falha_pedal and self._ms_dentro >= C.PEDAL_RECUPERA_MS:
                self.falha_pedal = False
                self.pedal_filtro = MediaMovel(C.PEDAL_JANELA)
        if fora:
            return  # leitura invalida nao entra no filtro
        p = (adc_pct - C.PEDAL_MIN) / (C.PEDAL_MAX - C.PEDAL_MIN) * 100.0
        p = _lim(p, 0.0, 100.0)
        p = self.pedal_filtro.add(p)
        self.pedal = 0.0 if p < C.PEDAL_ZONA_MORTA else p

    # ---------------- ciclo da ECU ----------------
    def atualizar(self, dt, rpm, sonda):
        pedido = 0.0 if self.falha_pedal else self.pedal

        # marcha lenta: PI no RPM, atuando na borboleta
        erro = C.LENTA_RPM - rpm
        if erro > -800 and rpm > 300:   # nao integra durante desaceleracao
            self.lenta_int = _lim(self.lenta_int + C.LENTA_KI * erro * dt,
                                  -C.LENTA_BASE, C.LENTA_MAX)
        lenta = _lim(C.LENTA_BASE + C.LENTA_KP * erro + self.lenta_int, 0.0, C.LENTA_MAX)
        alvo = pedido + lenta * (1.0 - pedido / 100.0)

        # borboleta eletronica com limite de velocidade (slew rate)
        passo = C.TPS_SLEW * dt
        self.tps = _lim(self.tps + _lim(alvo - self.tps, -passo, passo), 0.0, 100.0)

        # corte de injecao em desaceleracao (DFCO)
        if pedido < 1.0 and rpm > C.DFCO_RPM:
            self.dfco = True
        elif self.dfco and (rpm < C.DFCO_VOLTA_RPM or pedido >= 1.0):
            self.dfco = False

        corte = self.limitador.add(rpm)

        self.t_func = self.t_func + dt if rpm > 800 else 0.0

        # mapas
        self.inj_mapa = self.mapa_inj.ler(rpm, self.tps)
        self.avanco = self.mapa_ign.ler(rpm, self.tps)

        # correcao lambda em malha fechada (integral)
        # apos um corte (limitador ou DFCO) a sonda le ar puro: espera 0,3 s
        if self.dfco or corte:
            self.cl_espera = 0.3
        elif self.cl_espera > 0:
            self.cl_espera -= dt
        self.cl_ativo = (self.sonda_on and rpm > C.LAMBDA_RPM_MIN and self.cl_espera <= 0
                         and self.t_func * 1000 > C.LAMBDA_ATRASO_MS)
        if self.cl_ativo:
            self.trim = _lim(self.trim + C.LAMBDA_KI * (sonda - 1.0) * dt,
                             -C.LAMBDA_TRIM_MAX, C.LAMBDA_TRIM_MAX)

        self.inj = 0.0 if self.dfco else self.inj_mapa * (1.0 + self.trim)
        return corte

    def duty_injetor(self, rpm):
        """Fracao do ciclo com o bico aberto (um ciclo = 2 voltas)."""
        if rpm < 100:
            return 0.0
        periodo_ms = 120000.0 / rpm
        return min(1.0, self.inj / periodo_ms)

    # ---------------- estado para LCD / log ----------------
    def estado(self):
        if self.falha_pedal:
            return "FALHA PEDAL"
        if self.limitador.estado:
            return "LIMITADOR"
        if self.dfco:
            return "CORTE INJ"
        return OK
