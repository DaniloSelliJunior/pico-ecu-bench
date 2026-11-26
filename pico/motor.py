# motor.py - MODELO SIMULADO do motor (o "dinamometro virtual" da bancada)
#
# Este arquivo NAO faz parte da ECU: ele substitui o motor que nao existe,
# como num teste hardware-in-the-loop (HIL). A ECU nunca le os valores
# internos daqui; ela so recebe o RPM (sensor de rotacao) e a lambda
# (sonda de oxigenio), e manda borboleta, injecao, ignicao e corte.
#
# Motor ficticio: monocilindrico, 4 tempos, estilo motor de moto usado em
# Formula SAE. Modelo de valor medio para o ar e a rotacao, com a combustao
# decidida evento a evento (cada centelha pode falhar ou nao).
# Sem dependencia de hardware: roda igual no PC (gerar_mapas.py, testes).
import math

AR_VAZAMENTO = 0.02     # ar que passa com a borboleta fechada
INJ_K = 10.0            # ms de injecao para lambda 1 com enchimento 100%
K_TORQUE = 12000.0      # aceleracao maxima (rpm/s) com enchimento 100%
ATRITO_0 = 184.0        # rpm/s
ATRITO_2 = 87.9         # rpm/s por (krpm)^2  -> giro livre maximo ~10.500 rpm
K_BOMBEAMENTO = 250.0   # freio-motor: rpm/s por krpm com borboleta fechada
VE_PICO_RPM = 7000.0    # rotacao de maior eficiencia volumetrica
VE_LARGURA = 3500.0
PARTIDA_RPM = 450       # abaixo disso o motor de arranque atua
PARTIDA_ACEL = 1500.0
SONDA_TAU = 0.15        # s, atraso de 1a ordem da sonda lambda


def abertura(tps):
    """Abertura efetiva da borboleta (0..1), nao linear."""
    t = max(0.0, min(100.0, tps)) / 100.0
    return AR_VAZAMENTO + (1 - AR_VAZAMENTO) * math.sin(math.pi / 2 * t) ** 1.5


def enchimento(tps, rpm):
    """Fracao de ar admitida (0..1): borboleta x eficiencia volumetrica."""
    ve = 0.72 + 0.28 * math.exp(-((rpm - VE_PICO_RPM) / VE_LARGURA) ** 2)
    return abertura(tps) * ve


def inj_ideal(tps, rpm):
    """Tempo de injecao (ms) que daria lambda = 1."""
    return INJ_K * enchimento(tps, rpm)


def avanco_mbt(tps, rpm):
    """Avanco de ignicao de melhor torque (graus antes do PMS)."""
    return 12.0 + 22.0 * min(rpm, 10000.0) / 10000.0 - 10.0 * enchimento(tps, rpm)


def eficiencia_mistura(lam):
    return max(0.0, 1.0 - 2.5 * (lam - 0.92) ** 2)


def prob_falha(lam):
    if lam > 1.2:
        return min(1.0, (lam - 1.2) / 0.3)
    if lam < 0.6:
        return min(1.0, (0.6 - lam) / 0.2)
    return 0.0


def eficiencia_ignicao(avanco, mbt):
    return max(0.0, 1.0 - ((avanco - mbt) / 30.0) ** 2)


class Motor:
    def __init__(self, aleatorio, cilindros=1):
        self.rnd = aleatorio          # funcao que devolve um float em [0, 1)
        self.cil = cilindros
        self.rpm = 0.0
        self.lam = 1.0                # lambda real da ultima combustao
        self.sonda = 1.0              # leitura da sonda (com atraso)
        self.combustao = False        # a ultima centelha queimou?
        self.fase = 0.0               # fracao ate a proxima centelha
        self.centelhas = 0
        self.falhas = 0               # centelhas sem combustao por mistura ruim

    def passo(self, dt, tps, inj_ms, avanco, corte_ign):
        """Avanca dt segundos. Devolve True se houve uma centelha neste passo."""
        rpm = self.rpm
        a = enchimento(tps, rpm)
        lam = 9.9 if inj_ms <= 0.01 else INJ_K * a / inj_ms
        self.lam = lam

        # eventos de combustao: (cil/2) centelhas por volta num 4 tempos
        self.fase += rpm / 60.0 * self.cil / 2.0 * dt
        evento = False
        while self.fase >= 1.0:
            self.fase -= 1.0
            evento = True
            self.centelhas += 1
            if rpm < 150 or corte_ign or lam > 9:
                self.combustao = False
            elif self.rnd() < prob_falha(lam):
                self.combustao = False
                self.falhas += 1
            else:
                self.combustao = True
        if rpm < 150:
            self.combustao = False

        # o torque de um ciclo vale ate a proxima centelha (valor medio)
        torque = 0.0
        if self.combustao:
            torque = K_TORQUE * a * eficiencia_mistura(lam) * \
                eficiencia_ignicao(avanco, avanco_mbt(tps, rpm))
        k = rpm / 1000.0
        atrito = (ATRITO_0 * min(1.0, rpm / 300.0) + ATRITO_2 * k * k +
                  K_BOMBEAMENTO * k * (1.0 - abertura(tps)))
        acel = torque - atrito
        if rpm < PARTIDA_RPM:
            acel += PARTIDA_ACEL
        self.rpm = max(0.0, rpm + acel * dt)

        # sonda lambda: le ar puro (1,6) quando nao ha combustao
        alvo = min(lam, 1.6) if self.combustao else 1.6
        self.sonda += (alvo - self.sonda) * min(1.0, dt / SONDA_TAU)
        return evento
