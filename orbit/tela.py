#!/usr/bin/env python3
"""PT-RIO ORBIT - tela de palpites para o Termux. SOMENTE LEITURA.
Uso: tela.py [--vivo [MIN]] [--sem-cor] [--lab ARQ] [--store ARQ]
--vivo MIN: atualiza (git pull + redesenha) a cada MIN minutos. Ctrl+C sai."""
import os, subprocess, sys, time
from datetime import datetime
from shutil import get_terminal_size

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.dont_write_bytecode = True
import painel2 as P

COR = True


def c(txt, *cod):
    return f"\033[{';'.join(cod)}m{txt}\033[0m" if COR and cod else str(txt)


def barra(frac, larg=14, cheio="█", vazio="░"):
    n = max(0, min(larg, round(frac * larg)))
    return cheio * n + vazio * (larg - n)


def chips(lista):
    return "  ".join(f"{c(f'{g:02d}', '1', '36')} {P.EMOJIS[g-1]} {P.BICHOS[g-1]} {c('×' + str(n), '2')}" for g, n in lista) or c("sem dados", "2")


def titulo(t, larg):
    return "\n" + c("▌" + t, "1", "35") + " " + c("─" * max(0, larg - len(t) - 2), "2")


def desenhar(d, agora, larg):
    out = []
    out.append(c("╭" + "─" * (larg - 2) + "╮", "36"))
    cab = f"PT-RIO ORBIT  {P.dia_curto(agora.strftime('%Y-%m-%d'))} {agora:%H:%M}"
    out.append(c("│", "36") + c((" " + cab).ljust(larg - 2), "1") + c("│", "36"))
    out.append(c("╰" + "─" * (larg - 2) + "╯", "36"))
    if d["sorteios"]:
        (dt, hr), v = d["sorteios"][0]
        out.append(c(f"Último sorteio: {P.dia_curto(dt)} {hr} · {P.bicho(v[1][1])}", "2"))
    sl = P.proximos(d, agora)
    out.append(titulo("PRÓXIMOS PALPITES", larg))
    if not sl:
        out.append(c("Nenhum palpite aberto agora.", "2"))
    for i, (dt, hr) in enumerate(sl[:4]):
        marca = c(" ◀ próximo", "1", "33") if i == 0 else ""
        out.append(c(f"{P.dia_curto(dt)} {hr}", "1") + marca)
        for alvo, rot in (("G1", "1º prêmio"), ("G5", "Qualquer")):
            out.append(f" {c(rot.ljust(9), '2')} " + chips(P.votos(d["pend"], alvo, dt, hr)[:3]))
    n, h, k = P.h1_dados(d)
    p0 = P.chance("G1", k)
    out.append(titulo("TESTE H1", larg))
    out.append(f"{c(barra(n / 250), '36')} {n}/250 ({min(100, 100 * n // 250)}%)")
    taxa = f"{100 * h / n:.1f}%".replace(".", ",") if n else "-"
    ph = P.vir(f"{P.cauda(h, n, p0):.3f}")
    out.append(f"acertos {h} ({taxa}) · acaso {round(100 * p0)}% · p={ph}")
    conf = P.por_slot_conferido(d)
    hoje = agora.strftime("%Y-%m-%d")
    do_dia = sorted(k2 for k2 in conf if k2[0] == hoje)
    out.append(titulo("HOJE", larg))
    if not do_dia:
        out.append(c("Nenhum sorteio conferido ainda.", "2"))
    for dt, hr in do_dia:
        x = conf[(dt, hr)]
        g1 = x["act"].get("G1", [])
        saiu = P.bicho(g1[0]) if g1 else "-"
        a1 = sum(hh for _, hh in x["G1"])
        a5 = sum(hh for _, hh in x["G5"])
        cor = "32" if a1 else "2"
        out.append(f"{hr} {saiu.ljust(13)} " + c(f"G1 {a1}/{len(x['G1'])}", cor) + f" · G5 {a5}/{len(x['G5'])}")
    out.append(titulo("PLACAR AO VIVO (1º prêmio)", larg))
    base = {(m, p, t): (kk, nn, hh or 0) for m, p, t, kk, nn, hh in d["perf"]}
    for pred in P.preds_de(d):
        kk, nn, hh = base.get(("LIVE", pred, "G1"), (3, 0, 0))
        if not nn:
            continue
        ref = P.chance("G1", kk)
        ver, cls = P.veredito(hh, nn, ref)
        cor = {"good": "32", "bad": "31"}.get(cls, "2")
        out.append(f"{P.nome(pred)[:20].ljust(20)} {c(barra(hh / nn, 8), cor)} {100 * hh / nn:4.0f}% {c('(' + str(hh) + '/' + str(nn) + ')', '2')}")
    out.append(c(f"acaso = {round(100 * P.chance('G1', 3))}% · sinal real só com p<0,005 e n≥30", "2"))
    out.append(c("Teste, não homologado. Sorteios são independentes.", "2"))
    return "\n".join(out)


def opcao(args, flag, padrao=None):
    if flag not in args:
        return None
    i = args.index(flag)
    if i + 1 < len(args) and not args[i + 1].startswith("--"):
        return args[i + 1]
    return padrao


def main(argv):
    global COR
    raiz = os.path.dirname(AQUI)
    lab = opcao(argv, "--lab") or os.path.join(raiz, "data", "lab", "lab.db")
    store = opcao(argv, "--store") or os.path.join(raiz, "data", "store", "data.db")
    v = opcao(argv, "--vivo", "5")
    vivo = float(v) if v else None
    fixo = opcao(argv, "--agora")
    COR = ("--cor" in argv) or (sys.stdout.isatty() and "--sem-cor" not in argv)
    while True:
        if vivo:
            subprocess.run(["git", "-C", raiz, "pull", "-q", "--ff-only", "origin", "main"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        larg = max(30, min(60, get_terminal_size((44, 24)).columns))
        agora = datetime.strptime(fixo, "%Y-%m-%d %H:%M") if fixo else datetime.now()
        try:
            tela = desenhar(P.carregar(lab, store), agora, larg)
        except Exception as e:  # noqa: BLE001
            tela = f"Não consegui ler os dados: {e}"
        if vivo:
            print("\033[2J\033[H", end="")
        print(tela)
        if not vivo:
            return 0
        print(c(f"\nAtualiza a cada {vivo:g} min · Ctrl+C para sair", "2"))
        try:
            time.sleep(vivo * 60)
        except KeyboardInterrupt:
            return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
