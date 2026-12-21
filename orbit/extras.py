"""PT-RIO ORBIT 1.1 - resumo para o Telegram, fragmento do painel e log de execucoes (bancos so para leitura).
Uso: extras.py resumo LAB STORE ESTADO NOVO RUNS HOJE AGORA | runlog RUNS MODO RC SEG"""
import html, json, math, os, sqlite3, sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runtime"))
from ptrio_lab_core import BICHOS, binom_sf, chance
ORDEM = ("random_v1", "freq_all_v1", "freq_recent20_v1", "gap_v1", "repeat_prev_v1")
EST = {"random_v1": "aleatorio (controle)", "freq_all_v1": "frequencia geral", "freq_recent20_v1": "frequencia 20",
       "gap_v1": "atraso (gap)", "repeat_prev_v1": "repete anterior"}


def ro(p):
    return sqlite3.connect(f"file:{p}?mode=ro", uri=True)


def nome(g):
    return f"{g:02d}-{BICHOS[g - 1]}"


def grupo(m):
    d = int(m[-2:])
    return 25 if d == 0 else (d - 1) // 4 + 1


def hhmm(ts):
    return time.strftime("%H:%M", time.localtime(ts))


def dm(d):
    return f"{d[8:10]}/{d[5:7]}"


def nums(pk):
    return " ".join(f"{q:02d}" for q in pk)


def ler(p):
    try:
        with open(p) as f:
            return json.load(f)
    except Exception:
        return {}


def runs_de(p):
    r = []
    try:
        for ln in open(p):
            try:
                r.append(json.loads(ln))
            except Exception:
                pass
    except FileNotFoundError:
        pass
    return r


def sec_palpites(lab, ptr):
    g = {}
    q = "SELECT draw_date,draw_slot,predictor,target,picks,created_at FROM preds WHERE mode='LIVE' AND id>? ORDER BY draw_date,draw_slot,id"
    for d, s, pr, tg, pk, ca in lab.execute(q, (ptr,)):
        g.setdefault((d, s), {"ca": ca, "p": {}})["p"].setdefault(pr, {})[tg] = json.loads(pk)
    out = []
    for (d, s), v in g.items():
        L = [f"PALPITES para {dm(d)} {s} (gerados as {hhmm(v['ca'])})"]
        for pr in ORDEM:
            x = v["p"].get(pr)
            if x:
                g1 = " ".join(nome(i) for i in x.get("G1", []))
                L.append(f"  {EST[pr]}: G1 {g1} | TODOS (legado) {nums(x.get('G5', []))}")
        out.append("\n".join(L))
    return out


def sec_resultados(lab, st, ptr):
    g = {}
    q = ("SELECT p.draw_date,p.draw_slot,p.predictor,p.target,o.hit FROM outcomes o JOIN preds p ON p.id=o.pred_id "
         "WHERE o.rowid>? AND p.mode='LIVE' ORDER BY p.draw_date,p.draw_slot")
    for d, s, pr, tg, h in lab.execute(q, (ptr,)):
        g.setdefault((d, s), {}).setdefault(tg, []).append(pr) if h else g.setdefault((d, s), {}).setdefault(tg, [])
    out = []
    for (d, s), v in g.items():
        r = st.execute("SELECT milhar FROM v_clean_results WHERE draw_date=? AND draw_time=? AND position=1 ORDER BY id LIMIT 1", (d, s)).fetchone()
        L = [f"RESULTADO {dm(d)} {s}: " + (f"1o premio {r[0]} ({nome(grupo(r[0]))})" if r else "conferido")]
        for tg in ("G1", "G5"):
            if tg in v:
                L.append(f"  {'TODOS (legado)' if tg == 'G5' else tg} acertou: " + (", ".join(EST.get(p, p) for p in ORDEM if p in v[tg]) or "ninguem"))
        out.append("\n".join(L))
    return out


def minutos(runs_p):
    mes = time.strftime("%Y-%m")
    return sum(math.ceil((r.get("seg", 0) + 15) / 60) for r in runs_de(runs_p) if time.strftime("%Y-%m", time.localtime(r["ts"])) == mes)


def resumo(lab_db, store_db, est_p, novo_p, runs_p, hoje, agora):
    lab, st = ro(lab_db), ro(store_db)
    est = ler(est_p)
    novo, hora, sec = dict(est), int(agora[:2]), []
    novo["pred_id"] = lab.execute("SELECT COALESCE(MAX(id),0) FROM preds WHERE mode='LIVE'").fetchone()[0]
    novo["out_rowid"] = lab.execute("SELECT COALESCE(MAX(rowid),0) FROM outcomes").fetchone()[0]
    rr = runs_de(runs_p)
    if rr and 7 <= hora <= 23:
        gap = (time.time() - rr[-1]["ts"]) / 60
        if gap >= 100:
            sec.append(f"ATENCAO: o GitHub ficou {gap / 60:.1f} h sem executar a agenda (ultima execucao as {hhmm(rr[-1]['ts'])}). Retomou agora.")
    mins = minutos(runs_p)
    if mins >= 1500 and est.get("aviso_cota") != hoje:
        sec.append(f"ATENCAO: uso estimado do GitHub Actions neste mes: {mins} de 2000 min.")
        novo["aviso_cota"] = hoje
    if "pred_id" in est:
        sec += sec_palpites(lab, est["pred_id"]) + sec_resultados(lab, st, est.get("out_rowid", 0))
    with open(novo_p, "w") as f:
        json.dump(novo, f)
    print(("PT-RIO | " + agora + "\n" + "\n\n".join(sec))[:3800] if sec else "")


def runlog(p, modo, rc, seg):
    with open(p, "a") as f:
        f.write(json.dumps({"ts": int(time.time()), "modo": modo, "rc": int(rc), "seg": int(seg)}) + "\n")


if __name__ == "__main__":
    c, a = (sys.argv[1] if len(sys.argv) > 1 else ""), sys.argv[2:]
    if c == "resumo":
        resumo(*a)
    elif c == "runlog":
        runlog(*a)
    else:
        sys.exit(2)
