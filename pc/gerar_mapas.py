"""gerar_mapas.py - "calibracao no dinamometro virtual".

Varre o modelo do motor (pico/motor.py) nos pontos da grade e gera:
  mapa_inj.csv        injecao para lambda 1 (mapa bem calibrado)
  mapa_inj_pobre.csv  o mesmo mapa com 25% menos combustivel (mal calibrado)
  mapa_ign.csv        avanco de melhor torque (MBT)

Uso: python gerar_mapas.py   (grava os CSV na pasta ../pico)
Depois salve os 3 CSV na Pico junto com os .py.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
PICO = os.path.join(AQUI, "..", "pico")
sys.path.insert(0, PICO)
import motor  # noqa: E402

RPM = [1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000, 9000, 10000]
TPS = [0, 2, 5, 10, 20, 35, 50, 75, 100]
FATOR_POBRE = 0.75


def gravar(nome, func, casas):
    with open(os.path.join(PICO, nome), "w") as f:
        f.write("tps\\rpm," + ",".join(str(r) for r in RPM) + "\n")
        for t in TPS:
            f.write(str(t) + "," + ",".join(("%." + str(casas) + "f") % func(t, r)
                                            for r in RPM) + "\n")
    print("gravado", nome)


if __name__ == "__main__":
    gravar("mapa_inj.csv", lambda t, r: motor.inj_ideal(t, r), 2)
    gravar("mapa_inj_pobre.csv", lambda t, r: motor.inj_ideal(t, r) * FATOR_POBRE, 2)
    gravar("mapa_ign.csv", lambda t, r: round(motor.avanco_mbt(t, r) * 2) / 2, 1)
