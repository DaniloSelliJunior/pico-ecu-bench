import sys, os, shutil, glob
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import simulador
PICO = os.path.join(AQUI, "..", "pico")
sys.path.insert(0, PICO)
saida = sys.argv[1] if len(sys.argv) > 1 else "/tmp/ecusim"
os.makedirs(saida, exist_ok=True)
for f in glob.glob(os.path.join(PICO, "*.csv")): shutil.copy(f, saida)
os.chdir(saida)
if os.path.exists("log.csv"): os.remove("log.csv")
import main
main.run(max_ticks=44 * 200)
print("LCD final:", simulador.LCD1602.TELA, file=sys.stderr)
print("escritas PWM por pino:", {k: len(v) for k, v in simulador.REG.items()}, file=sys.stderr)
import json; json.dump({str(k): v for k, v in simulador.REG.items()}, open("pwm.json", "w"))
