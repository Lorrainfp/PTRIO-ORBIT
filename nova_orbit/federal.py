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

def _game_bicho_schedule(day_iso: str) -> dict:
    """Calendário semanal histórico observado no feed do jogo do bicho."""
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
            by_position[key]=row
            old["_series_seen"]={row.get("serie_fonte")} if row.get("serie_fonte") else set()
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
