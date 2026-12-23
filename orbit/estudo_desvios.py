"""Comparativo dos desvios do estudo legado com o laboratório posicional atual.

Somente leitura. O estudo antigo tinha G1 individual e um alvo consolidado dos cinco prêmios, agora identificado como TODOS. G5 é exclusivamente o quinto prêmio. Não compara métricas incompatíveis como se
fossem equivalentes e não transforma ausência de dado em zero.
"""
from __future__ import annotations

import html
import json
import math
import sqlite3

TARGETS = ("G1", "G2", "G3", "G4", "G5", "TODOS")
POSITION = {"G1": 1, "G2": 2, "G3": 3, "G4": 4, "G5": 5}

# Números transcritos do DOSSIE_PAINEL.md (material reconstruído do PDF).
# São referências do estudo anterior, não recálculo independente dos bancos.
LEGACY = {
    "G1": {"uniform_n": 116, "uniform_p": 0.66, "h1_n": 25, "h1_hits": 2,
           "h1_rate": 0.08, "chance": 0.12, "stability": "freq_all: 1 conjunto/28 slots; gap: 4; repeat_prev: 6; random: 28",
           "overlap": "freq_all × repeat_prev: 59%"},
    "TODOS": {"uniform_n": 580, "uniform_p": 0.27, "best_rate": 0.60,
              "best_p": 0.140, "overlap": "freq_all × freq_recent20: 49%"},
}


def _chi_square_p_uniform(counts):
    """Cauda qui-quadrado com 24 graus de liberdade (forma fechada, df par)."""
    n = sum(counts)
    if n <= 0:
        return None
    expected = n / 25
    x = sum((v - expected) ** 2 / expected for v in counts)
    z = x / 2
    # Q(12,z) = exp(-z) * sum(z**i/i!, i=0..11)
    term = 1.0
    total = 1.0
    for i in range(1, 12):
        term *= z / i
        total += term
    return min(1.0, max(0.0, math.exp(-z) * total))


def position_metrics(store, window=None):
    """Conta cada posição válida independentemente; sorteio parcial continua útil."""
    rows = store.execute(
        "SELECT draw_date,draw_time,position,MIN(grupo) grupo "
        "FROM v_clean_results GROUP BY draw_date,draw_time,position "
        "HAVING COUNT(DISTINCT milhar)=1 AND COUNT(DISTINCT grupo)=1 "
        "ORDER BY draw_date,draw_time,position"
    ).fetchall()
    valid = []
    for day, slot, pos, group in rows:
        try:
            pos, group = int(pos), int(group)
        except (TypeError, ValueError):
            continue
        if pos in range(1, 6) and group in range(1, 26):
            valid.append((str(day), str(slot), pos, group))
    if window is not None:
        keys = sorted({(r[0], r[1]) for r in valid})[-int(window):]
        keep = set(keys)
        valid = [r for r in valid if (r[0], r[1]) in keep]
    result = {}
    for target in TARGETS:
        selected = valid if target == "TODOS" else [r for r in valid if r[2] == POSITION[target]]
        counts = [0] * 25
        for _, _, _, group in selected:
            counts[group - 1] += 1
        n = len(selected)
        top = max(counts) if n else 0
        result[target] = {
            "n": n, "counts": counts, "top_count": top,
            "top_group": (counts.index(top) + 1) if n else None,
            "top_rate": top / n if n else None,
            "expected_rate": 1 / 25 if n else None,
            "top_delta_pp": (100 * (top / n - 1 / 25)) if n else None,
            "uniform_p": _chi_square_p_uniform(counts),
        }
    return result


def lab_metrics(lab):
    """Resumo por modo/alvo/estratégia; TODOS ajusta a chance à exposição real."""
    lab.row_factory = sqlite3.Row
    grouped = {}
    for r in lab.execute(
        "SELECT p.mode,p.target,p.predictor,o.hit,o.actual "
        "FROM preds p JOIN outcomes o ON o.pred_id=p.id "
        "ORDER BY p.mode,p.target,p.predictor,p.draw_date,p.draw_slot,p.id"
    ):
        target = r["target"]
        actual = json.loads(r["actual"])
        if not isinstance(actual, list):
            raise ValueError(f"resultado inválido em {target}/{r['predictor']}")
        exposure = len(actual) if target == "TODOS" else 5
        if target == "TODOS" and not 1 <= exposure <= 5:
            raise ValueError(f"exposição inválida em TODOS: {exposure}")
        p0 = 1 - (1 - 3/25) ** exposure if target == "TODOS" else 3/25
        key = (r["mode"], target, r["predictor"])
        grouped.setdefault(key, []).append((int(r["hit"]), p0))
    performance = []
    for (mode, target, predictor), observations in sorted(grouped.items()):
        n = len(observations)
        hits = sum(x[0] for x in observations)
        p0 = sum(x[1] for x in observations) / n
        performance.append({"mode": mode, "target": target, "predictor": predictor,
                            "n": n, "hits": hits, "rate": hits / n if n else None,
                            "chance": p0, "delta_pp": 100 * (hits / n - p0) if n else None})
    stability = []
    rows = lab.execute(
        "SELECT draw_date,draw_slot,predictor,target,picks FROM preds "
        "WHERE mode='LIVE' ORDER BY target,predictor,draw_date,draw_slot,id"
    ).fetchall()
    grouped = {}
    for r in rows:
        grouped.setdefault((r["target"], r["predictor"]), []).append(
            (r["draw_date"], r["draw_slot"], r["picks"])
        )
    for (target, predictor), seq in sorted(grouped.items()):
        unique = len({x[2] for x in seq})
        changes = sum(a[2] != b[2] for a, b in zip(seq, seq[1:]))
        stability.append({"target": target, "predictor": predictor,
                          "n": len(seq), "unique_sets": unique, "changes": changes})
    return performance, stability


def render(store, lab):
    E = html.escape
    metrics = position_metrics(store, window=107)
    performance, stability = lab_metrics(lab)
    rows = []
    for target in TARGETS:
        m = metrics[target]
        old = LEGACY.get(target)
        old_text = "Sem referência individual comparável"
        if target == "G1":
            old_text = f"p={old['uniform_p']:.2f} (n={old['uniform_n']}); H1 {old['h1_hits']}/{old['h1_n']} ({old['h1_rate']:.1%})"
        elif target == "TODOS":
            old_text = f"p={old['uniform_p']:.2f} (n={old['uniform_n']}); melhor taxa {old['best_rate']:.0%} (p={old['best_p']:.3f})"
        elif target == "G5":
            old_text = "G5 antigo era agregado; não comparar com o 5º prêmio individual"
        current = (f"n={m['n']}; grupo mais frequente {m['top_group']:02d} "
                   f"({m['top_count']}); desvio vs 4%: {m['top_delta_pp']:+.2f} p.p.; "
                   f"p uniformidade={m['uniform_p']:.3f}") if m["n"] else "Sem amostra válida"
        rows.append((target, old_text, current))
    def table(headers, data):
        head = "".join(f"<th>{E(x)}</th>" for x in headers)
        body = "".join("<tr>" + "".join(f"<td>{E(str(x))}</td>" for x in row) + "</tr>" for row in data)
        return "<div style='overflow-x:auto'><table><thead><tr>" + head + "</tr></thead><tbody>" + (body or "<tr><td colspan='3'>Sem dados</td></tr>") + "</tbody></table></div>"
    perf_rows = [(x["mode"], x["target"], x["predictor"], x["n"], x["hits"],
                  "-" if x["rate"] is None else f"{x['rate']:.1%}",
                  f"{x['chance']:.1%}", f"{x['delta_pp']:+.2f} p.p.") for x in performance]
    stab_rows = [(x["target"], x["predictor"], x["n"], x["unique_sets"], x["changes"]) for x in stability]
    return (
        "<section id='desvios-estudo'><details open><summary>Comparação dos desvios do estudo antigo com o novo</summary>"
        "<p>O estudo anterior é preservado como referência. O painel atual recalcula sobre a base limpa, "
        "com posições independentes e amostra móvel dos últimos até 107 horários com dados. "
        "O desvio de frequência é a diferença entre a participação do grupo mais frequente e a referência uniforme de 4%.</p>"
        + table(["Alvo novo", "Referência do estudo antigo", "Cálculo atual (janela até 107)"], rows)
        + "<p><b>Leitura importante:</b> o estudo antigo consolidava os cinco prêmios, universo agora identificado como TODOS. No painel atual, G5 é somente o quinto prêmio; "
        "por isso a comparação histórica de G5 foi transferida semanticamente para TODOS. G2, G3, G4 e o G5 individual "
        "não recebem números antigos inventados. P-valores de uniformidade são descritivos e não provam previsibilidade.</p>"
        "<h3>Desempenho das estratégias por posição</h3>"
        + table(["Modo", "Alvo", "Estratégia", "n", "Acertos", "Taxa", "Acaso", "Diferença"], perf_rows)
        + "<h3>Desvios de estabilidade das previsões ao vivo</h3>"
        + table(["Alvo", "Estratégia", "Previsões", "Conjuntos distintos", "Mudanças consecutivas"], stab_rows)
        + "<p>Dados parciais válidos entram na posição que foi coletada. Ausência ou ambiguidade não vira grupo 25. "
        "TODOS agrega somente as posições válidas disponíveis. Este comparativo é somente leitura.</p>"
        "</details></section>"
    )
