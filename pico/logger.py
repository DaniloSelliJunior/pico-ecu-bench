# logger.py - telemetria: CSV na flash (com rotacao) e linhas pela serial USB
import os
import config as C

CABECALHO = ("t_ms,pedal,tps,rpm,inj_mapa,trim,inj,duty_inj,avanco,lambda_sonda,"
             "lambda_real,centelhas,falhas,modo,estado")
# estado: 0=OK 1=CORTE INJ 2=LIMITADOR 4=FALHA PEDAL
CODIGO = {"OK": 0, "CORTE INJ": 1, "LIMITADOR": 2, "FALHA PEDAL": 4}


def _tamanho(nome):
    try:
        return os.stat(nome)[6]
    except OSError:
        return -1


class Logger:
    def __init__(self):
        self.f = None
        self.pend = 0
        self.erros = 0
        self._abrir()

    def _abrir(self):
        try:
            novo = _tamanho(C.LOG_ARQUIVO) <= 0
            self.f = open(C.LOG_ARQUIVO, "a")
            if novo:
                self.f.write(CABECALHO + "\n")
        except OSError:
            self.f = None
            self.erros += 1

    def gravar(self, linha):
        if self.f is None:
            return
        try:
            self.f.write(linha + "\n")
            self.pend += 1
            if self.pend >= C.LOG_FLUSH_LINHAS:
                self.f.flush()
                self.pend = 0
                if _tamanho(C.LOG_ARQUIVO) > C.LOG_MAX_BYTES:
                    self.f.close()
                    try:
                        os.remove("log_old.csv")
                    except OSError:
                        pass
                    os.rename(C.LOG_ARQUIVO, "log_old.csv")
                    self._abrir()
        except OSError:
            self.erros += 1

    def fechar(self):
        if self.f:
            self.f.flush()
            self.f.close()
            self.f = None


def linha(t, ecu, motor):
    return "%d,%.1f,%.1f,%d,%.2f,%.3f,%.2f,%.3f,%.1f,%.3f,%.3f,%d,%d,%d,%d" % (
        t, ecu.pedal, ecu.tps, int(motor.rpm), ecu.inj_mapa, ecu.trim, ecu.inj,
        ecu.duty_injetor(motor.rpm), ecu.avanco, motor.sonda, min(motor.lam, 9.9),
        motor.centelhas, motor.falhas, ecu.modo, CODIGO[ecu.estado()])


def serial_dados(l):
    print("D," + l)


def serial_evento(t, txt):
    print("E,%d,%s" % (t, txt))


def serial_stats(txt):
    print("S," + txt)
