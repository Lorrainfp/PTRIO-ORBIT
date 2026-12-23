"""Coleta histórica da Loteria Federal a partir do portal público da CAIXA.

O endpoint JSON é público, mas não documentado como API estável. Cada resposta
bruta é arquivada e hashada. Resultados de terceiros nunca entram como CAIXA.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, time, urllib.request, urllib.error
from datetime import datetime, date
from pathlib import Path

BASE = "https://servicebus2.caixa.gov.br/portaldeloterias/api/federal"
REFERER = "https://loterias.caixa.gov.br/Paginas/Federal.aspx"
USER_AGENT = "Mozilla/5.0 (compatible; PTRIO-ORBIT-audit/1.0)"
DEFAULT_START = 5728
COLLECTOR_VERSION = "federal-history-v2-20261223"
SECONDARY_CSV_URL = "https://jogobichosorte.com/dados-abertos/serie-premios-loteria-federal.csv"

def _get_json(url: str, timeout: int = 25, retries: int = 4):
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(url, headers={
            "User-Agent": USER_AGENT, "Accept": "application/json, text/plain, */*",
            "Referer": REFERER, "Origin": "https://loterias.caixa.gov.br",
        })
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                raw = response.read()
                if response.status != 200:
                    raise RuntimeError(f"HTTP {response.status} em {url}")
                data = json.loads(raw.decode("utf-8-sig"))
                if not isinstance(data, dict):
                    raise ValueError("Resposta CAIXA não é objeto JSON")
                return raw, data
        except Exception as exc:
            last = exc
            if attempt + 1 < retries:
                time.sleep(min(2 ** attempt, 8))
    raise RuntimeError(f"Falha consultando CAIXA {url}: {last}")

def _date_iso(value: str) -> str:
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(str(value), fmt).date().isoformat()
        except ValueError:
            pass
    raise ValueError(f"dataApuracao inválida: {value!r}")

SCHEDULE_OVERRIDES = {
    "2023-11-16": ("19:00","EXCECAO_CONFERIDA_FONTE_SECUNDARIA","https://www.loterias.com.br/global/noticias/2023/11/13/proclamaco-da-republica-como-vai-afetar-os-sorteios-desta-semana-16616/"),
    "2024-05-02": ("19:00","EXCECAO_CONFERIDA_FONTE_SECUNDARIA","https://diariodonordeste.verdesmares.com.br/loterias/resultado-da-loteria-federal-5862-de-hoje-0205-1.3507791"),
    "2024-09-06": ("19:00","EXCECAO_CONFERIDA_FONTE_SECUNDARIA","https://www.dci.com.br/financas/loterias/loteria-federal/e-hoje-que-horas-sai-o-resultado-da-loteria-federal-5899/"),
    "2024-10-11": ("19:00","CRONOGRAMA_CAIXA_OFICIAL","https://www.caixa.gov.br/Downloads/caixa-loterias/Cronograma_10_outubro_2024.pdf"),
    "2024-11-01": ("19:00","EXCECAO_CONFERIDA_FONTE_SECUNDARIA","https://www.dci.com.br/financas/loterias/loteria-federal/resultado-da-loteria-federal-5915-de-sexta-feira-01-11-24/"),
    "2024-11-21": ("19:00","EXCECAO_CONFERIDA_FONTE_SECUNDARIA","https://www.dci.com.br/financas/loterias/loteria-federal/hoje-tem-loteria-federal-que-horas-sai-o-concurso-5920/"),
    "2025-11-14": ("20:00","EXCECAO_CONFERIDA_FONTE_SECUNDARIA","https://maisminas.com.br/loterias/resultado-da-loteria-federal-6018/"),
    "2026-06-14": ("11:00","EXCECAO_CONFERIDA_FONTE_SECUNDARIA","https://www.dci.com.br/financas/loterias/loteria-federal/que-horas-sai-o-resultado-da-loteria-federal-6074-neste-domingo/"),
    "2026-10-03": ("21:00","CRONOGRAMA_CAIXA_OFICIAL","https://www.caixa.gov.br/loterias/comunicados-importantes/Paginas/default.aspx"),
    "2026-10-24": ("20:00","EXCECAO_CONFERIDA_FONTE_SECUNDARIA","https://correiodoestado.com.br/economia/2026/10/25/resultado-da-loteria-federal-6112-3-de-hoje-sabado-2410.html"),
    "2026-12-19": ("21:00","EXCECAO_CONFERIDA_FONTE_SECUNDARIA","https://sbtnews.sbt.com.br/noticia/brasil/loteria-federal-6127-veja-os-bilhetes-sorteados-neste-sabado-19"),
}

def _official_schedule(day_iso: str) -> dict:
    """Horário oficial conhecido por vigência; exceções ficam sem horário presumido."""
    if day_iso in SCHEDULE_OVERRIDES:
        hora,status,source=SCHEDULE_OVERRIDES[day_iso]
        return {"horario_oficial":hora,"agenda_status":status,"horario_source_url":source}
    d = date.fromisoformat(day_iso)
    wd = d.weekday()  # Monday=0
    if d < date(2025, 11, 3):
        if wd in (2, 5):
            return {"horario_oficial": "19:00", "agenda_status": "REGRA_CAIXA_VIGENTE", "horario_source_url": "https://www.caixa.gov.br/Downloads/caixa-loterias/Cronograma_10_outubro_2024.pdf"}
    elif d < date(2026, 7, 19):
        if wd in (2, 5):
            return {"horario_oficial": "20:00", "agenda_status": "REGRA_CAIXA_VIGENTE", "horario_source_url": "https://www.caixa.gov.br/Downloads/caixa-loterias/Cronograma_11_Novembro_2025.pdf"}
    else:
        if wd == 2:
            return {"horario_oficial": "20:00", "agenda_status": "REGRA_CAIXA_VIGENTE"}
        if wd == 6:
            return {"horario_oficial": "11:00", "agenda_status": "REGRA_CAIXA_VIGENTE", "horario_source_url": "https://www.caixa.gov.br/loterias/comunicados-importantes/Paginas/default.aspx"}
    return {"horario_oficial": None, "agenda_status": "EXCECAO_OU_CALENDARIO_NAO_HOMOLOGADO", "horario_source_url": None}

def _prize_lists(data: dict) -> list[tuple[str, list[str]]]:
    candidates = [
        ("SERIE_1", data.get("listaDezenas")),
        ("SERIE_2", data.get("listaDezenasSegundoSorteio")),
    ]
    out = []
    for series, values in candidates:
        if values is None:
            continue
        if not isinstance(values, list) or len(values) != 5:
            raise ValueError(f"{series}: esperado exatamente cinco prêmios; recebido {values!r}")
        prizes = []
        for value in values:
            text = str(value).strip()
            if not text.isdigit() or len(text) not in (4, 5, 6):
                raise ValueError(f"Prêmio CAIXA com formato inesperado: {value!r}")
            prizes.append(text)
        out.append((series, prizes))
    if not out:
        # Algumas versões do endpoint expõem apenas a ordem do sorteio.
        values = data.get("dezenasSorteadasOrdemSorteio")
        if isinstance(values, list) and len(values) == 5:
            prizes = [str(v).strip() for v in values]
            if all(v.isdigit() and len(v) in (4, 5, 6) for v in prizes):
                out.append(("SERIE_1", prizes))
    if not out:
        raise ValueError("JSON CAIXA sem lista de cinco prêmios reconhecível")
    return out

def parse_caixa_response(data: dict, raw: bytes, expected_contest: int, source_url: str) -> list[dict]:
    kind=str(data.get("tipoJogo") or "").upper()
    if kind and kind not in ("FEDERAL","LOTERIA_FEDERAL"):
        raise ValueError(f"tipoJogo inesperado no endpoint Federal: {kind}")
    contest = int(data.get("numero") or data.get("concurso") or 0)
    if contest != int(expected_contest):
        raise ValueError(f"Concurso divergente: solicitado {expected_contest}, recebido {contest}")
    day = _date_iso(data.get("dataApuracao") or data.get("data") or "")
    schedule = _official_schedule(day)
    digest = hashlib.sha256(raw).hexdigest()
    rows = []
    for series, prizes in _prize_lists(data):
        for pos, ticket in enumerate(prizes, 1):
            milhar = ticket[-4:].zfill(4)
            dezena = int(milhar[-2:])
            group = 25 if dezena == 0 else (dezena - 1) // 4 + 1
            rows.append({
                "modalidade": "LOTERIA_FEDERAL_OFICIAL",
                "fonte_primaria": "CAIXA_PORTAL_LOTERIAS",
                "fonte_url": source_url,
                "fonte_status": "PORTAL_CAIXA_JSON_PUBLICO_ENDPOINT_NAO_DOCUMENTADO",
                "concurso": contest, "data": day, "serie": series,
                "posicao": pos, "bilhete": ticket, "milhar": milhar,
                "centena": milhar[-3:], "dezena": f"{dezena:02d}",
                "grupo_derivado": group, "raw_sha256": digest,
                "horario_oficial": schedule["horario_oficial"],
                "agenda_status": schedule["agenda_status"],"horario_source_url":schedule.get("horario_source_url"),
                "horario_pt_rio": "FEDERAL" if schedule["horario_oficial"] else None,
                "horario_tipo": "SORTEIO_CAIXA",
            })
    return rows


def parse_secondary_csv(raw: bytes, source_url: str = SECONDARY_CSV_URL) -> list[dict]:
    """Lê espelho público de prêmios Federal; mantém explícito que não é resposta direta CAIXA."""
    import io
    digest=hashlib.sha256(raw).hexdigest()
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    required={"concurso","data","posicao","premio","grupo"}
    if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
        raise ValueError(f"CSV secundário sem colunas obrigatórias: {reader.fieldnames}")
    rows=[]
    for line_no,item in enumerate(reader,2):
        try:
            contest=int(item["concurso"]); pos=int(item["posicao"])
            day=_date_iso(item["data"])
            milhar=str(item["premio"]).strip().zfill(4)
            if contest<=0 or pos not in range(1,6) or len(milhar)!=4 or not milhar.isdigit():
                raise ValueError("concurso, posição ou milhar inválido")
            dezena=int(milhar[-2:])
            group=25 if dezena==0 else (dezena-1)//4+1
            if int(item["grupo"])!=group:
                raise ValueError("grupo publicado diverge do grupo recalculado")
            schedule=_official_schedule(day)
            rows.append({
                "modalidade":"LOTERIA_FEDERAL_OFICIAL",
                "fonte_primaria":"NAO_ACESSADA_DIRETAMENTE",
                "fonte_secundaria":"JOGOBICHOSORTE_CSV",
                "fonte_url":source_url,
                "fonte_status":"ESPELHO_SECUNDARIO_DECLARA_DERIVACAO_DA_API_CAIXA; NAO_CONFERIDO_DIRETAMENTE_NESTA_EXECUCAO",
                "concurso":contest,"data":day,"serie":"SERIE_1","posicao":pos,
                "bilhete":None,"milhar":milhar,"centena":milhar[-3:],
                "dezena":f"{dezena:02d}","grupo_derivado":group,
                "raw_sha256":digest,"horario_oficial":schedule["horario_oficial"],
                "agenda_status":schedule["agenda_status"],"horario_source_url":schedule.get("horario_source_url"),
                "horario_pt_rio":"FEDERAL" if schedule["horario_oficial"] else None,
                "horario_tipo":"SORTEIO_CAIXA",
            })
        except Exception as exc:
            raise ValueError(f"CSV secundário linha {line_no}: {exc}") from exc
    grouped={}
    for row in rows:
        grouped.setdefault(row["concurso"],[]).append(row["posicao"])
    incomplete=[contest for contest,positions in grouped.items()
                if sorted(positions)!=[1,2,3,4,5] or len(positions)!=5]
    if incomplete:
        raise ValueError(f"CSV secundário tem concursos incompletos/conflitantes: {incomplete[:20]}")
    return rows


RECENT_WEB_SUPPLEMENT = [
    {"concurso":6122,"data":"2026-12-02","bilhetes":["059034","013010","009991","059398","078711"],
     "urls":["https://www.eloterias.com.br/loteria-federal/concurso-6122/","https://istoedinheiro.com.br/loteria-federal-6122-resultado-02-12-2026"],
     "excerpt":"Federal 6122, 02/12/2026: 1o 059034; 2o 013010; 3o 009991; 4o 059398; 5o 078711."},
    {"concurso":6123,"data":"2026-12-06","bilhetes":["042046","006564","053708","018061","000530"],
     "urls":["https://www.terra.com.br/economia/loterias/loteria-federal-6123-veja-os-bilhetes-premiados-e-os-valores-pagos%2C08215763d4128e2f7c45f208a32b9a6ft9x12f9b.html"],
     "excerpt":"Federal 6123, 06/12/2026: 1o 042046; 2o 006564; 3o 053708; 4o 018061; 5o 000530."},
    {"concurso":6124,"data":"2026-12-09","bilhetes":["031069","018415","070645","033905","065627"],
     "urls":["https://palpitex.com.br/noticias/loteria-federal/resultado-loteria-federal-6124-09-12-2026","https://www.terra.com.br/noticias/loteria-federal-6124-veja-os-bilhetes-premiados-em-9-de-dezembro%2C5c326035306c5cb678c0534a084bac9e5sjrlgxq.html"],
     "excerpt":"Federal 6124, 09/12/2026: 1o 031069; 2o 018415; 3o 070645; 4o 033905; 5o 065627."},
    {"concurso":6125,"data":"2026-12-13","bilhetes":["05747","65578","48709","28391","53200"],
     "urls":["https://diarioeletronico.fazenda.mg.gov.br/opendiariogeral/export/sites/diarioeletronico/Publicacoes/SAIF/DICADE/2026/2027/COMUNICADOSAIFN422026-NotaFiscalMineira.pdf"],
     "excerpt":"Federal 6125, 13/12/2026: 1o 05747; 2o 65578; 3o 48709; 4o 28391; 5o 53200. Transcrição do comunicado oficial da Fazenda de MG que identifica a extração Federal 6125."},
    {"concurso":6126,"data":"2026-12-16","bilhetes":["090762","031672","032813","089891","000478"],
     "urls":["https://jovempan.com.br/loterias/federal/6126/","https://www.bandab.com.br/loterias/loteria-federal-6126-veja-resultado-de-hoje-16-12-e-os-bilhetes-premiados/"],
     "excerpt":"Federal 6126, 16/12/2026: 1o 090762; 2o 031672; 3o 032813; 4o 089891; 5o 000478."},
    {"concurso":6127,"data":"2026-12-19","bilhetes":["068019","013506","086462","091478","016823"],
     "urls":["https://sbtnews.sbt.com.br/noticia/brasil/loteria-federal-6127-veja-os-bilhetes-sorteados-neste-sabado-19","https://www.terra.com.br/economia/loterias/resultado-da-loteria-federal-6127-veja-os-bilhetes-premiados%2Cac5158e05e42d9c97a6b22efd1996146t2ih2fr4.html"],
     "excerpt":"Federal 6127, 19/12/2026: 1o 068019; 2o 013506; 3o 086462; 4o 091478; 5o 016823."},
]

def build_recent_web_supplement(start: int = DEFAULT_START, end: int | None = None) -> list[dict]:
    rows=[]
    for item in RECENT_WEB_SUPPLEMENT:
        contest=int(item["concurso"])
        if contest<int(start) or (end is not None and contest>int(end)): continue
        day=_date_iso(item["data"])
        schedule=_official_schedule(day)
        excerpt=item["excerpt"]
        evidence={"concurso":contest,"data":day,"bilhetes":item["bilhetes"],
                  "source_urls":item["urls"],"source_excerpt":excerpt,
                  "capture_kind":"TRANSCRICAO_DE_RESULTADO_SECUNDARIO"}
        digest=hashlib.sha256(excerpt.encode("utf-8")).hexdigest()
        for pos,ticket in enumerate(item["bilhetes"],1):
            milhar=ticket[-4:].zfill(4); dezena=int(milhar[-2:])
            group=25 if dezena==0 else (dezena-1)//4+1
            rows.append({
                "modalidade":"LOTERIA_FEDERAL_OFICIAL",
                "fonte_primaria":"NAO_ACESSADA_DIRETAMENTE",
                "fonte_secundaria":"WEB_RESULT_PAGES",
                "fonte_url":item["urls"][0],"fonte_urls":item["urls"],
                "fonte_status":"TRANSCRICAO_DE_RESULTADO_SECUNDARIO; NAO_CONFERIDO_DIRETAMENTE_CAIXA",
                "source_excerpt":excerpt,"raw_capture_kind":"SEARCH_RESULT_EXCERPT",
                "concurso":contest,"data":day,"serie":"SERIE_1","serie_original":"A",
                "posicao":pos,"bilhete":ticket,"milhar":milhar,"centena":milhar[-3:],
                "dezena":f"{dezena:02d}","grupo_derivado":group,
                "raw_sha256":digest,"horario_oficial":schedule["horario_oficial"],
                "agenda_status":schedule["agenda_status"],
                "horario_source_url":schedule.get("horario_source_url"),
                "horario_pt_rio":"FEDERAL" if schedule["horario_oficial"] else None,
                "horario_tipo":"SORTEIO_CAIXA",
                "source_evidence_json":json.dumps(evidence,ensure_ascii=False,sort_keys=True),
            })
    return rows

def fetch_secondary_federal_csv(out: Path, raw_dir: Path, start: int = DEFAULT_START, end: int | None = None) -> dict:
    req=urllib.request.Request(SECONDARY_CSV_URL,headers={
        "User-Agent":USER_AGENT,"Accept":"text/csv,text/plain,*/*",
        "Referer":"https://jogobichosorte.com/dados-abertos/",
    })
    with urllib.request.urlopen(req,timeout=40) as response:
        raw=response.read()
        if response.status!=200: raise RuntimeError(f"HTTP {response.status} no CSV secundário")
    rows=[r for r in parse_secondary_csv(raw) if int(r["concurso"])>=int(start) and (end is None or int(r["concurso"])<=int(end))]
    csv_rows=len(rows)
    rows.extend(build_recent_web_supplement(start,end))
    if not rows: raise RuntimeError("Nenhuma fonte secundária contém concursos no intervalo solicitado")
    digest=hashlib.sha256(raw).hexdigest()
    raw_dir.mkdir(parents=True,exist_ok=True)
    raw_path=raw_dir/f"serie-premios-loteria-federal-{digest[:12]}.csv"
    if not raw_path.exists(): raw_path.write_bytes(raw)
    for contest in sorted({r["concurso"] for r in rows if r.get("raw_capture_kind")=="SEARCH_RESULT_EXCERPT"}):
        evidence=next(r["source_evidence_json"] for r in rows if r["concurso"]==contest and r.get("raw_capture_kind")=="SEARCH_RESULT_EXCERPT")
        evidence_obj=json.loads(evidence); evidence_hash=hashlib.sha256(evidence_obj["source_excerpt"].encode("utf-8")).hexdigest()
        evidence_path=raw_dir/f"web-result-{contest}-{evidence_hash[:12]}.json"
        if not evidence_path.exists(): evidence_path.write_text(evidence,encoding="utf-8")
    out.parent.mkdir(parents=True,exist_ok=True)
    temp=out.with_suffix(out.suffix+".tmp")
    with temp.open("w",encoding="utf-8",newline="\n") as f:
        for row in rows: f.write(json.dumps(row,ensure_ascii=False,sort_keys=True)+"\n")
    temp.replace(out)
    contests=sorted({r["concurso"] for r in rows})
    return {"collector_version":COLLECTOR_VERSION,"source":"ESPELHO_SECUNDARIO","status":"PROVISORIO_AGUARDANDO_CAIXA",
        "start":contests[0],"end":contests[-1],"contests":len(contests),
        "rows":len(rows),"csv_rows":csv_rows,"web_supplement_rows":len(rows)-csv_rows,"raw_files":1+len({r["concurso"] for r in rows if r.get("raw_capture_kind")=="SEARCH_RESULT_EXCERPT"}),
        "schedule_unmapped":sum(r["horario_oficial"] is None for r in rows),
        "jsonl":str(out),"raw_dir":str(raw_dir),"raw_sha256":digest,
        "direct_caixa_access":"HTTP_403"}

def fetch_federal_history(start: int, end: int | None, out: Path, raw_dir: Path,
                          pause: float = 0.18, limit: int = 5000) -> dict:
    out = Path(out); raw_dir = Path(raw_dir)
    out.parent.mkdir(parents=True, exist_ok=True); raw_dir.mkdir(parents=True, exist_ok=True)
    try:
        latest_raw, latest = _get_json(BASE)
    except RuntimeError as exc:
        if "403" not in str(exc):
            raise
        # O espelho é importado como provisório, nunca como resposta direta da CAIXA.
        secondary=fetch_secondary_federal_csv(out,raw_dir,int(start),end)
        secondary["fallback_reason"]=str(exc)
        return secondary
    latest_n = int(latest.get("numero") or latest.get("concurso") or 0)
    if latest_n <= 0:
        raise RuntimeError("CAIXA não informou número do concurso atual")
    last = latest_n if end is None else min(int(end), latest_n)
    first = int(start)
    if first <= 0 or last < first or last - first + 1 > limit:
        raise ValueError(f"Intervalo inválido ou acima do limite: {first}..{last}")
    rows=[]; failures=[]; raw_count=0
    for contest in range(first, last + 1):
        url = BASE if contest == latest_n else f"{BASE}/{contest}"
        try:
            if contest == latest_n:
                raw, data = latest_raw, latest
            else:
                raw, data = _get_json(url)
            digest=hashlib.sha256(raw).hexdigest()
            raw_path=raw_dir/f"{contest}-{digest[:12]}.json"
            if not raw_path.exists():
                raw_path.write_bytes(raw)
            raw_count += 1
            rows.extend(parse_caixa_response(data, raw, contest, url))
        except Exception as exc:
            failures.append({"concurso":contest,"erro":str(exc)})
        if pause:
            time.sleep(pause)
    # Não substituir um histórico existente se alguma apuração falhou.
    if failures:
        report=out.with_suffix(out.suffix+".falhas.json")
        report.write_text(json.dumps({"start":first,"end":last,"failures":failures},ensure_ascii=False,indent=2),encoding="utf-8")
        raise RuntimeError(f"{len(failures)} concursos falharam; JSONL não foi substituído. Relatório: {report}")
    contests={r["concurso"] for r in rows}
    for contest in range(first,last+1):
        subset=[r for r in rows if r["concurso"]==contest]
        by_series={}
        for row in subset: by_series.setdefault(row["serie"],[]).append(row["posicao"])
        if not by_series or any(sorted(v)!=[1,2,3,4,5] for v in by_series.values()):
            raise RuntimeError(f"Concurso {contest} não contém cinco posições completas por série")
    temp=out.with_suffix(out.suffix+".tmp")
    with temp.open("w",encoding="utf-8",newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row,ensure_ascii=False,sort_keys=True)+"\n")
    temp.replace(out)
    return {"collector_version":COLLECTOR_VERSION,"source":"CAIXA","start":first,"end":last,"latest_caixa":latest_n,
            "contests":len(contests),"rows":len(rows),"raw_files":raw_count,
            "schedule_unmapped":sum(r["horario_oficial"] is None for r in rows),
            "jsonl":str(out),"raw_dir":str(raw_dir)}

def main():
    p=argparse.ArgumentParser(description="Baixa a série histórica Federal diretamente do portal CAIXA")
    p.add_argument("--start",type=int,default=DEFAULT_START)
    p.add_argument("--end",type=int,default=None,help="por padrão consulta o último concurso publicado")
    p.add_argument("--out",default="nova_orbit/data/federal_caixa_dataset.jsonl")
    p.add_argument("--raw-dir",default="nova_orbit/data/raw_federal_caixa")
    p.add_argument("--pause",type=float,default=.18)
    p.add_argument("--limit",type=int,default=5000)
    a=p.parse_args()
    print(json.dumps(fetch_federal_history(a.start,a.end,Path(a.out),Path(a.raw_dir),a.pause,a.limit),ensure_ascii=False,indent=2))

if __name__=="__main__": main()
