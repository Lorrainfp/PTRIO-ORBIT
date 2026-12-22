"""Renderer do calendário de cobertura histórica dentro do painel institucional."""
import html
import json
from pathlib import Path


def _e(value):
    return html.escape("" if value is None else str(value), quote=True)


def _pill(state):
    labels = {
        "COMPLETE_5_PRIZES": ("Completo · 5/5", "ok"),
        "INCOMPLETE_OR_CONFLICT": ("Incompleto/conflito", "warn"),
        "MISSING_DRAW": ("Sorteio sem dados", "bad"),
        "UNEXPECTED_OBSERVED": ("Observado fora da referência", "warn"),
        "NO_DRAW_IN_REFERENCE": ("Sem extração na referência", "muted"),
        "UNVERIFIED_REFERENCE": ("Referência não verificada", "muted"),
        "OBSERVED_REFERENCE_UNVERIFIED": ("Observado · referência indisponível", "warn"),
        "HAS_UNEXPECTED_OBSERVATION": ("Observação fora da grade", "warn"),
        "UNEXPECTED_OBSERVATION_ON_NO_DRAW_DAY": ("Observado em dia sem extração na referência", "warn"),
        "COVERED": ("Cobertura completa", "ok"),
        "HAS_COVERAGE_GAP": ("Falha de cobertura", "bad"),
    }
    label, cls = labels.get(state, (state, "muted"))
    return f'<span class="cal-pill {cls}">{_e(label)}</span>'


def render(root):
    path = Path(root) / "site" / "calendario_historico.json"
    if not path.is_file():
        return (
            '<section id="calendario-historico"><h2>Calendário histórico · cobertura dos cinco prêmios</h2>'
            '<p class="n">Auditoria ainda não executada nesta instalação. '
            'Execute <code>python3 orbit/calendario_historico.py --root .</code> e gere novamente o painel. '
            'O calendário compara a referência mensal externa com as posições 1º a 5º do banco local.</p></section>'
        )
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return '<section id="calendario-historico"><h2>Calendário histórico</h2><p>Relatório inválido; gere novamente a auditoria.</p></section>'

    summary = report.get("summary", {})
    group = report.get("group_zero_summary", {})
    cards = [
        ("Período", f'{report.get("range", {}).get("start", "?")} a {report.get("range", {}).get("end", "?")}'),
        ("Sorteios esperados", summary.get("expected_draws", 0)),
        ("Com 5 prêmios", summary.get("complete_draws", 0)),
        ("Sorteios ausentes", summary.get("missing_draws", 0)),
        ("Incompletos/conflitantes", summary.get("incomplete_draws", 0)),
        ("Posições duplicadas", summary.get("duplicate_positions", 0)),
        ("Posições fora de 1º a 5º", summary.get("extra_positions", 0)),
        ("Dias sem extração na referência", summary.get("no_draw_reference_days", 0)),
        ("Dias sem referência validada", summary.get("unverified_days", 0)),
        ("Feriados nacionais", summary.get("national_holiday_days", 0)),
        ("Pontos facultativos federais 2026", summary.get("federal_point_facultative_days_2026", 0)),
        ("Linhas relacionadas a grupo zero", group.get("total_findings", 0)),
        ("Grupo 0 informado", group.get("informed_zero_total", 0)),
        ("Grupo 0 armazenado", group.get("stored_zero_total", 0)),
        ("Placeholder candidato 0000-0", group.get("placeholder_0000", 0)),
        ("Grupo 0 com milhar válida", group.get("informed_zero_with_valid_milhar", 0)),
        ("Divergências confirmadas", group.get("confirmed_group_mismatch", 0)),
        ("Milhar divergente da referência", group.get("source_milhar_mismatch", 0)),
        ("Referência com grupo incoerente", group.get("reference_source_inconsistent", 0)),
        ("Referência diária não verificada", group.get("reference_unverified", 0)),
        ("0000 sem referência diária", group.get("ambiguous_0000_group_zero", 0)),
    ]
    out = [
        '<section id="calendario-historico"><h2>Calendário histórico · cobertura dos cinco prêmios</h2>',
        '<p class="n">Cada horário esperado é conferido separadamente. Um sorteio só é completo quando há '
        'exatamente as posições 1º, 2º, 3º, 4º e 5º com milhar/grupo coerentes. Dias sem extração na referência '
        'não são contados como falha. Feriados e pontos facultativos são apenas classificações legais: não bloqueiam horários nem provam ausência de apuração.</p>',
        '<div class="cal-kpis">',
    ]
    for label, value in cards:
        out.append(f'<div><small>{_e(label)}</small><b>{_e(value)}</b></div>')
    out.append('</div>')
    if report.get("warnings"):
        out.append('<details class="cal-warning"><summary>Meses sem consulta concluída</summary><ul>')
        out.extend(f'<li>{_e(x)}</li>' for x in report["warnings"])
        out.append('</ul></details>')

    out.append('<h3>Calendário diário</h3><div class="cal-scroll"><table class="cal-table"><thead><tr>'
               '<th>Data</th><th>Estado do dia</th><th>Horários e posições</th></tr></thead><tbody>')
    for day in report.get("days", []):
        slot_html = []
        for slot in day.get("slots", []):
            positions = slot.get("present_positions", [])
            missing = slot.get("missing_positions", [])
            invalid = slot.get("invalid_positions", [])
            detail = f'presentes {",".join(map(str, positions)) or "—"}'
            if missing:
                detail += f' · faltam {",".join(map(str, missing))}'
            if invalid:
                detail += f' · inválidas {",".join(map(str, invalid))}'
            duplicates = slot.get("duplicate_positions", [])
            if duplicates:
                detail += f' · duplicadas {",".join(map(str, duplicates))}'
            extras = slot.get("extra_positions", [])
            if extras:
                detail += f' · fora de 1º a 5º {",".join(map(str, extras))}'
            slot_html.append(
                f'<div class="cal-slot"><b>{_e(slot.get("time"))}</b> '
                f'{_pill(slot.get("state"))}<small>{_e(detail)}</small></div>'
            )
        if not slot_html:
            slot_html.append('<span class="n">Nenhuma apuração própria indicada pela referência.</span>')
        holiday = day.get("holiday", {})
        holiday_labels = " · ".join(holiday.get("labels", []))
        date_html = _e(day.get("date"))
        if holiday_labels:
            date_html += f'<small>{_e(holiday_labels)}</small>'
        out.append(
            f'<tr><td>{date_html}</td><td>{_pill(day.get("state"))}</td>'
            f'<td>{"".join(slot_html)}</td></tr>'
        )
    out.append('</tbody></table></div>')

    findings = report.get("group_zero_findings", [])
    out.append('<h3>Investigação das linhas com grupo zero/inválido</h3>')
    out.append('<p><a href="calendario_historico.csv" download>Baixar calendário CSV</a> · <a href="calendario_grupo_zero.csv" download>Baixar CSV forense de grupo zero</a></p>')
    out.append('<p class="n">A milhar 0000 é válida e pertence ao grupo 25. Um registro 0000 com grupo 0 não é chamado de placeholder automaticamente: ele é cruzado com a página diária, prêmio a prêmio. Só fica como placeholder candidato quando a página não publica resultado naquela posição; se a página confirmar 0000/grupo 25, o grupo 0 é divergência.</p>')
    if findings:
        out.append('<div class="cal-scroll"><table class="cal-table"><thead><tr>'
                   '<th>Classificação</th><th>Data/hora</th><th>Posição</th><th>Milhar</th>'
                   '<th>Informado</th><th>Derivado</th><th>Referência diária</th><th>Estado cruzado</th><th>Fonte/arquivo</th><th>Motivo</th>'
                   '</tr></thead><tbody>')
        for item in findings:
            out.append('<tr>' + ''.join([
                f'<td>{_e(item.get("classification"))}</td>',
                f'<td>{_e(item.get("date"))} {_e(item.get("time"))}</td>',
                f'<td>{_e(item.get("position"))}</td>',
                f'<td>{_e(item.get("milhar"))}</td>',
                f'<td>{_e(item.get("informed_group"))}</td>',
                f'<td>{_e(item.get("derived_group"))}</td>',
                f'<td>{_e(item.get("reference_milhar"))} / {_e(item.get("reference_group"))}</td>',
                f'<td>{_e(item.get("reference_state"))}</td>',
                f'<td>{_e(item.get("source"))}<small>{_e(item.get("original_file"))}</small></td>',
                f'<td>{_e(item.get("reason", ""))}<details><summary>linha bruta</summary><code>{_e(item.get("raw_row", ""))}</code></details></td>',
            ]) + '</tr>')
        out.append('</tbody></table></div>')
    else:
        out.append('<p class="n">Nenhuma linha armazenada/rejeitada com grupo zero ou fora de 01–25 foi encontrada.</p>')

    out.append('<details><summary>Critérios e fontes da auditoria</summary><ul>')
    out.append(f'<li>Referência mensal: {_e(report.get("reference"))}</li>')
    monthly = report.get("sources", [])
    out.append(f'<li>Páginas mensais: {len(monthly)} · caches antigos: {sum(bool(x.get("stale")) for x in monthly)}</li>')
    for source in report.get("group_zero_reference_sources", []):
        state = "CACHE ANTIGO" if source.get("stale") else ("ATUALIZADA" if source.get("fetched") else "CACHE VÁLIDO")
        out.append(f'<li>Página diária {_e(source.get("date"))}: <a href="{_e(source.get("url"))}" target="_blank" rel="noopener">abrir referência</a> · {state} · SHA-256 {_e(source.get("sha256"))}</li>')
    for method in report.get("method", []):
        out.append(f'<li>{_e(method)}</li>')
    out.append('</ul></details>')
    out.append(f'<p class="n">Relatório gerado em {_e(report.get("generated_at"))}. '
               'A auditoria é somente leitura e não corrige, apaga ou preenche resultados automaticamente.</p>')
    out.append('</section>')
    out.append("""<style>
#calendario-historico{margin:24px 0;padding:16px;border:1px solid var(--line);border-radius:14px;background:var(--surface)}
#calendario-historico .cal-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:8px;margin:12px 0}
#calendario-historico .cal-kpis>div{padding:10px;border:1px solid var(--line);border-radius:9px;background:var(--surface-2)}
#calendario-historico .cal-kpis small,#calendario-historico .cal-slot small{display:block;color:var(--muted);font-size:11px}
#calendario-historico .cal-kpis b{display:block;margin-top:4px}
#calendario-historico .cal-scroll{overflow:auto;max-width:100%}
#calendario-historico .cal-table{border-collapse:collapse;width:100%;font-size:12px}
#calendario-historico .cal-table th,#calendario-historico .cal-table td{padding:8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
#calendario-historico .cal-slot{display:inline-block;min-width:185px;margin:2px;padding:6px;border:1px solid var(--line);border-radius:8px}
#calendario-historico .cal-pill{display:inline-block;padding:2px 6px;border-radius:6px;font-size:10px;font-weight:700}
#calendario-historico .cal-pill.ok{background:#dcfce7;color:#166534}
#calendario-historico .cal-pill.warn{background:#fef3c7;color:#92400e}
#calendario-historico .cal-pill.bad{background:#fee2e2;color:#991b1b}
#calendario-historico .cal-pill.muted{background:var(--surface-2);color:var(--muted)}
#calendario-historico .cal-warning{padding:8px;border:1px solid #d97706;border-radius:8px}
</style>""")
    return "".join(out)
