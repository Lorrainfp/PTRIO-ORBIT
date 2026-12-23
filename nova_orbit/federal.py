"""Importa resultados Federais pelo feed do próprio ecossistema do jogo do bicho.
Usa o CSV público do Jogo Bicho Sorte e complementos documentados. Não consulta
nem tenta contornar o portal da CAIXA; a proveniência secundária permanece explícita.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, urllib.request, unicodedata
from datetime import datetime, date
from pathlib import Path

USER_AGENT = "Mozilla/5.0 (compatible; PTRIO-ORBIT-audit/1.0)"
DEFAULT_START = 5728
COLLECTOR_VERSION = "federal-history-v5-20261223"
SECONDARY_CSV_URL = "https://jogobichosorte.com/dados-abertos/serie-premios-loteria-federal.csv"

def _date_iso(value: str) -> str:
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(str(value), fmt).date().isoformat()
        except ValueError:
            pass
    raise ValueError(f"data Federal inválida: {value!r}")

SCHEDULE_OVERRIDES = {
    "2023-11-16": ("19:00","EXCECAO_CONFERIDA_FONTE_SECUNDARIA","https://www.loterias.com.br/global/noticias/2023/11/13/proclamaco-da-republica-como-vai-afetar-os-sorteios-desta-semana-16616/"),
    "2024-05-02": ("19:00","EXCECAO_CONFERIDA_FONTE_SECUNDARIA","https://diariodonordeste.verdesmares.com.br/loterias/resultado-da-loteria-federal-5862-de-hoje-0205-1.3507791"),
    "2024-09-06": ("19:00","EXCECAO_CONFERIDA_FONTE_SECUNDARIA","https://www.dci.com.br/financas/loterias/loteria-federal/e-hoje-que-horas-sai-o-resultado-da-loteria-federal-5899/"),
    "2024-10-11": ("19:00","CRONOGRAMA_CAIXA_OFICIAL","https://www.caixa.gov.br/Downloads/caixa-loterias/Cronograma_10_outubro_2024.pdf"),
    "2024-11-01": ("19:00","EXCECAO_CONFERIDA_FONTE_SECUNDARIA","https://www.dci.com.br/financas/loterias/loteria-federal/resultado-da-loteria-federal-5915-de-sexta-feira-01-11-24/"),
    "2024-11-21": ("19:00","EXCECAO_CONFERIDA_FONTE_SECUNDARIA","https://www.dci.com.br/financas/loterias/loteria-federal/hoje-tem-loteria-federal-que-horas-sai-o-concurso-5920/"),
    "2025-11-14": ("20:00","EXCECAO_CONFERIDA_FONTE_SECUNDARIA","https://maisminas.com.br/loterias/resultado-da-loteria-federal-6018/"),
    "2026-10-03": ("21:00","CRONOGRAMA_CAIXA_OFICIAL","https://www.caixa.gov.br/loterias/comunicados-importantes/Paginas/default.aspx"),
    "2026-10-24": ("20:00","EXCECAO_CONFERIDA_FONTE_SECUNDARIA","https://correiodoestado.com.br/economia/2026/10/25/resultado-da-loteria-federal-6112-3-de-hoje-sabado-2410.html"),
}

# Exceções por número de concurso: prevalecem sobre a regra semanal e sobre a data
# publicada pelo espelho. data_fonte permanece preservada em cada linha importada.
CONTEST_OVERRIDES = {
    6074: {"data":"2026-06-14","hora":"11:00","fonte":"https://www.dci.com.br/financas/loterias/loteria-federal/que-horas-sai-o-resultado-da-loteria-federal-6074-neste-domingo/"},
    6077: {"data":"2026-06-25","hora":"08:30","fonte":"EXCECAO_INFORMADA_PELO_OPERADOR: jogo do Brasil"},
    6118: {"data":"2026-11-16","hora":"20:00","fonte":"EXCECAO_INFORMADA_PELO_OPERADOR: feriado"},
    6127: {"data":"2026-12-19","hora":"21:00","fonte":"https://sbtnews.sbt.com.br/noticia/brasil/loteria-federal-6127-veja-os-bilhetes-sorteados-neste-sabado-19"},
    6128: {"data":"2026-12-23","hora":"20:00","fonte":"INFORMADO_PELO_OPERADOR: Federal de Natal no jogo do bicho; quarta-feira, 23/12/2026, às 20h; 18h não é horário deste evento."},
}

WEEKDAY_NAMES = ("segunda-feira","terça-feira","quarta-feira","quinta-feira","sexta-feira","sábado","domingo")

def _weekday_name(day_iso: str) -> str:
    return WEEKDAY_NAMES[date.fromisoformat(day_iso).weekday()]

def _normalize_weekday(value: str) -> str:
    raw=unicodedata.normalize("NFKD",str(value or "").strip().lower())
    raw="".join(ch for ch in raw if not unicodedata.combining(ch))
    raw=raw.replace("_","-").replace(" ","-")
    aliases={"segunda":"segunda-feira","terca":"terça-feira","terca-feira":"terça-feira",
      "quarta":"quarta-feira","quinta":"quinta-feira","sexta":"sexta-feira",
      "sabado":"sábado","domingo":"domingo"}
    return aliases.get(raw,raw)

def _game_bicho_schedule(day_iso: str, contest: int | None = None) -> dict:
    """Calendário semanal histórico; exceções identificadas por concurso têm precedência."""
    override=CONTEST_OVERRIDES.get(int(contest)) if contest is not None else None
    if override:
        return {"horario_oficial":override["hora"],"agenda_status":"EXCECAO_CALENDARIO_POR_CONCURSO",
                "horario_source_url":override["fonte"]}
    if day_iso in SCHEDULE_OVERRIDES:
        hora,status,source=SCHEDULE_OVERRIDES[day_iso]
        return {"horario_oficial":hora,"agenda_status":"EXCECAO_CALENDARIO_HISTORICO_CONFERIDA",
                "horario_source_url":source}
    d=date.fromisoformat(day_iso)
    wd=d.weekday()
    if d < date(2025,11,3) and wd in (2,5):
        return {"horario_oficial":"19:00","agenda_status":"REGRA_SEMANAL_HISTORICO_JOGO_BICHO","horario_source_url":None}
    if date(2025,11,3) <= d < date(2026,7,19) and wd in (2,5):
        return {"horario_oficial":"20:00","agenda_status":"REGRA_SEMANAL_HISTORICO_JOGO_BICHO","horario_source_url":None}
    if d >= date(2026,7,19) and wd==2:
        return {"horario_oficial":"20:00","agenda_status":"REGRA_SEMANAL_HISTORICO_JOGO_BICHO","horario_source_url":None}
    if d >= date(2026,7,19) and wd==6:
        return {"horario_oficial":"11:00","agenda_status":"REGRA_SEMANAL_HISTORICO_JOGO_BICHO","horario_source_url":None}
    return {"horario_oficial":None,"agenda_status":"DIA_FORA_DA_REGRA_SEMANAL; HORARIO_PENDENTE",
            "horario_source_url":None}

def parse_secondary_csv(raw: bytes, source_url: str = SECONDARY_CSV_URL) -> list[dict]:
    """Lê feed secundário, corrige exceções por concurso e agrega séries duplicadas sem duplicar prêmios."""
    import io
    digest=hashlib.sha256(raw).hexdigest()
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    required={"concurso","data","posicao","premio","grupo"}
    if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
        raise ValueError(f"CSV secundário sem colunas obrigatórias: {reader.fieldnames}")
    parsed=[]
    for line_no,item in enumerate(reader,2):
        try:
            contest=int(item["concurso"]); pos=int(item["posicao"])
            source_day=_date_iso(item["data"])
            milhar=str(item["premio"]).strip().zfill(4)
            if contest<=0 or pos not in range(1,6) or len(milhar)!=4 or not milhar.isdigit():
                raise ValueError("concurso, posição ou milhar inválido")
            dezena=int(milhar[-2:])
            group=25 if dezena==0 else (dezena-1)//4+1
            if int(item["grupo"])!=group:
                raise ValueError("grupo publicado diverge do grupo recalculado")
            weekday_source=_normalize_weekday(item.get("dia_semana",""))
            weekday_source_actual=_weekday_name(source_day)
            if weekday_source and weekday_source!=weekday_source_actual:
                raise ValueError(f"dia_semana da fonte ({weekday_source}) diverge da data original ({weekday_source_actual})")
            override=CONTEST_OVERRIDES.get(contest,{})
            day=_date_iso(override["data"]) if override.get("data") else source_day
            schedule=_game_bicho_schedule(day,contest)
            parsed.append({
                "modalidade":"LOTERIA_FEDERAL_OFICIAL",
                "fonte_primaria":"NAO_ACESSADA_DIRETAMENTE",
                "fonte_secundaria":"JOGOBICHOSORTE_CSV",
                "fonte_url":source_url,
                "fonte_status":"FEED_PUBLICO_DO_JOGO_BICHO_SORTE; FONTE_SECUNDARIA_PROVISORIA",
                "concurso":contest,"data":day,"data_fonte":source_day,
                "data_corrigida_por_concurso":day!=source_day,
                "dia_semana":_weekday_name(day),
                "dia_semana_fonte":weekday_source or None,
                "dia_semana_validacao":"CONFERE_DATA_FONTE; DATA_CORRIGIDA_POR_CONCURSO" if day!=source_day else ("CONFERE" if weekday_source else "DERIVADO_DA_DATA"),
                "serie_fonte":str(item.get("serie") or item.get("serie_loteria") or "").strip() or None,
                "posicao":pos,"bilhete":None,"milhar":milhar,"centena":milhar[-3:],
                "dezena":f"{dezena:02d}","grupo_derivado":group,
                "raw_sha256":digest,"horario_jogo_bicho":schedule["horario_oficial"],
                "horario_oficial":schedule["horario_oficial"],"agenda_status":schedule["agenda_status"],
                "horario_source_url":schedule.get("horario_source_url"),
                "horario_pt_rio":"FEDERAL" if schedule["horario_oficial"] else None,
                "horario_tipo":"CALENDARIO_HISTORICO_JOGO_BICHO",
            })
        except Exception as exc:
            raise ValueError(f"CSV secundário linha {line_no}: {exc}") from exc

    # Uma extração especial pode aparecer repetida por série. O resultado do bicho
    # é um conjunto de cinco posições; séries repetidas com o mesmo prêmio colapsam.
    by_position={}
    for row in parsed:
        key=(row["concurso"],row["posicao"])
        old=by_position.get(key)
        if old is None:
            row["_series_seen"]={row.get("serie_fonte")} if row.get("serie_fonte") else set()
            by_position[key]=row
            continue
        semantic=("data","milhar","grupo_derivado")
        if any(old.get(field)!=row.get(field) for field in semantic):
            raise ValueError(f"concurso {row['concurso']} posição {row['posicao']}: séries publicam prêmios divergentes")
        if row.get("serie_fonte"): old["_series_seen"].add(row["serie_fonte"])

    rows=[]
    for row in by_position.values():
        series=sorted(row.pop("_series_seen",set()))
        row["series_fonte"]=series
        row["serie"]="SERIES_AGREGADAS" if len(series)>1 else (series[0] if series else "SERIE_1")
        rows.append(row)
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
        schedule=_game_bicho_schedule(day,contest)
        weekday_actual=_weekday_name(day)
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
                "fonte_status":"TRANSCRICAO_COMPLEMENTAR_DE_RESULTADO; FONTE_SECUNDARIA_PROVISORIA",
                "source_excerpt":excerpt,"raw_capture_kind":"SEARCH_RESULT_EXCERPT",
                "concurso":contest,"data":day,"dia_semana":weekday_actual,
                "dia_semana_fonte":None,"dia_semana_validacao":"DERIVADO_DA_DATA",
                "serie":"SERIE_1","serie_original":"A","posicao":pos,"bilhete":ticket,"milhar":milhar,"centena":milhar[-3:],
                "dezena":f"{dezena:02d}","grupo_derivado":group,
                "raw_sha256":digest,"horario_oficial":schedule["horario_oficial"],
                "agenda_status":schedule["agenda_status"],
                "horario_source_url":schedule.get("horario_source_url"),
                "horario_pt_rio":"FEDERAL" if schedule["horario_oficial"] else None,
                "horario_jogo_bicho":schedule["horario_oficial"],"horario_tipo":"CALENDARIO_HISTORICO_JOGO_BICHO",
                "source_evidence_json":json.dumps(evidence,ensure_ascii=False,sort_keys=True),
            })
    return rows

from html.parser import HTMLParser

PTRIO_FEDERAL_URL = "https://ptrio.inf.br/loteria-federal-jogo-do-bicho/"
# O operador havia informado 21h para 19/12/2026; a página PT-RIO capturada mostra 20h.
# Mantemos o resultado visível, mas sem horário homologado até resolver a divergência.
PTRIO_TIME_CONFLICTS = {"2026-12-19": {"pagina":"20:00","referencia_operador":"21:00"}}
_MONTHS_PT = {
    "janeiro":1,"fevereiro":2,"março":3,"marco":3,"abril":4,"maio":5,"junho":6,
    "julho":7,"agosto":8,"setembro":9,"outubro":10,"novembro":11,"dezembro":12,
}

class _VisibleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts=[]
    def handle_data(self, data):
        if data.strip():
            self.parts.append(data.strip())
    def handle_starttag(self, tag, attrs):
        if tag in ("p","div","br","h1","h2","h3","li","tr"):
            self.parts.append("\n")
    def handle_endtag(self, tag):
        if tag in ("p","div","br","h1","h2","h3","li","tr"):
            self.parts.append("\n")

def parse_ptrio_federal_page(raw: bytes, source_url: str = PTRIO_FEDERAL_URL) -> list[dict]:
    """Extrai exclusivamente G1–G5 dos blocos Federal publicados pelo próprio PT-RIO."""
    from html import unescape
    import re
    parser=_VisibleText()
    parser.feed(raw.decode("utf-8",errors="replace"))
    visible=unescape(" ".join(parser.parts))
    visible=re.sub(r"\s+"," ",visible).strip()
    heading=re.compile(
        r"Resultado da Loteria Federal do jogo do bicho de "
        r"(segunda-feira|terça-feira|quarta-feira|quinta-feira|sexta-feira|sábado|domingo) "
        r"(\d{1,2}) de ([A-Za-zÀ-ÿ]+) de (\d{4}),?\s*sorteio das Federal\s+(\d{1,2}) horas",
        re.IGNORECASE)
    matches=list(heading.finditer(visible))
    if not matches:
        raise ValueError("A página PT-RIO não apresentou blocos de resultado Federal reconhecíveis.")
    digest=hashlib.sha256(raw).hexdigest()
    by_event={}
    for i,match in enumerate(matches):
        weekday,day,month,year,hour=match.groups()
        month_num=_MONTHS_PT.get(month.casefold())
        if not month_num:
            raise ValueError(f"Mês PT-RIO não reconhecido: {month}")
        draw_date=date(int(year),month_num,int(day)).isoformat()
        actual_weekday=_weekday_name(draw_date)
        if _normalize_weekday(weekday)!=actual_weekday:
            raise ValueError(f"Dia da semana publicado pelo PT-RIO diverge da data: {draw_date}")
        stop=matches[i+1].start() if i+1<len(matches) else len(visible)
        section=visible[match.end():stop]
        prizes=re.findall(r"(?<!\d)([1-5])\s*[º°]\s*(\d{4})(?!\d)",section)
        positions={}
        for pos,milhar in prizes:
            positions.setdefault(int(pos),milhar)
        if set(positions)!={1,2,3,4,5}:
            continue
        hh=f"{int(hour):02d}:00"
        event_id=int(draw_date.replace("-","")+f"{int(hour):02d}")
        key=(draw_date,hh)
        values=[positions[n] for n in range(1,6)]
        old=by_event.get(key)
        if old and old["milhares"]!=values:
            raise ValueError(f"PT-RIO publicou resultados divergentes para {draw_date} {hh}")
        if old:
            continue
        by_event[key]={"event_id":event_id,"data":draw_date,"hora":hh,
                       "dia_semana":actual_weekday,"milhares":values}
    if not by_event:
        raise ValueError("A página PT-RIO não contém cinco prêmios completos em nenhum bloco Federal.")
    rows=[]
    for event in sorted(by_event.values(),key=lambda x:(x["data"],x["hora"])):
        for pos,milhar in enumerate(event["milhares"],1):
            dezena=int(milhar[-2:])
            group=25 if dezena==0 else (dezena-1)//4+1
            rows.append({
                "modalidade":"FEDERAL_JOGO_BICHO",
                "fonte_primaria":"PT_RIO_RESULT_PAGE",
                "fonte_secundaria":"PTRIO_INF_BR",
                "fonte_url":source_url,
                "fonte_status":"RESULTADO_PUBLICADO_PELO_PT_RIO; NAO_AUTENTICADO_INDEPENDENTEMENTE",
                "concurso":event["event_id"],
                "concurso_tipo":"ID_INTERNO_DATA_HORA_NAO_NUMERO_DE_CONCURSO",
                "evento_id":f"{event['data']}|{event['hora']}",
                "data":event["data"],"dia_semana":event["dia_semana"],
                "dia_semana_validacao":"CONFERIDO_COM_DATA",
                "serie":"PT_RIO_FEDERAL","posicao":pos,
                "bilhete":None,"milhar":milhar,"centena":milhar[-3:],
                "dezena":f"{dezena:02d}","grupo_derivado":group,
                "raw_sha256":digest,
                "horario_oficial":None if event["data"] in PTRIO_TIME_CONFLICTS else event["hora"],
                "horario_jogo_bicho":None if event["data"] in PTRIO_TIME_CONFLICTS else event["hora"],
                "horario_observado_pt_rio":event["hora"] if event["data"] in PTRIO_TIME_CONFLICTS else None,
                "horario_referencia_operador":PTRIO_TIME_CONFLICTS.get(event["data"],{}).get("referencia_operador"),
                "agenda_status":"CONFLITO_HORARIO_PT_RIO_VS_REFERENCIA_OPERADOR" if event["data"] in PTRIO_TIME_CONFLICTS else "HORARIO_OBSERVADO_NA_PAGINA_PT_RIO",
                "horario_source_url":source_url,
                "horario_pt_rio":"FEDERAL",
                "horario_tipo":"OBSERVACAO_DIRETA_PT_RIO",
            })
    return rows

def fetch_secondary_federal_csv(out: Path, raw_dir: Path, start: int = DEFAULT_START, end: int | None = None) -> dict:
    """Wrapper legado da CLI; coleta agora somente da página Federal do PT-RIO."""
    del start, end
    req=urllib.request.Request(PTRIO_FEDERAL_URL,headers={
        "User-Agent":USER_AGENT,"Accept":"text/html,application/xhtml+xml",
    })
    with urllib.request.urlopen(req,timeout=40) as response:
        raw=response.read()
        if response.status!=200:
            raise RuntimeError(f"HTTP {response.status} na página Federal PT-RIO")
    rows=parse_ptrio_federal_page(raw)
    digest=hashlib.sha256(raw).hexdigest()
    raw_dir.mkdir(parents=True,exist_ok=True)
    raw_path=raw_dir/f"ptrio-federal-{digest[:12]}.html"
    if not raw_path.exists():
        raw_path.write_bytes(raw)
    out.parent.mkdir(parents=True,exist_ok=True)
    temp=out.with_suffix(out.suffix+".tmp")
    with temp.open("w",encoding="utf-8",newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row,ensure_ascii=False,sort_keys=True)+"\n")
    temp.replace(out)
    events=sorted({r["evento_id"] for r in rows})
    return {
        "collector_version":"ptrio-federal-page-v1-20261223",
        "source":"PTRIO_INF_BR_FEDERAL_RESULTS",
        "status":"PUBLICADO_PELO_PT_RIO_NAO_AUTENTICADO_INDEPENDENTEMENTE",
        "events":len(events),"rows":len(rows),"eventos":events,
        "raw_files":1,"jsonl":str(out),"raw_dir":str(raw_dir),
        "raw_sha256":digest,
        "calendar_basis":"dia, data e hora observados nos blocos de resultado Federal da página PT-RIO",
    }

def fetch_federal_history(start: int, end: int | None, out: Path, raw_dir: Path,
                          pause: float = 0.18, limit: int = 5000) -> dict:
    """Atualiza exclusivamente pela página de resultados Federal do PT-RIO."""
    del pause, limit  # Mantidos na assinatura por compatibilidade com a CLI já existente.
    return fetch_secondary_federal_csv(Path(out),Path(raw_dir),int(start),end)


def main():
    p=argparse.ArgumentParser(description="Importa somente os resultados Federal publicados pelo PT-RIO")
    p.add_argument("--start",type=int,default=DEFAULT_START)
    p.add_argument("--end",type=int,default=None,help="argumento legado ignorado; a página fornece os eventos disponíveis")
    p.add_argument("--out",default="nova_orbit/data/ptrio_federal_dataset.jsonl")
    p.add_argument("--raw-dir",default="nova_orbit/data/raw_ptrio_federal")
    p.add_argument("--pause",type=float,default=.18)
    p.add_argument("--limit",type=int,default=5000)
    a=p.parse_args()
    print(json.dumps(fetch_federal_history(a.start,a.end,Path(a.out),Path(a.raw_dir),a.pause,a.limit),ensure_ascii=False,indent=2))

if __name__=="__main__": main()
