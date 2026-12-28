"""Painel independente; cada versão e período histórico permanece visível."""
from __future__ import annotations
import base64, calendar as pycalendar, html, json, mimetypes, sqlite3
from collections import Counter
from datetime import date
from pathlib import Path
from .core import inventory, now_utc
from .universes import universe_summary
from .strategies import ensure_schema as ensure_strategy_schema, universe_event_preview, UNIVERSES as STRATEGY_UNIVERSES, STRATEGIES as STRATEGY_NAMES, TARGETS as STRATEGY_TARGETS

def render(con: sqlite3.Connection, db_path: Path) -> str:
    data=inventory(con); esc=html.escape
    universes=universe_summary(con)
    ensure_strategy_schema(con)
    strategy_runs=con.execute("SELECT * FROM universe_strategy_runs ORDER BY id").fetchall()
    latest_strategy={r["universe_id"]:r for r in strategy_runs}
    strategy_cards=[]
    universe_labels={"PT_RIO_REGULAR":"Jogo do Bicho · PT-RIO regular","FEDERAL_OFICIAL":"Jogo do Bicho · origem Federal","DESCONHECIDA":"Extração desconhecida"}
    for universe,label in ((u,universe_labels.get(u,u.replace("_"," "))) for u in STRATEGY_UNIVERSES):
        run=latest_strategy.get(universe)
        if not run:
            strategy_cards.append(f'<article class="comparison"><h3>{esc(label)}</h3><p class="pending">Aguardando histórico elegível deste universo. Nenhuma estratégia será alimentada por outro mundo.</p></article>')
            continue
        payload=json.loads(run["summary_json"]); quality=payload.get("quality",{}); results=payload.get("results",{})
        parameters=json.loads(run["parameters_json"])
        result_rows=[]
        slot_quality=payload.get("slot_quality",{})
        for slot,slot_info in sorted(slot_quality.items()):
            result_rows.append(f'<tr><th colspan="7">Horário {esc(slot)} · eventos {slot_info.get("events",0)} · avaliados {slot_info.get("evaluated_events",0)} · histórico exclusivo deste horário</th></tr>')
            for target in parameters.get("targets",STRATEGY_TARGETS):
                for strategy in parameters.get("strategies",STRATEGY_NAMES):
                    item=results.get(f"{slot}|{target}|{strategy}",{})
                    rate=item.get("rate"); delta=item.get("delta_pp")
                    rate_s=f"{rate:.1%}" if isinstance(rate,(int,float)) else "—"
                    delta_s=f"{delta:+.2f}" if isinstance(delta,(int,float)) else "—"
                    result_rows.append(f'<tr><td>{esc(slot)}</td><td>{esc(target)}</td><td><code>{esc(strategy)}</code></td><td>{item.get("n",0)}</td><td>{item.get("hits",0)}</td><td>{rate_s}</td><td>{delta_s}</td></tr>')
        strategy_cards.append(f"""<article class="comparison"><div class="cardhead"><div><h3>{esc(label)}</h3><small>Execução {run["id"]} · {esc(run["started_at"])} · amostra walk-forward</small></div><span class="status">HORÁRIOS ISOLADOS</span></div>
<p>Eventos completos: {quality.get("complete_events",run["event_count"])} · elegíveis no treino: {run["event_count"]} · avaliados: {run["evaluated_events"]} · sem horário homologado: {quality.get("unmapped_time_events",0)} · incompletos: {quality.get("incomplete_events",0)} · conflitantes: {run["excluded_conflict"]} · registros em quarentena/pendentes: {run["excluded_quarantine"]}</p><p>Eventos por horário: {esc(" · ".join(f"{slot}: {count}" for slot,count in quality.get("time_slots",{}).items()) or "sem horário identificado")}</p>
<p class="meta">Fingerprint exclusivo do universo: <code>{esc(run["source_fingerprint"])}</code></p>
<div class="scroll"><table><thead><tr><th>Horário</th><th>Alvo</th><th>Estratégia</th><th>Amostra</th><th>Acertos</th><th>Taxa</th><th>Δ vs acaso (p.p.)</th></tr></thead><tbody>{''.join(result_rows) or '<tr><td colspan="7">Sem amostra elegível por horário.</td></tr>'}</tbody></table></div>
<p class="meta">Configuração v{parameters.get("config_version",1)} · k={parameters.get("k")} · histórico mínimo={parameters.get("min_history")} · janela recente={parameters.get("recent_window")}. Cada previsão usa somente eventos anteriores do mesmo horário e universo. Não há transferência entre horários.</p></article>""")
    manual_rows=con.execute("SELECT * FROM manual_predictions ORDER BY event_date,event_time,id").fetchall()
    manual_html="".join(f'<tr><td>{esc(r["event_date"])}</td><td>{esc(r["event_time"])}</td><td>{esc(r["universe_id"])}</td><td>{esc(r["target"])}</td><td>{esc(" · ".join(f"{int(x):02d}" for x in json.loads(r["picks_json"])))}</td><td>{esc(r["status"])}</td><td>{esc(r["note"])}</td></tr>' for r in manual_rows)
    federal_payloads=[json.loads(r["payload_json"]) for r in con.execute("SELECT payload_json FROM records WHERE domain='federal_caixa'").fetchall()]
    federal_source_counts={}
    for item in federal_payloads:
        source=item.get("fonte_secundaria") or "CAIXA_DIRETO"
        federal_source_counts[source]=federal_source_counts.get(source,0)+1
    ptrio_rows=federal_source_counts.get("PTRIO_INF_BR",0)
    legacy_third_party_rows=sum(federal_source_counts.get(x,0) for x in ("JOGOBICHOSORTE_CSV","WEB_RESULT_PAGES"))
    federal_contests=len({x.get("evento_id") or (x.get("concurso"),x.get("serie","SERIE_1")) for x in federal_payloads})
    federal_preview=universe_event_preview(con,"FEDERAL_OFICIAL",10000)
    federal_quality=federal_preview["quality"]
    federal_unmapped=int(federal_quality.get("unmapped_time_events",0))
    federal_training=int(federal_quality.get("training_events",0))
    if federal_payloads:
        federal_source_note=(f'<p class="pending">Federal integrada aos resultados do jogo do bicho — {federal_contests} eventos / {len(federal_payloads)} prêmios G1–G5. '
          f'Fonte exclusiva da coleta atual: página de resultados do PT-RIO ({ptrio_rows} registros). '
          f'Publicação informativa PROVISÓRIA, preservada com HTML bruto e SHA-256; não é autenticação independente do sorteio. '
          f'Eventos completos elegíveis para cálculo temporal: {federal_training}; eventos com horário pendente/conflitante: {federal_unmapped}. '
          f'CSV/feed de terceiros legado, se existente ({legacy_third_party_rows} registros), não é usado pela rotina atual.</p>')
    else:
        federal_source_note='<p class="pending">Federal: nenhum resultado publicado pelo PT-RIO foi importado.</p>'
    result_cards=[]
    for universe,label in ((u,u.replace("_"," ")) for u in STRATEGY_UNIVERSES):
        preview=universe_event_preview(con,universe,20)
        quality=preview["quality"]; rows=[]
        for event in reversed(preview["events"]):
            positions=" · ".join(f'G{idx} {esc(event["milhares"][idx-1])} → grupo {event["groups"][idx-1]:02d}' for idx in range(1,6))
            slot_label="PENDENTE · horário não homologado" if event["event_time"]=="HORARIO_NAO_HOMOLOGADO" else event["event_time"]
            eligibility="FORA DO TREINO" if not event.get("training_eligible",True) else event["classification_status"]
            rows.append(f'<tr><td>{esc(event["event_date"])}</td><td>{esc(slot_label)}</td><td>{esc(event.get("agenda_status") or "—")}</td><td>{esc(eligibility)}</td><td>{positions}</td></tr>')
        conflicts=[]
        for item in quality.get("conflict_details",[]):
            detail_parts=[]
            for p in item["positions"]:
                if p.get("values"):
                    detail_parts.append(f'P{p["position"]}: valores={",".join(p["values"])} · fonte={p.get("source_name","")}')
                else:
                    detail_parts.append(f'P{p["position"]}: milhares={",".join(p.get("milhares",[]))} grupos={p.get("groups",[])} informados={p.get("reported_groups",[])}')
            details="; ".join(detail_parts)
            conflicts.append(f'<li><b>{esc(item["event_date"])} · {esc(item["event_time"])}</b> · {esc(item["event_key"])} — {esc(details)}</li>')
        result_cards.append(f"""<article class="comparison"><h3>{esc(label)}</h3><p>Eventos válidos: {quality["complete_events"]} · incompletos: {quality["incomplete_events"]} · eventos conflitantes excluídos: {quality["conflict_events"]} ({quality.get("conflict_observations",0)} posições conflitantes) · registros em quarentena/pendentes: {quality["quarantined_records"]}</p>
<div class="scroll"><table><thead><tr><th>Data</th><th>Horário</th><th>Fonte do horário</th><th>Conferência</th><th>G1 a G5 · milhar → grupo</th></tr></thead><tbody>{''.join(rows) or '<tr><td colspan="5">Nenhum evento completo e elegível neste universo.</td></tr>'}</tbody></table></div>
<details><summary>Conflitos excluídos do cálculo · {quality["conflict_events"]}</summary><ul>{''.join(conflicts) or '<li>Nenhum conflito identificado nesta execução.</li>'}</ul></details></article>""")
    # Visão operacional unificada do jogo do bicho: Federal é modalidade/fonte de resultado,
    # não um produto independente. A proveniência permanece explícita e métricas não se misturam.
    combined_events=[]
    display_labels={"PT_RIO_REGULAR":"Jogo do Bicho · PT-RIO regular",
                    "FEDERAL_OFICIAL":"Jogo do Bicho · resultados derivados da Federal",
                    "DESCONHECIDA":"Extração desconhecida · quarentena"}
    for source_universe in ("PT_RIO_REGULAR","FEDERAL_OFICIAL","DESCONHECIDA"):
        source_preview=universe_event_preview(con,source_universe,10000)
        for event in source_preview["events"]:
            combined_events.append((event["event_date"],event["event_time"],source_universe,event))
    combined_events.sort(key=lambda item:(item[0],item[1],item[2]),reverse=True)
    weekday_names=("segunda-feira","terça-feira","quarta-feira","quinta-feira","sexta-feira","sábado","domingo")
    combined_rows=[]
    for day,slot,source_universe,event in combined_events:
        groups_html=" · ".join(f'G{idx} {esc(event["milhares"][idx-1])} → {event["groups"][idx-1]:02d}' for idx in range(1,6))
        origin=display_labels[source_universe]
        schedule=event.get("agenda_status") or ("Horário da extração" if source_universe=="PT_RIO_REGULAR" else "Não homologado")
        slot_label="PENDENTE · sem horário homologado" if slot=="HORARIO_NAO_HOMOLOGADO" else slot
        if "CONFLITO_HORARIO_PT_RIO_VS_REFERENCIA_OPERADOR" in str(schedule):
            schedule="DIVERGÊNCIA: página PT-RIO 20h × referência do operador 21h"
        status=("PENDENTE · FORA DO TREINO" if not event.get("training_eligible",True) else event["classification_status"])
        combined_rows.append(f'<tr><td>{esc(day)}</td><td>{esc(weekday_names[date.fromisoformat(day).weekday()] if len(day)==10 else "—")}</td><td>{esc(slot_label)}</td><td>{esc(origin)}</td><td>{esc(schedule)}</td><td>{esc(status)}</td><td>{groups_html}</td></tr>')
    combined_results_html="".join(combined_rows) or '<tr><td colspan="7">Nenhum resultado completo e elegível disponível.</td></tr>'

    # Calendário mensal Federal: marca apenas datas com evento presente na base.
    federal_calendar_events=[(day,slot,event) for day,slot,source,event in combined_events if source=="FEDERAL_OFICIAL"]
    federal_by_date={}
    weekday_slot_counts=Counter()
    for day,slot,event in federal_calendar_events:
        try:
            dt=date.fromisoformat(day)
        except ValueError:
            continue
        federal_by_date.setdefault(day,[]).append(slot)
        weekday_slot_counts[(dt.weekday(),slot)]+=1
    weekday_rows=[]
    for (weekday,slot),count in sorted(weekday_slot_counts.items()):
        weekday_rows.append(f'<tr><td>{weekday_names[weekday]}</td><td>{esc(slot if slot!="HORARIO_NAO_HOMOLOGADO" else "Horário pendente")}</td><td>{count}</td></tr>')
    weekday_matrix_html="".join(weekday_rows) or '<tr><td colspan="3">Sem datas Federais disponíveis.</td></tr>'
    months=sorted({day[:7] for day in federal_by_date})
    recent_months=months[-6:]
    month_cards=[]
    for month in reversed(recent_months):
        year,month_number=map(int,month.split("-"))
        weeks=pycalendar.Calendar(firstweekday=0).monthdayscalendar(year,month_number)
        month_rows=[]
        for week in weeks:
            cells=[]
            for day_number in week:
                if day_number==0:
                    cells.append('<td class="calendar-empty"></td>')
                    continue
                day_iso=f"{year:04d}-{month_number:02d}-{day_number:02d}"
                slots=sorted(set(federal_by_date.get(day_iso,[])))
                if slots:
                    slot_text=" / ".join("hora pendente" if x=="HORARIO_NAO_HOMOLOGADO" else x for x in slots)
                    cells.append(f'<td class="calendar-federal"><b>{day_number:02d}</b><small>FEDERAL</small><span>{esc(slot_text)}</span></td>')
                else:
                    cells.append(f'<td class="calendar-day">{day_number:02d}</td>')
            month_rows.append("<tr>"+"".join(cells)+"</tr>")
        header="".join(f"<th>{x}</th>" for x in ("Seg","Ter","Qua","Qui","Sex","Sáb","Dom"))
        month_cards.append(f'<details class="calendar-month" {"open" if month==months[-1] else ""}><summary>{month}</summary><div class="scroll"><table class="federal-calendar"><thead><tr>{header}</tr></thead><tbody>{"".join(month_rows)}</tbody></table></div></details>')
    federal_calendar_html="".join(month_cards) or '<p class="pending">Sem eventos para montar o calendário mensal.</p>'
    legacy_rows=con.execute("SELECT * FROM legacy_prediction_evidence ORDER BY row_number").fetchall()
    legacy_html=''.join(f'<tr><td>{r["row_number"]}</td><td><code>{esc(r["strategy"])}</code></td><td>{esc(r["target"])}</td><td>{esc(" · ".join(f"{int(x):02d}" for x in json.loads(r["picks_json"])))}</td><td>{esc(r["status_excerpt"])}</td></tr>' for r in legacy_rows)
    universe_cards="".join(f'<article class="kpi"><small>{esc(u["label"])}</small><b>{u["total"]}</b><span>Confirmados: {u["confirmed"]} · Provisórios: {u["provisional"]} · Quarentena: {u["quarantined"]} · Pendentes: {u["pending"]}</span></article>' for u in universes)
    source_rows=[]
    for item in data["sources"]:
        details=json.loads(item["details_json"])
        table_list=details.get("tables",[])
        details_html=(f'<details><summary>{len(table_list)} tabelas/views</summary><small>{esc(", ".join(table_list))}</small></details>'
                      if table_list else f'<small>{esc(json.dumps(details,ensure_ascii=False)[:180])}</small>')
        source_rows.append(f"<tr><td>{esc(item['label'])}</td><td>{esc(item['kind'])}</td><td>{item['row_count']}</td><td>{details_html}</td><td><code>{esc(item['sha256'][:16])}…</code></td><td>{esc(item['status'])}</td></tr>")
    cards=[]
    for comp in data["comparisons"]:
        runs=comp["runs"]; blocks=[]
        for run in reversed(runs):
            rows=con.execute("SELECT period_key,sample_n,result_json FROM comparison_history WHERE run_id=? ORDER BY period_key",(run["id"],)).fetchall()
            hist=[]; period_details=[]
            for row in rows:
                val=json.loads(row["result_json"]); rate=val.get("rate",val.get("top_rate")); delta=val.get("delta_pp",val.get("top_delta_pp"))
                rate_s=f"{rate:.1%}" if isinstance(rate,(int,float)) else "—"
                delta_s=f"{delta:+.2f} p.p." if isinstance(delta,(int,float)) else "—"
                hist.append(f"<tr><td>{esc(row['period_key'])}</td><td>{row['sample_n']}</td><td>{rate_s}</td><td>{delta_s}</td></tr>")
                pretty_period=json.dumps(val,ensure_ascii=False,indent=2)
                period_details.append(f'<details><summary>Dados completos · {esc(row["period_key"])}</summary><pre>{esc(pretty_period[:200000])}</pre></details>')
            pretty_result=json.dumps(json.loads(run["result_json"]),ensure_ascii=False,indent=2)
            blocks.append(f"""<details><summary>Versão {run['version']} · {esc(run['started_at'])} · n={run['sample_n']}</summary>
<p>{esc(run['verdict'])}</p><p class="meta">Fingerprint: <code>{esc(run['source_fingerprint'])}</code></p>
<div class="scroll"><table><thead><tr><th>Período</th><th>Amostra</th><th>Taxa</th><th>Diferença vs acaso</th></tr></thead><tbody>{''.join(hist) or '<tr><td colspan="4">Sem recorte histórico nesta execução.</td></tr>'}</tbody></table></div>
<details><summary>Resultado completo desta versão</summary><pre>{esc(pretty_result[:200000])}</pre></details>{''.join(period_details)}</details>""")
        latest=runs[-1] if runs else None
        status="HISTÓRICO · NÃO HOMOLOGADO" if runs else "AGUARDANDO TRANSFERÊNCIA"
        summary_html=""
        if latest and comp["comparison_key"]=="legacy_engine_transfer":
            payload=json.loads(latest["result_json"]); groups=payload.get("comparisons",{})
            paired=payload.get("paired",0); same=sum(x.get("same_picks",0) for x in groups.values())
            summary_html=f'<p class="verdict">Transferência pareada: {paired} linhas; {same} seleções idênticas; {payload.get("pending_outcome",0)} sem apuração. A migração preservou os palpites; isso não é melhora estatística.</p>'
        if latest and comp["comparison_key"]=="forensic_audit":
            summary=json.loads(latest["result_json"]).get("summary",{})
            summary_html=(f'<p class="pending">Posições divergentes: {summary.get("divergent_events",0)} · Conflitos na mesma fonte: {summary.get("same_source_conflicts",0)} · '
              f'Observações em quarentena: {summary.get("quarantined_observations",0)} · Quarentena temporal: {summary.get("temporal_quarantined_observations",0)} · '
              f'Brutos ausentes: {summary.get("raw_missing_files",0)} · Hashes divergentes: {summary.get("hash_mismatch_files",0)} · '
              f'Linhas rejeitadas: {summary.get("parse_rows_rejected",0)}. Os conflitos continuam em quarentena; integridade dos arquivos não significa validação dos resultados.</p>')
        cards.append(f"""<article class="comparison" id="{esc(comp['comparison_key'])}">
<div class="cardhead"><div><small>{esc(comp['source_panel'])}</small><h2>{esc(comp['title'])}</h2></div><span class="status">{status}</span></div>
<p>{esc(comp['description'])}</p>{summary_html}<p class="meta">Versões: {len(runs)} · Última execução: {esc(latest['started_at'] if latest else 'ainda não executada')} · Amostra recente: {latest['sample_n'] if latest else 0}</p>
{''.join(blocks) if blocks else '<p class="pending">Sem cálculo transferido. Nenhum número será estimado ou inventado.</p>'}</article>""")
    kinds={x["kind"] for x in data["sources"]}
    pending_inputs=[]
    if not ({"xlsx","csv"} & kinds): pending_inputs.append("Planilha histórica atual (XLSX/CSV) ainda não foi fornecida.")
    if not data["evidence"]: pending_inputs.append("Prints da tela do motor ainda não foram fornecidos.")
    if not data["snapshots"]: pending_inputs.append("Snapshots JSON de painéis que tenham cálculos fora dos bancos ainda não foram fornecidos.")
    forensic_card=next((x for x in data["comparisons"] if x["comparison_key"]=="forensic_audit" and x["runs"]),None)
    if forensic_card:
        forensic_summary=json.loads(forensic_card["runs"][-1]["result_json"]).get("summary",{})
        if forensic_summary.get("raw_missing_files",0):
            pending_inputs.append(f"{forensic_summary['raw_missing_files']} arquivos brutos referenciados no banco não foram encontrados. Disponibilize a pasta raw/ ou use --raw-dir.")
    pending_html=("""<section id="pendencias"><h2>Entradas ainda aguardando transferência</h2><ul>"""+"".join(f"<li>{esc(x)}</li>" for x in pending_inputs)+"</ul><p>Os bancos do sistema e do motor são transferidos separadamente. Não completar lacunas com valores presumidos.</p></section>") if pending_inputs else ""
    evidence=con.execute("SELECT label,evidence_type,captured_at,sha256,transcription,original_path FROM evidence ORDER BY id").fetchall()
    evcards=[]
    for e in evidence:
        p=Path(e["original_path"])
        preview=""
        if p.is_file() and not p.is_symlink() and p.stat().st_size<=5_000_000:
            mime=mimetypes.guess_type(p.name)[0] or "application/octet-stream"
            encoded=base64.b64encode(p.read_bytes()).decode("ascii")
            preview=f'<img loading="lazy" alt="{esc(e["label"])}" src="data:{mime};base64,{encoded}">'
        else:
            preview='<p class="pending">Arquivo original não disponível neste build; hash e referência foram preservados.</p>'
        evcards.append(f'<article class="evidence-card"><b>{esc(e["label"])}</b><small>{esc(e["evidence_type"])} · {esc(e["captured_at"] or "data não informada")}</small>{preview}<code>{esc(e["sha256"])}</code><p>{esc(e["transcription"][:500])}</p></article>')
    snapshots=con.execute("SELECT panel_key,captured_at,source_fingerprint,payload_json FROM panel_snapshots ORDER BY id").fetchall()
    snapshot_cards=[]
    for snap in snapshots:
        pretty=json.dumps(json.loads(snap["payload_json"]),ensure_ascii=False,indent=2)
        snapshot_cards.append(f'<details><summary>{esc(snap["panel_key"])} · {esc(snap["captured_at"])}</summary><p><code>{esc(snap["source_fingerprint"])}</code></p><pre>{esc(pretty[:12000])}</pre></details>')
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>PT-RIO ORBIT · Nova Central</title><style>
:root{{--bg:#0b1220;--panel:#131e30;--line:#26364d;--text:#e7eef8;--muted:#9aabc1;--accent:#77b7ff;--warn:#e8b86d}}*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--text);font:15px/1.55 system-ui,sans-serif}}main{{max-width:1180px;margin:auto;padding:22px}}header{{padding:24px 0;border-bottom:1px solid var(--line)}}h1{{font-size:clamp(26px,5vw,42px);margin:0}}h2{{font-size:20px;margin:3px 0}}p{{color:var(--muted)}}small,.meta{{color:var(--muted)}}nav{{display:flex;gap:8px;flex-wrap:wrap;margin:18px 0}}nav a{{color:var(--accent);text-decoration:none;border:1px solid var(--line);padding:7px 10px;border-radius:9px}}.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:18px 0}}.kpi,.comparison{{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:16px}}.kpi b{{display:block;font-size:25px}}.comparison{{margin:12px 0}}.evidence-card{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px;margin:10px 0}}.evidence-card img{{display:block;max-width:100%;max-height:520px;object-fit:contain;margin:10px auto}}.evidence-card code{{display:block;font-size:11px}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;max-height:360px;overflow:auto}}.cardhead{{display:flex;justify-content:space-between;gap:12px;align-items:flex-start}}.status{{font-size:11px;border:1px solid var(--line);border-radius:99px;padding:4px 8px;white-space:nowrap;color:var(--warn)}}.pending{{color:var(--warn)}}details{{border-top:1px solid var(--line);margin-top:12px;padding-top:10px}}summary{{cursor:pointer;color:var(--accent)}}table{{width:100%;border-collapse:collapse;margin:10px 0;font-size:13px}}th,td{{padding:8px;text-align:left;border-bottom:1px solid var(--line)}}.scroll{{overflow:auto}}.federal-calendar{{table-layout:fixed;min-width:0}}.federal-calendar th,.federal-calendar td{{width:14.28%;height:58px;vertical-align:top;padding:5px}}.calendar-empty{{background:#101a2a}}.calendar-day{{color:var(--muted)}}.calendar-federal{{background:#263c58;border:1px solid #77b7ff;border-radius:6px}}.calendar-federal small,.calendar-federal span{{display:block;font-size:10px;line-height:1.25}}.calendar-month{{margin:12px 0}}code{{overflow-wrap:anywhere}}section{{margin:26px 0}}footer{{padding:25px 0;color:var(--muted);border-top:1px solid var(--line)}}@media(max-width:600px){{main{{padding:14px}}.cardhead{{display:block}}table{{min-width:560px}}}}
</style></head><body><main><header><small>NOVA ARQUITETURA · TRANSFERÊNCIA SEM DESTRUIR O LEGADO</small><h1>PT-RIO ORBIT · Nova Central</h1><p>Visão gerada em {esc(now_utc())}. Fontes legadas em somente leitura. LIVE e BACKTEST separados. Palpites antigos pertencem ao PT-RIO regular e não são transferidos para Federal ou Desconhecida.</p></header>
<nav><a href="#indices">Índices separados</a><a href="#calendario-federal">Calendário Federal</a><a href="#resultados">Resultados por horário</a><a href="#estrategias">Estratégias por mundo</a><a href="#fontes">Fontes</a><a href="#quadros">Quadros e históricos</a><a href="#evidencias">Prints e evidências</a><a href="#regras">Regras</a></nav>
<section id="indices"><h2>Índices independentes · classificação com proveniência</h2><p>Os universos são separados no armazenamento analítico. Os números abaixo são observações/linhas classificadas e não representam sorteios únicos. Dados sem comprovação permanecem provisórios, em quarentena ou pendentes; nenhum índice é completado por inferência.</p><div class="kpis">{universe_cards}</div><p class="pending">Resultados Federais publicados pelo próprio PT-RIO permanecem identificados pela origem e provisórios até conferência independente. O histórico regular e o universo Federal não compartilham frequência nem previsões. Extrações de terceiros sem vínculo comprovado continuam como Desconhecidas.</p></section>
<div class="kpis"><div class="kpi"><small>Fontes</small><b>{len(data['sources'])}</b></div><div class="kpi"><small>Registros</small><b>{data['records']}</b></div><div class="kpi"><small>Quadros independentes</small><b>{len(data['comparisons'])}</b></div><div class="kpi"><small>Evidências visuais</small><b>{data['evidence']}</b></div><div class="kpi"><small>Snapshots de painéis</small><b>{data['snapshots']}</b></div></div>
{pending_html}<section id="fontes"><h2>Fontes e injeções</h2><p>Cada arquivo tem SHA-256, tipo, quantidade e referência. Os originais não são modificados.</p><div class="scroll"><table><thead><tr><th>Fonte</th><th>Tipo</th><th>Registros</th><th>Conteúdo</th><th>SHA-256</th><th>Situação</th></tr></thead><tbody>{''.join(source_rows) or '<tr><td colspan="6">Nenhuma fonte injetada.</td></tr>'}</tbody></table></div></section>
<section id="resultados"><h2>Resultados do jogo do bicho · Federal e extrações regulares</h2><p>A Federal alimenta o próprio histórico do jogo do bicho, mantido separado do histórico PT-RIO regular: seus cinco prêmios G1–G5 são convertidos em milhar, dezena e grupo e aparecem nesta mesma tabela, com origem PT-RIO/Federal identificada. O horário é o que a página publica; divergências ficam visíveis e fora do treino. A origem é preservada para auditoria; não se cria um sistema de palpites separado. Só entram aqui eventos completos e elegíveis. Conflitos, incompletos e registros em quarentena ficam fora da tabela operacional e dos cálculos.</p>{federal_source_note}<section id="calendario-federal"><h3>Federal · calendário mensal</h3><p>Padrão regular observado na página de resultados Federal do PT-RIO desde 19/07/2026: duas extrações por semana — quarta-feira às 20h e domingo às 11h. O calendário marca somente datas efetivamente publicadas; exceções são preservadas por evento e horários divergentes ficam pendentes, sem entrar no cálculo temporal. As datas são civis de Brasília (America/Sao_Paulo), sem conversão de meia-noite UTC.</p><div class="scroll"><table><thead><tr><th>Dia da semana</th><th>Horário do jogo do bicho</th><th>Concursos</th></tr></thead><tbody>{weekday_matrix_html}</tbody></table></div>{federal_calendar_html}</section><div class="scroll"><table><thead><tr><th>Data</th><th>Dia da semana</th><th>Horário</th><th>Modalidade / origem</th><th>Referência do horário</th><th>Conferência</th><th>G1 a G5 · milhar → grupo</th></tr></thead><tbody>{combined_results_html}</tbody></table></div><details><summary>Auditoria detalhada por origem e conflitos</summary>{''.join(result_cards)}</details></section>
<section id="estrategias"><h2>Estratégias do jogo do bicho por origem histórica</h2><p>Os resultados da Federal aparecem integrados ao conjunto de resultados do jogo do bicho, mas a avaliação estatística mantém recortes independentes: PT-RIO regular, resultados derivados da Federal e extração desconhecida. Isso evita misturar calendários e históricos que têm comportamentos distintos. Nenhuma frequência, atraso, repetição ou desempenho é emprestado entre origens. Eventos incompletos, conflitantes, em quarentena ou sem horário homologado ficam fora do treino. Avaliação walk-forward, com k=3 e mínimo de 20 eventos anteriores.</p>{''.join(strategy_cards)}
<details><summary>Palpites operacionais separados do motor · {len(manual_rows)}</summary><p>Estes registros não são gerados pelas estratégias nem contam como BACKTEST. A dupla 07 · 24 permanece associada somente à Federal publicada pelo PT-RIO em 23/12/2026 às 20:00, aguardando conferência do resultado publicado; não foi gerada pelo motor novo e não entra no backtest.</p><div class="scroll"><table><thead><tr><th>Data</th><th>Horário</th><th>Universo</th><th>Alvo</th><th>Combinação</th><th>Estado</th><th>Observação</th></tr></thead><tbody>{manual_html}</tbody></table></div></details><details><summary>Transcrição da captura legada · {len(legacy_rows)} linhas preservadas</summary><p>Captura às 17:21 de 23/12/2026. O texto do estado está truncado; estes registros são apenas evidência de tela, não entram no treino, no cálculo de acertos ou na taxa de desempenho até serem ligados ao evento e ao resultado corretos.</p><div class="scroll"><table><thead><tr><th>Linha</th><th>Estratégia</th><th>Alvo</th><th>Combinação</th><th>Estado transcrito</th></tr></thead><tbody>{legacy_html or '<tr><td colspan="5">Transcrição não importada.</td></tr>'}</tbody></table></div></details></section>
<section id="quadros"><h2>Quadros comparativos e seus históricos</h2><p>Cada comparativo possui versões e recortes temporais próprios. Ausência de dados é pendência, não zero.</p>{''.join(cards)}</section>
<section id="evidencias"><h2>Prints e evidências do que o motor calculou</h2><p>O original visual fica vinculado a hash e data. Transcrição é complementar e não substitui o print.</p>{''.join(evcards) or '<p class="pending">Nenhum print transferido.</p>'}</section>
<section id="snapshots"><h2>Snapshots dos painéis legados</h2><p>Exportações JSON preservadas por painel, data e hash.</p>{''.join(snapshot_cards) or '<p class="pending">Nenhum snapshot JSON importado.</p>'}</section>
<section id="regras"><h2>Regras fixas</h2><ul><li>G1 antigo ↔ G1 novo.</li><li>G5 antigo agregado ↔ TODOS novo; nunca G5 individual.</li><li>G2, G3, G4 e G5 individual não recebem referências antigas inventadas.</li><li>BACKTEST é reconstrução walk-forward, não previsão LIVE retroativa.</li><li>Cada quadro mantém seu histórico append-only.</li><li>Divergências sem origem validada ficam pendentes/quarentenadas.</li><li>Previsões antigas foram geradas sobre PT-RIO regular; não são previsões Federal nem da extração Desconhecida.</li></ul></section>
<footer>Nova Central PT-RIO ORBIT · Não homologado até validação integral.</footer></main></body></html>"""
