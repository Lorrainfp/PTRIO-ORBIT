"""Geração do painel novo: leitura apenas do banco de transferência."""
from __future__ import annotations
import html, json, sqlite3
from pathlib import Path
from .core import inventory, now_utc

def render(con: sqlite3.Connection, db_path: Path) -> str:
    data=inventory(con); esc=html.escape
    source_rows=[]
    for s in data["sources"]:
        source_rows.append(f"<tr><td>{esc(s['label'])}</td><td>{esc(s['kind'])}</td><td>{s['row_count']}</td><td><code>{esc(s['sha256'][:16])}…</code></td><td>{esc(s['status'])}</td></tr>")
    comparison_cards=[]
    for c in data["comparisons"]:
        runs=c["runs"]
        latest=runs[-1] if runs else None
        hist=[]
        if latest:
            rows=con.execute("SELECT h.period_key,h.sample_n,h.result_json FROM comparison_history h WHERE h.run_id=? ORDER BY h.period_key",(latest["id"],)).fetchall()
            for h in rows:
                payload=json.loads(h["result_json"])
                rate=payload.get("rate")
                rate_text=f"{rate:.1%}" if isinstance(rate,(int,float)) else "—"
                delta=payload.get("delta_pp")
                delta_text=f"{delta:+.2f} p.p." if isinstance(delta,(int,float)) else "—"
                hist.append(f"<tr><td>{esc(h['period_key'])}</td><td>{h['sample_n']}</td><td>{rate_text}</td><td>{delta_text}</td></tr>")
        status="COM HISTÓRICO" if runs else "AGUARDANDO TRANSFERÊNCIA"
        comparison_cards.append(f"""
        <article class="comparison" id="{esc(c['comparison_key'])}">
          <div class="cardhead"><div><small>{esc(c['source_panel'])}</small><h2>{esc(c['title'])}</h2></div><span class="status">{status}</span></div>
          <p>{esc(c['description'])}</p>
          <div class="meta">Versões registradas: {len(runs)} · Última execução: {esc(latest['started_at'] if latest else 'ainda não executada')} · Amostra: {latest['sample_n'] if latest else 0}</div>
          {('<p class="verdict">'+esc(latest['verdict'])+'</p>') if latest else '<p class="pending">Nenhum cálculo foi transferido ainda. Não será exibido número estimado ou inventado.</p>'}
          <details><summary>Histórico deste quadro ({len(hist)} períodos na versão atual)</summary>
            <table><thead><tr><th>Período</th><th>Amostra</th><th>Taxa</th><th>Diferença vs acaso</th></tr></thead><tbody>{''.join(hist) or '<tr><td colspan="4">Sem série histórica importada.</td></tr>'}</tbody></table>
            <p class="meta">As versões anteriores permanecem no banco; cada execução é append-only e identificada por hash das fontes.</p>
          </details>
        </article>""")
    evidence=con.execute("SELECT label,evidence_type,captured_at,sha256,transcription FROM evidence ORDER BY id").fetchall()
    evrows="".join(f"<tr><td>{esc(e['label'])}</td><td>{esc(e['evidence_type'])}</td><td>{esc(e['captured_at'] or 'não informado')}</td><td><code>{esc(e['sha256'][:16])}…</code></td><td>{esc(e['transcription'][:180])}</td></tr>" for e in evidence)
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PT-RIO ORBIT · Nova Central</title><style>
:root{{--bg:#0b1220;--panel:#131e30;--line:#26364d;--text:#e7eef8;--muted:#9aabc1;--accent:#77b7ff;--warn:#e8b86d}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--text);font:15px/1.55 system-ui,sans-serif}}main{{max-width:1180px;margin:auto;padding:22px}}header{{padding:24px 0;border-bottom:1px solid var(--line)}}h1{{font-size:clamp(26px,5vw,42px);margin:0}}h2{{font-size:20px;margin:3px 0}}p{{color:var(--muted)}}small,.meta{{color:var(--muted)}}nav{{display:flex;gap:8px;flex-wrap:wrap;margin:18px 0}}nav a{{color:var(--accent);text-decoration:none;border:1px solid var(--line);padding:7px 10px;border-radius:9px}}.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:18px 0}}.kpi,.comparison{{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:16px}}.kpi b{{display:block;font-size:25px}}.comparison{{margin:12px 0}}.cardhead{{display:flex;justify-content:space-between;gap:12px;align-items:flex-start}}.status{{font-size:11px;border:1px solid var(--line);border-radius:99px;padding:4px 8px;white-space:nowrap;color:var(--warn)}}.verdict{{color:var(--accent)}}.pending{{color:var(--warn)}}details{{border-top:1px solid var(--line);margin-top:12px;padding-top:10px}}summary{{cursor:pointer;color:var(--accent)}}table{{width:100%;border-collapse:collapse;margin:10px 0;font-size:13px}}th,td{{padding:8px;text-align:left;border-bottom:1px solid var(--line);vertical-align:top}}.scroll{{overflow:auto}}code{{overflow-wrap:anywhere}}section{{margin:26px 0}}footer{{padding:25px 0;color:var(--muted);border-top:1px solid var(--line)}}@media(max-width:600px){{main{{padding:14px}}.cardhead{{display:block}}table{{min-width:560px}}}}
</style></head><body><main><header><small>NOVA ARQUITETURA · TRANSFERÊNCIA SEM DESTRUIR O LEGADO</small><h1>PT-RIO ORBIT · Nova Central</h1>
<p>Visão gerada em {esc(now_utc())}. Fontes legadas são somente leitura. LIVE e BACKTEST permanecem separados.</p></header>
<nav><a href="#fontes">Fontes injetadas</a><a href="#quadros">Quadros comparativos</a><a href="#evidencias">Prints e evidências</a><a href="#regras">Regras de transferência</a></nav>
<div class="kpis"><div class="kpi"><small>Fontes registradas</small><b>{len(data['sources'])}</b></div><div class="kpi"><small>Registros importados</small><b>{data['records']}</b></div><div class="kpi"><small>Quadros independentes</small><b>{len(data['comparisons'])}</b></div><div class="kpi"><small>Evidências visuais</small><b>{data['evidence']}</b></div></div>
<section id="fontes"><h2>Fontes e injeções</h2><p>Cada arquivo entra com SHA-256, tipo, quantidade e referência. Os arquivos originais não são modificados.</p><div class="scroll"><table><thead><tr><th>Fonte</th><th>Tipo</th><th>Registros</th><th>SHA-256</th><th>Situação</th></tr></thead><tbody>{''.join(source_rows) or '<tr><td colspan="5">Nenhuma fonte injetada.</td></tr>'}</tbody></table></div></section>
<section id="quadros"><h2>Quadros comparativos e seus históricos</h2><p>Cada comparativo tem chave, versões, amostra, execução e histórico temporal próprios. Ausência de dados aparece como pendência, nunca como zero.</p>{''.join(comparison_cards)}</section>
<section id="evidencias"><h2>Prints e evidências do que o motor calculou</h2><p>O original visual deve ser registrado com hash e data. A transcrição, quando disponível, fica vinculada à evidência e não substitui o arquivo.</p><div class="scroll"><table><thead><tr><th>Rótulo</th><th>Tipo</th><th>Data</th><th>SHA-256</th><th>Transcrição</th></tr></thead><tbody>{evrows or '<tr><td colspan="5">Nenhum print foi transferido.</td></tr>'}</tbody></table></div></section>
<section id="regras"><h2>Regras fixas da transferência</h2><ul><li>G1 antigo permanece comparável com G1 novo.</li><li>G5 do estudo antigo, quando agregado, corresponde ao novo TODOS — nunca ao G5 individual.</li><li>G2, G3, G4 e G5 individual não recebem referências antigas inventadas.</li><li>Resultados retroativos são reconstruções walk-forward; não são previsões LIVE.</li><li>Cada quadro mantém histórico independente e versões append-only.</li><li>Dados divergentes ou sem origem verificável ficam em quarentena até conferência.</li></ul></section>
<footer>Nova Central PT-RIO ORBIT · Painel de auditoria e pesquisa · Não homologado até validação integral.</footer></main></body></html>"""
