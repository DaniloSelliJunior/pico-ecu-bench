"""captura.py - grava em CSV o que a Pico envia pela serial USB.

Uso:
  pip install pyserial matplotlib
  python captura.py                  # detecta a porta da Pico sozinho
  python captura.py --porta /dev/ttyACM0
  python captura.py --arquivo saida_thonny.txt   # converte texto copiado do Shell do Thonny

Feche o Thonny antes (ele ocupa a porta). Ctrl+C para parar.
Gera a pasta sessao_AAAAMMDD_HHMMSS/ com dados.csv, eventos.csv e stats.csv.
"""
import argparse
import datetime
import os
import sys

CAB_DADOS = ("t_ms,pedal,tps,rpm,inj_mapa,trim,inj,duty_inj,avanco,lambda_sonda,"
             "lambda_real,centelhas,falhas,modo,estado")
CAB_EVENTOS = "t_ms,evento"
CAB_STATS = "t_ms,laco_max_ms,laco_medio_ms,ticks_perdidos,mem_livre"


class Gravador:
    def __init__(self, pasta):
        os.makedirs(pasta, exist_ok=True)
        self.pasta = pasta
        self.arq = {}
        for nome, cab in (("D", CAB_DADOS), ("E", CAB_EVENTOS), ("S", CAB_STATS)):
            arquivo = {"D": "dados.csv", "E": "eventos.csv", "S": "stats.csv"}[nome]
            f = open(os.path.join(pasta, arquivo), "w", encoding="utf-8")
            f.write(cab + "\n")
            self.arq[nome] = f
        self.n = 0

    def linha(self, txt):
        txt = txt.strip()
        if len(txt) < 3 or txt[1] != "," or txt[0] not in self.arq:
            return  # cabecalho 'H,', mensagens do sistema etc.
        self.arq[txt[0]].write(txt[2:] + "\n")
        self.n += 1
        if txt[0] != "D" or self.n % 25 == 0:
            print(txt)
            for f in self.arq.values():
                f.flush()

    def fechar(self):
        for f in self.arq.values():
            f.close()
        print("Salvo em", self.pasta)


def achar_porta():
    from serial.tools import list_ports
    for p in list_ports.comports():
        if p.vid == 0x2E8A:  # Raspberry Pi (RP2040)
            return p.device
    sys.exit("Pico nao encontrada. Use --porta. (O Thonny esta fechado?)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--porta")
    ap.add_argument("--arquivo", help="texto copiado do Shell do Thonny")
    ap.add_argument("--saida", default=None)
    a = ap.parse_args()
    pasta = a.saida or datetime.datetime.now().strftime("sessao_%Y%m%d_%H%M%S")
    g = Gravador(pasta)
    try:
        if a.arquivo:
            with open(a.arquivo, encoding="utf-8", errors="ignore") as f:
                for l in f:
                    g.linha(l)
        else:
            import serial
            porta = a.porta or achar_porta()
            print("Lendo", porta, "(Ctrl+C para parar)")
            with serial.Serial(porta, 115200, timeout=1) as s:
                while True:
                    g.linha(s.readline().decode("utf-8", "ignore"))
    except KeyboardInterrupt:
        pass
    finally:
        g.fechar()


if __name__ == "__main__":
    main()
