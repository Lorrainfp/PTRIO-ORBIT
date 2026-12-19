"""Encurta linha de coleta em Saude e insere tabela de evidencia de estrategias no HTML."""
import os, re, sqlite3, sys

sys.dont_write_bytecode = True
raiz = sys.argv[1] if len(sys.argv) > 1 else "."
html_path = os.path.join(raiz, "site", "index.html")
lab_path = os.path.join(raiz, "data", "lab", "lab.db")

if not os.path.exists(html_path):
    sys.exit(0)

html = open(html_path, "r", encoding="utf-8", errors="replace").read()

# Encurta caminhos longos de COLETA_AUTOMATICA / raw_in na secao Saude
html = re.sub(r"(/[^\s<\"']*/)?(data/)?raw_in/COLETA_AUTOMATICA/?", "raw/coleta/", html)
html = re.sub(r"COLETA_AUTOMATICA", "coleta_auto", html)

# Monta tabela de evidencia a partir de lab.db se existir
linhas_ev = []
if os.path.exists(lab_path):
    try:
        con = sqlite3.connect(f"file:{lab_path}?mode=ro", uri=True)
        cols = [r[1] for r in con.execute("PRAGMA table_info(preds)").fetchall()]
        has_outcomes = con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='outcomes'").fetchone() is not None
        if {"mode", "predictor", "target", "k"}.issubset(set(cols)) and has_outcomes:
            rows = con.execute("""
                SELECT p.mode, p.predictor, p.target, p.k,
                       COUNT(o.pred_id) AS n_avaliados,
                       COALESCE(SUM(o.hit), 0) AS acertos
                FROM preds p
                LEFT JOIN outcomes o ON o.pred_id = p.id
                GROUP BY p.mode, p.predictor, p.target, p.k
                ORDER BY p.mode, p.predictor, p.target, p.k
            """).fetchall()
            for mode, pred, tgt, k, n_av, hits in rows:
                taxa = f"{(hits / n_av * 100):.1f}%" if n_av else "—"
                linhas_ev.append((str(mode), str(pred), str(tgt), str(k), int(n_av), int(hits), taxa))
        con.close()
    except Exception:
        linhas_ev = []

if linhas_ev:
    trs = "\n".join(
        f"<tr><td>{m}</td><td>{pr}</td><td>{tg}</td><td>{kv}</td><td>{nv}</td><td>{hv}</td><td>{tx}</td></tr>"
        for m, pr, tg, kv, nv, hv, tx in linhas_ev
    )
    bloco = (
        '\n<section id="evidencia-estrategias">\n'
        "<h2>Evidencia das Estrategias (Ao Vivo e Backtest)</h2>\n"
        '<table border="1" cellpadding="6" cellspacing="0">\n'
        "<thead><tr><th>Modo</th><th>Estrategia</th><th>Alvo</th><th>k</th><th>Avaliados</th><th>Acertos</th><th>Taxa</th></tr></thead>\n"
        f"<tbody>\n{trs}\n</tbody>\n</table>\n</section>\n"
    )
    if "id=\"evidencia-estrategias\"" not in html:
        if "</body>" in html:
            html = html.replace("</body>", bloco + "</body>", 1)
        else:
            html += bloco

with open(html_path, "w", encoding="utf-8") as fh:
    fh.write(html)
print("Painel atualizado:", len(linhas_ev), "linhas de evidencia")
