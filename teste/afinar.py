# roda ECU + motor sem hardware para afinar parametros
import sys, os, random
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pico"))
os.chdir(os.path.join(os.path.dirname(__file__), "..", "pico"))
import config as C, motor
from ecu import ECU
random.seed(2)
def rodar(modo, perfil, T=12.0):
    e = ECU(); 
    while e.modo != modo: e.proximo_modo()
    m = motor.Motor(random.random, 1); dt=0.005; t=0; out=[]; corte=False
    n=0
    while t < T:
        if n % 2 == 0:
            ped = perfil(t)
            e.entrada_pedal(C.PEDAL_MIN + ped*(C.PEDAL_MAX-C.PEDAL_MIN)/100, 10)
            corte = e.atualizar(0.01, m.rpm, m.sonda)
        m.passo(dt, e.tps, e.inj, e.avanco, corte)
        if n % 100 == 0: out.append((round(t,1), int(m.rpm), round(e.tps,1), round(m.lam,2), round(e.trim,2), e.estado(), m.falhas))
        t+=dt; n+=1
    return out, m, e
def pull(t): return 100 if 3 <= t < 6 else 0
for modo in range(3):
    out, m, e = rodar(modo, pull)
    print(C.MODOS[modo][0], "falhas", m.falhas)
    for o in out: print("  ", o)
