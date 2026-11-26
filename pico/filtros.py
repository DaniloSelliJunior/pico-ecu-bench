# filtros.py - tratamento de sinal sem alocacao de memoria no laco principal


class MediaMovel:
    """Media movel com buffer circular: O(1) por amostra (soma incremental)."""

    def __init__(self, n):
        self.n = n
        self.buf = [0.0] * n
        self.i = 0
        self.cheio = False
        self.soma = 0.0

    def add(self, x):
        self.soma += x - self.buf[self.i]
        self.buf[self.i] = x
        self.i += 1
        if self.i == self.n:
            self.i = 0
            self.cheio = True
        return self.valor()

    def valor(self):
        k = self.n if self.cheio else self.i
        return self.soma / k if k else 0.0

    def mais_antigo(self):
        """Amostra mais antiga da janela (para medir variacao na janela)."""
        if not self.cheio:
            return self.buf[0]
        return self.buf[self.i]


class Histerese:
    """Comparador Schmitt: liga acima de 'alto', desliga abaixo de 'alto - h'.

    Evita que a saida fique oscilando quando o sinal ronda o limiar.
    """

    def __init__(self, alto, h):
        self.alto = alto
        self.baixo = alto - h
        self.estado = False
        self.trocas = 0

    def add(self, x):
        novo = self.estado
        if not self.estado and x > self.alto:
            novo = True
        elif self.estado and x < self.baixo:
            novo = False
        if novo != self.estado:
            self.trocas += 1
            self.estado = novo
        return self.estado
