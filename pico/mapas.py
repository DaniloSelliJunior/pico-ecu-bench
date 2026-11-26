# mapas.py - mapas da ECU (tabelas RPM x borboleta) lidos de CSV na flash
#
# Formato do CSV (igual ao de softwares de calibracao):
#   tps\rpm,1000,2000,...,12000
#   0,1.2,1.3,...
#   2,...
# Trocar o motor de calibracao = trocar o arquivo, sem mexer no codigo.


def _localizar(eixo, x):
    """Indice i e fracao f tais que x = eixo[i] + f*(eixo[i+1]-eixo[i]).
    Fora da faixa, satura na borda (como uma ECU real)."""
    n = len(eixo)
    if x <= eixo[0]:
        return 0, 0.0
    if x >= eixo[n - 1]:
        return n - 2, 1.0
    i = 0
    while x > eixo[i + 1]:
        i += 1
    return i, (x - eixo[i]) / (eixo[i + 1] - eixo[i])


class Mapa:
    def __init__(self, nome_arquivo):
        self.nome = nome_arquivo
        with open(nome_arquivo) as f:
            linhas = [l.strip() for l in f if l.strip()]
        self.rpm = [float(v) for v in linhas[0].split(",")[1:]]
        self.tps = []
        self.val = []
        for l in linhas[1:]:
            c = l.split(",")
            self.tps.append(float(c[0]))
            self.val.append([float(v) for v in c[1:]])

    def ler(self, rpm, tps):
        """Interpolacao bilinear entre as 4 celulas vizinhas."""
        i, fr = _localizar(self.rpm, rpm)
        j, ft = _localizar(self.tps, tps)
        v = self.val
        a = v[j][i] + (v[j][i + 1] - v[j][i]) * fr          # linha de tps baixo
        b = v[j + 1][i] + (v[j + 1][i + 1] - v[j + 1][i]) * fr  # linha de tps alto
        return a + (b - a) * ft
