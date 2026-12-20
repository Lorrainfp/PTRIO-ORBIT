"""Encurta linha de coleta em Saude, insere evidencia das estrategias (com Acaso)
e palpites de hoje por estrategia.
V2   (rodada 0007): secao PALPITES DE HOJE (todas estrategias) + colunas Acaso / vs Acaso (so G1 k=3).
V2.1 (rodada 0009): usa chance() de runtime/ptrio_lab_core para TODAS as combinacoes (inclui G5).
"""
import json, os, re, sqlite3, sys, time
from datetime import datetime

sys.dont_write_bytecode = True
raiz = sys.argv[1] if len(sys.argv) > 1 else "."
html_path = os.path.join(raiz, "site", "index.html")
lab_path = os.path.join(raiz, "data", "lab", "lab.db")

_CHANCE_OK = False
try:
    sys.path.insert(0, os.path.join(raiz, "runtime"))
    from ptrio_lab_core import BICHOS, chance as _chance

    def nome_grupo(g):
        return f"{int(g):02d}-{BICHOS[int(g) - 1]}"

    _CHANCE_OK = True
except Exception:
    def nome_grupo(g):
        return f"{int(g):02d}"

    def _chance(t, k):
        return None


ORDEM = ("random_v1", "freq_all_v1", "freq_recent20_v1", "gap_v1", "repeat_prev_v1")
EST = {
    "random_v1": "aleatorio (controle)",
    "freq_all_v1": "frequencia geral",
    "freq_recent20_v1": "frequencia 20",
    "gap_v1": "atraso (gap)",
    "repeat_prev_v1": "repete anterior",
}
ACASO_DOC = {("G1", 3): 0.12, ("G5", 3): 0.4723}


def acaso_de(tgt, k):
    try:
        if _CHANCE_OK:
            v = _chance(tgt, int(k))
            if v is not None:
                return float(v)
    except Exception:
        pass
    return ACASO_DOC.get((tgt, int(k)))


def read_html():
    if not os.path.exists(html_path):
        return None
    return open(html_path, "r", encoding="utf-8", errors="replace").read()


def write_html(html):
    with open(html_path, "w", encoding="utf-8") as fh:
        fh.write(html)


def cleanup_paths(html):
    html = re.sub(r"(/[^\s<\"']*/)?(data/)?raw_in/COLETA_AUTOMATICA/?", "raw/coleta/", html)
    html = re.sub(r"COLETA_AUTOMATICA", "coleta_auto", html)
    return html


def build_evidencia():
    linhas = []
    if not os.path.exists(lab_path):
        return linhas
    try:
        con = sqlite3.connect(f"file:{lab_path}?mode=ro", uri=True)
        cols = [r[1] for r in con.execute("PRAGMA table_info(preds)").fetchall()]
        has_outcomes = con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='outcomes'"
        ).fetchone() is not None
        if {"mode", "predictor", "target", "k"}.issubset(set(cols)) and has_outcomes:
            rows = con.execute(
                """
                SELECT p.mode, p.predictor, p.target, p.k,
                       COUNT(o.pred_id) AS n_avaliados,
                       COALESCE(SUM(o.hit), 0) AS acertos
                FROM preds p
                LEFT JOIN outcomes o ON o.pred_id = p.id
                GROUP BY p.mode, p.predictor, p.target, p.k
                ORDER BY p.mode, p.predictor, p.target, p.k
                """
            ).fetchall()
            for mode, pred, tgt, k, n_av, hits in rows:
                taxa = (hits / n_av * 100) if n_av else None
                acaso = acaso_de(tgt, k)
                acaso_str = f"{acaso * 100:.1f}%" if acaso is not None else "—"
                delta_str = "—"
                if acaso is not None and taxa is not None:
                    delta = taxa - acaso * 100
                    delta_str = f"{delta:+.1f} p.p."
                taxa_str = f"{taxa:.1f}%" if taxa is not None else "—"
                linhas.append(
                    (str(mode), str(pred), str(tgt), str(k),
                     int(n_av), int(hits), taxa_str, acaso_str, delta_str)
                )
        con.close()
    except Exception:
        pass
    return linhas


def build_palpites_hoje():
    if not os.path.exists(lab_path):
        return ""
    try:
        hoje = datetime.now().strftime("%Y-%m-%d")
        con = sqlite3.connect(f"file:{lab_path}?mode=ro", uri=True)
        cols = [r[1] for r in con.execute("PRAGMA table_info(preds)").fetchall()]
        need = {"draw_date", "draw_slot", "predictor", "target", "picks", "created_at", "mode"}
        if not need.issubset(set(cols)):
            con.close()
            return ""
        rows = con.execute(
            """
            SELECT draw_date, draw_slot, predictor, target, picks, created_at, id
            FROM preds
            WHERE mode='LIVE' AND draw_date = ?
            ORDER BY draw_slot, predictor, target, id
            """,
            (hoje,),
        ).fetchall()
        con.close()
    except Exception:
        return ""
    if not rows:
        return ""

    latest = {}
    for d, s, pr, tg, pk, ca, pid in rows:
        key = (s, pr, tg)
        if key not in latest or pid > latest[key][1]:
            latest[key] = (pk, pid, ca)

    by_slot = {}
    for (s, pr, tg), (pk, pid, ca) in latest.items():
        by_slot.setdefault(s, {}).setdefault(pr, {})[tg] = (pk, ca)

    parts = ['<section id="palpites-hoje-todos">']
    parts.append("<h2>Palpites de Hoje - Todas as Estrategias</h2>")
    parts.append("<p><em>Cada estrategia, um palpite por horario. G1 = grupos; G5 = milhares.</em></p>")

    for slot in sorted(by_slot.keys()):
        parts.append(f"<h3>Horario: {slot}</h3>")
        parts.append('<table border="1" cellpadding="6" cellspacing="0">')
        parts.append(
            "<thead><tr><th>Estrategia</th><th>Alvo</th><th>Palpites</th><th>Gerado em</th></tr></thead>"
        )
        parts.append("<tbody>")
        for pr in ORDEM:
            if pr not in by_slot[slot]:
                continue
            for tg in ("G1", "G5"):
                if tg not in by_slot[slot][pr]:
                    continue
                pk, ca = by_slot[slot][pr][tg]
                try:
                    picks = json.loads(pk) if isinstance(pk, str) else pk
                except Exception:
                    picks = []
                if not isinstance(picks, list):
                    picks = []
                if tg == "G1":
                    try:
                        formatted = " ".join(nome_grupo(g) for g in picks)
                    except Exception:
                        formatted = " ".join(str(g) for g in picks)
                else:
                    formatted = " ".join(f"{int(p):02d}" for p in picks)
                try:
                    hora = time.strftime("%H:%M", time.localtime(int(ca)))
                except Exception:
                    hora = "?"
                parts.append(
                    f"<tr><td>{EST.get(pr, pr)}</td><td>{tg}</td>"
                    f"<td>{formatted}</td><td>{hora}</td></tr>"
                )
        parts.append("</tbody></table>")
    parts.append("</section>")
    return "\n".join(parts)


def main():
    html = read_html()
    if html is None:
        return
    html = cleanup_paths(html)

    if 'id="palpites-hoje-todos"' not in html:
        bloco_hoje = build_palpites_hoje()
        if bloco_hoje:
            if "</body>" in html:
                html = html.replace("</body>", "\n" + bloco_hoje + "\n</body>", 1)
            else:
                html += bloco_hoje

    linhas = build_evidencia()
    if linhas and 'id="evidencia-estrategias"' not in html:
        trs = "\n".join(
            f"<tr><td>{m}</td><td>{pr}</td><td>{tg}</td><td>{kv}</td>"
            f"<td>{nv}</td><td>{hv}</td><td>{tx}</td><td>{ac}</td><td>{dl}</td></tr>"
            for m, pr, tg, kv, nv, hv, tx, ac, dl in linhas
        )
        bloco = (
            '\n<section id="evidencia-estrategias">\n'
            "<h2>Evidencia das Estrategias (Ao Vivo e Backtest)</h2>\n"
            "<p><em>Acaso por combinacao (alvo, k): G1 = k/25; G5 = 1-(1-k/25)^5. "
            "Ex.: G1 k=3 = 12,0%; G5 k=3 = 47,2%.</em></p>\n"
            '<table border="1" cellpadding="6" cellspacing="0">\n'
            "<thead><tr><th>Modo</th><th>Estrategia</th><th>Alvo</th><th>k</th>"
            "<th>Avaliados</th><th>Acertos</th><th>Taxa</th><th>Acaso</th><th>vs Acaso</th></tr></thead>\n"
            f"<tbody>\n{trs}\n</tbody>\n</table>\n</section>\n"
        )
        if "</body>" in html:
            html = html.replace("</body>", bloco + "</body>", 1)
        else:
            html += bloco

    write_html(html)
    print("Painel atualizado (evidencia:", len(linhas), "linhas + palpites hoje; chance_ok=", _CHANCE_OK, ")")


if __name__ == "__main__":
    main()
