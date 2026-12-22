"""Painel de status do replay cego; lê apenas previsões congeladas e revelações já abertas."""
import html
import sqlite3
from pathlib import Path

TARGETS = ("G1", "G2", "G3", "G4", "G5", "X5")
LABELS = {
    "G1": "1º prêmio", "G2": "2º prêmio", "G3": "3º prêmio",
    "G4": "4º prêmio", "G5": "5º prêmio", "X5": "1º ao 5º · GLOBAL",
}


def _e(value):
    return html.escape("" if value is None else str(value), quote=True)


def _ro(path):
    return sqlite3.connect(f"file:{Path(path).resolve()}?mode=ro", uri=True)


def render(root):
    base = Path(root) / "reports" / "replay_cego"
    ledger_path = base / "replay_cego_ledger.db"
    reveals_path = base / "replay_cego_reveals.db"
    out = [
        '<section id="replay-cego"><h2>Replay histórico cego · G1–G5 e GLOBAL/X5</h2>',
        '<p class="n">Esta área mostra somente previsões congeladas e resultados já revelados. O painel não abre nem consulta o vault de resultados futuros.</p>',
    ]
    if not ledger_path.is_file() or not reveals_path.is_file():
        out.append(
            '<p class="replay-state">Ainda não preparado nesta instalação. Os bancos derivados ficam em '
            '<code>reports/replay_cego/</code>, separados do banco oficial.</p>'
            '<p class="n">Execute <code>python3 orbit/replay_cego.py prepare --store data/store/data.db '
            '--vault reports/replay_cego/replay_cego_vault.db '
            '--ledger reports/replay_cego/replay_cego_ledger.db '
            '--reveals reports/replay_cego/replay_cego_reveals.db</code> '
            'e depois congele/revele um evento por vez conforme <code>docs/REPLAY_CEGO.md</code>.</p>'
        )
        out.append("</section>")
        return "".join(out)

    ledger = reveals = None
    try:
        ledger, reveals = _ro(ledger_path), _ro(reveals_path)
        events = ledger.execute(
            "SELECT event_seq,MIN(draw_date),MIN(draw_time),COUNT(*) "
            "FROM blind_predictions GROUP BY event_seq ORDER BY event_seq DESC"
        ).fetchall()
        prediction_counts = {
            (int(seq), target): int(count)
            for seq, target, count in ledger.execute(
                "SELECT event_seq,target,COUNT(*) FROM blind_predictions GROUP BY event_seq,target"
            )
        }
        reveal_rows = {
            (int(seq), target): (int(count), actual, int(hits))
            for seq, target, count, actual, hits in reveals.execute(
                "SELECT event_seq,target,COUNT(*),MIN(actual),SUM(hit) "
                "FROM blind_reveals GROUP BY event_seq,target"
            )
        }
        total_predictions = sum(x[3] for x in events)
        total_reveals = reveals.execute("SELECT COUNT(*) FROM blind_reveals").fetchone()[0]
        complete_events = sum(
            all(reveal_rows.get((int(seq), target), (0, None, 0))[0] == 5 for target in TARGETS)
            for seq, _, _, _ in events
        )
        out.append('<div class="replay-kpis">')
        for label, value in (
            ("Eventos congelados", len(events)),
            ("Previsões congeladas", total_predictions),
            ("Resultados revelados", total_reveals),
            ("Eventos totalmente revelados", complete_events),
        ):
            out.append(f'<div><small>{_e(label)}</small><b>{_e(value)}</b></div>')
        out.append("</div>")
        out.append('<div class="replay-scroll"><table><thead><tr><th>Evento</th><th>Alvo</th><th>Previsões</th><th>Revelação</th><th>Resultado aberto</th><th>Acertos</th></tr></thead><tbody>')
        for seq, day, slot, _count in events:
            for target in TARGETS:
                pred_count = prediction_counts.get((int(seq), target), 0)
                reveal_count, actual, hits = reveal_rows.get((int(seq), target), (0, None, 0))
                if reveal_count == 5:
                    status = "REVELADO"
                    actual_text = actual
                    hit_text = f"{hits}/5"
                else:
                    status = f"OCULTO · {reveal_count}/5"
                    actual_text = "—"
                    hit_text = "—"
                out.append(
                    f'<tr><td>{_e(day)} {_e(slot)} · #{_e(seq)}</td>'
                    f'<td>{_e(LABELS[target])}</td><td>{pred_count}/5</td>'
                    f'<td>{_e(status)}</td><td>{_e(actual_text)}</td><td>{_e(hit_text)}</td></tr>'
                )
        out.append("</tbody></table></div>")
        out.append(
            '<p class="n">A próxima revelação abre somente o próximo alvo pendente na ordem '
            '1º, 2º, 3º, 4º, 5º e GLOBAL/X5. O próximo evento fica bloqueado até a abertura completa do anterior.</p>'
        )
    except (sqlite3.Error, OSError, ValueError) as exc:
        out.append(f'<p class="replay-error">Não foi possível ler os ledgers em modo somente leitura: {_e(exc)}</p>')
    finally:
        if ledger is not None:
            ledger.close()
        if reveals is not None:
            reveals.close()
    out.append("""<style>
#replay-cego{margin:24px 0;padding:16px;border:1px solid var(--line);border-radius:14px;background:var(--surface)}
#replay-cego .replay-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:8px;margin:12px 0}
#replay-cego .replay-kpis>div{padding:10px;border:1px solid var(--line);border-radius:9px;background:var(--surface-2)}
#replay-cego small{display:block;color:var(--muted);font-size:11px}
#replay-cego b{display:block;margin-top:4px}
#replay-cego .replay-scroll{overflow:auto;max-width:100%}
#replay-cego table{border-collapse:collapse;width:100%;font-size:12px}
#replay-cego th,#replay-cego td{padding:8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
#replay-cego .replay-state,#replay-cego .replay-error{padding:10px;border:1px solid var(--line);border-radius:8px}
</style>""")
    out.append("</section>")
    return "".join(out)
