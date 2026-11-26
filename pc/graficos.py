"""graficos.py - figuras e numeros do relatorio a partir de uma sessao capturada.

Uso:
  python graficos.py sessao_20261201_153000
  python graficos.py --log log.csv            # log baixado da flash da Pico
Opcional: --mapa ../pico/mapa_inj.csv  (mapa usado no grafico de calor)
"""
import argparse
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

AQUI = os.path.dirname(os.path.abspath(__file__))
MODOS = {0: "BOM", 1: "POBRE", 2: "POBRE+SONDA"}
CORES = {0: "tab:green", 1: "tab:red", 2: "tab:blue"}
LIMITADOR = 9500


def ler(caminho):
    if not caminho or not os.path.exists(caminho):
        return []
    with open(caminho, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def col(d, k):
    return [num(l.get(k)) for l in d]


def salvar(fig, pasta, nome):
    p = os.path.join(pasta, nome)
    fig.tight_layout()
    fig.savefig(p, dpi=150)
    plt.close(fig)
    print("  figura:", p)


def faixas_modo(ax, t, modo):
    """Pinta o fundo conforme o modo ativo."""
    ini = 0
    for i in range(1, len(t) + 1):
        if i == len(t) or modo[i] != modo[ini]:
            ax.axvspan(t[ini], t[i - 1], color=CORES.get(int(modo[ini]), "grey"), alpha=0.07, lw=0)
            ini = i


def achar_puxadas(t, tps, rpm, modo):
    """Trechos de borboleta toda aberta (>95%) com duracao > 1 s."""
    res, i, n = [], 0, len(t)
    while i < n:
        if tps[i] is not None and tps[i] > 95:
            j = i
            while j + 1 < n and tps[j + 1] is not None and tps[j + 1] > 95:
                j += 1
            if t[j] - t[i] > 1.0:
                res.append((i, j))
            i = j + 1
        else:
            i += 1
    out = []
    for i, j in res:
        # o inicio real da puxada e quando a borboleta comecou a abrir
        while i > 0 and tps[i - 1] is not None and tps[i - 1] > 20:
            i -= 1
        if i > 0:
            i -= 1
        t3 = t9 = None
        for k in range(i, j + 1):
            if t3 is None and rpm[k] >= 3000:
                t3 = t[k]
            if t9 is None and rpm[k] >= 9000:
                t9 = t[k]
        valido = rpm[i] < 3000  # so vale se a puxada comecou de baixo
        out.append({"i": i, "j": j, "modo": int(modo[i]), "rpm_max": max(rpm[i:j + 1]),
                    "rpm_ini": rpm[i],
                    "t_3_9": (t9 - t3) if (valido and t3 is not None and t9 is not None) else None})
    return out


def graficos(dados, eventos, stats, pasta, mapa_csv):
    if not dados:
        print("Sem dados.")
        return
    t0 = num(dados[0]["t_ms"])
    t = [(num(l["t_ms"]) - t0) / 1000 for l in dados]
    ped, tps, rpm = col(dados, "pedal"), col(dados, "tps"), col(dados, "rpm")
    lam, trim, modo = col(dados, "lambda_sonda"), col(dados, "trim"), col(dados, "modo")
    est, fal = col(dados, "estado"), col(dados, "falhas")

    # 1) visao geral
    fig, ax = plt.subplots(4, 1, figsize=(10, 8.5), sharex=True)
    for a in ax:
        faixas_modo(a, t, modo)
        a.grid(alpha=.3)
    ax[0].plot(t, ped, lw=1, label="pedal (%)")
    ax[0].plot(t, tps, lw=1.4, label="borboleta (%)")
    falha = [100 if e == 4 else None for e in est]
    ax[0].plot(t, falha, lw=6, c="m", alpha=.5, label="falha do pedal")
    ax[0].set_ylabel("%"); ax[0].legend(fontsize=8, loc="upper right")
    ax[1].plot(t, rpm, c="k", lw=1)
    ax[1].axhline(LIMITADOR, ls="--", c="tab:red", lw=1, label="limitador")
    ax[1].set_ylabel("RPM"); ax[1].legend(fontsize=8, loc="upper right")
    ax[2].plot(t, lam, c="tab:purple", lw=1, label="lambda (sonda)")
    ax[2].axhline(1.0, ls="--", c="k", lw=.8)
    ax[2].set_ylim(0.7, 1.7); ax[2].set_ylabel("lambda")
    ax2 = ax[2].twinx()
    ax2.plot(t, [100 * x for x in trim], c="tab:orange", lw=1.4, label="correção lambda (%)")
    ax2.set_ylabel("correção (%)")
    ax[2].legend(fontsize=8, loc="upper left"); ax2.legend(fontsize=8, loc="upper right")
    ax[3].plot(t, [100 * x for x in col(dados, "duty_inj")], c="tab:green", lw=1, label="duty do bico injetor (%)")
    ax[3].set_ylabel("duty (%)"); ax[3].set_xlabel("tempo (s)")
    ax3 = ax[3].twinx()
    ax3.plot(t, fal, c="tab:red", lw=1.4, label="falhas acumuladas")
    ax3.set_ylabel("falhas")
    ax[3].legend(fontsize=8, loc="upper left"); ax3.legend(fontsize=8, loc="center left")
    ax[0].set_title("Visão geral do ensaio (fundo: verde = mapa bom, vermelho = pobre, azul = pobre + sonda)")
    salvar(fig, pasta, "fig1_visao_geral.png")

    # 2) puxadas de borboleta toda aberta, por modo
    puxadas = achar_puxadas(t, tps, rpm, modo)
    if puxadas:
        fig, ax = plt.subplots(figsize=(9, 4))
        vistos = set()
        for p in puxadas:
            ts = [x - t[p["i"]] for x in t[p["i"]:p["j"] + 1]]
            m = p["modo"]
            ax.plot(ts, rpm[p["i"]:p["j"] + 1], c=CORES[m], lw=1.8,
                    label=MODOS[m] if m not in vistos else None)
            vistos.add(m)
        ax.axhline(LIMITADOR, ls="--", c="k", lw=1, label="limitador")
        ax.set_xlabel("tempo desde o pedal no fundo (s)"); ax.set_ylabel("RPM")
        ax.set_title("Aceleração com borboleta toda aberta: efeito do mapa de injeção")
        ax.grid(alpha=.3); ax.legend()
        salvar(fig, pasta, "fig2_puxadas.png")

    # 3) mapa de injecao com os pontos de operacao
    if mapa_csv and os.path.exists(mapa_csv):
        with open(mapa_csv) as f:
            linhas = [l.strip().split(",") for l in f if l.strip()]
        eixo_rpm = [float(v) for v in linhas[0][1:]]
        eixo_tps = [float(l[0]) for l in linhas[1:]]
        val = [[float(v) for v in l[1:]] for l in linhas[1:]]
        fig, ax = plt.subplots(figsize=(9, 4.5))
        im = ax.pcolormesh(range(len(eixo_rpm) + 1), range(len(eixo_tps) + 1), val,
                           cmap="viridis", shading="flat")
        for j in range(len(eixo_tps)):
            for i in range(len(eixo_rpm)):
                ax.text(i + .5, j + .5, "%.1f" % val[j][i], ha="center", va="center",
                        fontsize=6.5, color="w" if val[j][i] < max(map(max, val)) * .6 else "k")

        def pos(eixo, x):
            if x <= eixo[0]:
                return 0.5
            for k in range(len(eixo) - 1):
                if x <= eixo[k + 1]:
                    return k + .5 + (x - eixo[k]) / (eixo[k + 1] - eixo[k])
            return len(eixo) - .5
        xs = [pos(eixo_rpm, r) for r in rpm if r is not None]
        ys = [pos(eixo_tps, b) for b in tps if b is not None]
        ax.plot(xs, ys, c="w", lw=.6, alpha=.8)
        ax.scatter(xs, ys, s=4, c="r", zorder=3, label="pontos de operação")
        ax.set_xticks([k + .5 for k in range(len(eixo_rpm))])
        ax.set_xticklabels([str(int(r)) for r in eixo_rpm], fontsize=7)
        ax.set_yticks([k + .5 for k in range(len(eixo_tps))])
        ax.set_yticklabels([str(int(v)) for v in eixo_tps], fontsize=7)
        ax.set_xlabel("RPM"); ax.set_ylabel("borboleta (%)")
        fig.colorbar(im, ax=ax, label="tempo de injeção (ms)")
        ax.set_title("Mapa de injeção (%s) e caminho percorrido no ensaio" % os.path.basename(mapa_csv))
        ax.legend(fontsize=8, loc="lower right", framealpha=.9)
        salvar(fig, pasta, "fig3_mapa_injecao.png")

    # 4) desempenho do laco
    if stats:
        ts = [(num(s["t_ms"]) - t0) / 1000 for s in stats]
        fig, ax = plt.subplots(figsize=(9, 3))
        ax.plot(ts, col(stats, "laco_max_ms"), marker="o", label="laço máx (ms)")
        ax.plot(ts, col(stats, "laco_medio_ms"), marker="o", label="laço médio (ms)")
        ax.axhline(5, ls="--", c="k", lw=1, label="período do tick (5 ms)")
        ax.set_xlabel("tempo (s)"); ax.legend(); ax.grid(alpha=.3)
        ax.set_title("Tempo de execução do laço principal")
        salvar(fig, pasta, "fig4_desempenho.png")

    # ---------- resumo numerico ----------
    print("\nRESUMO PARA O RELATORIO")
    print("  duracao %.0f s, %d amostras" % (t[-1], len(t)))
    print("  puxadas (borboleta > 95%):")
    for p in puxadas:
        if p["rpm_ini"] >= 3000:
            txt = "comecou a %d rpm (nao comparavel)" % p["rpm_ini"]
        else:
            txt = "%.2f s" % p["t_3_9"] if p["t_3_9"] else "nao chegou a 9000"
        print("    %-12s rpm max %5d | 3000->9000 rpm: %s" % (MODOS[p["modo"]], p["rpm_max"], txt))
    for m in sorted(set(int(x) for x in modo)):
        idx = [k for k in range(len(t)) if int(modo[k]) == m]
        dur = len(idx) * (t[1] - t[0]) if len(t) > 1 else 0
        f = sum(fal[k] - fal[k - 1] for k in idx if k > 0 and int(modo[k - 1]) == m)
        cen = col(dados, "centelhas")
        nc = sum(cen[k] - cen[k - 1] for k in idx if k > 0 and int(modo[k - 1]) == m)
        ok = [lam[k] for k in idx if est[k] == 0 and rpm[k] > 1000 and lam[k] < 1.55]
        print("  modo %-12s %5.1f s | falhas %4d de %d centelhas (%.1f%%) | lambda media %.3f | correcao final %+.0f%%" % (
            MODOS[m], dur, f, nc, 100.0 * f / nc if nc else 0, sum(ok) / len(ok) if ok else 0,
            100 * trim[idx[-1]]))
    if stats:
        s = stats[-1]
        print("  laco max %s ms | medio %s ms | ticks perdidos %s | mem livre %s" % (
            s["laco_max_ms"], s["laco_medio_ms"], s["ticks_perdidos"], s["mem_livre"]))
    for e in eventos:
        print("  evento %-18s t=%.1f s" % (e["evento"], (num(e["t_ms"]) - t0) / 1000))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pasta", nargs="?")
    ap.add_argument("--log")
    ap.add_argument("--mapa", default=os.path.join(AQUI, "..", "pico", "mapa_inj.csv"))
    a = ap.parse_args()
    if a.log:
        graficos(ler(a.log), [], [], os.path.dirname(os.path.abspath(a.log)), a.mapa)
    elif a.pasta:
        graficos(ler(os.path.join(a.pasta, "dados.csv")), ler(os.path.join(a.pasta, "eventos.csv")),
                 ler(os.path.join(a.pasta, "stats.csv")), a.pasta, a.mapa)
    else:
        ap.error("informe a pasta da sessao ou --log")


if __name__ == "__main__":
    main()
