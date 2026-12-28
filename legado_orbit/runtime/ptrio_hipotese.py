"""Pre-registro e avaliacao da hipotese confirmatoria H1. O registro entra na cadeia append-only do livro-razao.
Uso: ptrio_hipotese.py LAB_RUNTIME LAB_ROOT registrar|avaliar"""
import json, sqlite3, sys
sys.dont_write_bytecode = True
lab_rt, lab_root, cmd = sys.argv[1:4]
sys.path.insert(0, lab_rt)
from ptrio_lab import Lab
from ptrio_lab_core import binom_sf, chance

H1 = {"id": "H1", "alvo": "G1", "estrategia": "gap_v1", "k": 3, "alfa": 0.05, "n_minimo": 250,
      "teste": "binomial exato unilateral: taxa de acerto ao vivo > acaso (12%)",
      "regra": "so conta previsao LIVE criada DEPOIS deste registro; decidir somente com n>=250 pontuadas, sem parar antes por resultado bonito",
      "origem": "gerada olhando o backtest de 62 sorteios (gap_v1/G1 21,0%, p=0,031 sem correcao, melhor de 10 testes): efeito provavelmente superestimado",
      "demais": "todas as outras estrategias/alvos seguem exploratorios (limiar corrigido p<0,005)"}
lab = Lab(lab_root)
if cmd == "registrar":
    with lab._tx() as con:
        if con.execute("SELECT 1 FROM lab_log WHERE event='HIPOTESE'").fetchone():
            print("H1 ja estava registrada (nada alterado).")
            sys.exit(0)
        lab._log(con, "HIPOTESE", json.dumps(H1, sort_keys=True))
    print("H1 registrada no livro-razao (cadeia SHA-256):", H1["estrategia"], H1["alvo"], "k=%d" % H1["k"], "n_minimo=%d" % H1["n_minimo"])
else:
    con = sqlite3.connect(f"file:{lab.db}?mode=ro", uri=True)
    r = con.execute("SELECT event_time FROM lab_log WHERE event='HIPOTESE' ORDER BY id LIMIT 1").fetchone()
    if not r:
        print("H1: ainda nao registrada.")
        sys.exit(0)
    q = ("SELECT COUNT(*), COALESCE(SUM(o.hit),0) FROM preds p JOIN outcomes o ON o.pred_id=p.id WHERE p.mode='LIVE' "
         "AND p.predictor=? AND p.target=? AND p.k=? AND p.created_at>?")
    n, h = con.execute(q, (H1["estrategia"], H1["alvo"], H1["k"], r[0])).fetchone()
    pend = con.execute("SELECT COUNT(*) FROM preds p LEFT JOIN outcomes o ON o.pred_id=p.id WHERE p.mode='LIVE' AND p.predictor=? "
                       "AND p.target=? AND p.k=? AND p.created_at>? AND o.pred_id IS NULL",
                       (H1["estrategia"], H1["alvo"], H1["k"], r[0])).fetchone()[0]
    p0 = chance(H1["alvo"], H1["k"])
    pv = binom_sf(h, n, p0) if n else 1.0
    if n < H1["n_minimo"]:
        st = f"EM ANDAMENTO (nao decidir antes de n={H1['n_minimo']}; faltam {H1['n_minimo'] - n})"
    else:
        st = "CONFIRMADA (um unico teste, alfa 0,05)" if pv < H1["alfa"] else "NAO CONFIRMADA"
    print(f"H1 ({H1['estrategia']}, {H1['alvo']}, k={H1['k']}): n={n} pontuadas (+{pend} aguardando) | acertos={h} "
          f"({100 * h / n if n else 0:.1f}%) | acaso {100 * p0:.1f}% | p={pv:.3f} | {st}")
