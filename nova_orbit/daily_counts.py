"""Contagem diária dos 25 grupos e tendências descritivas auditáveis.

A fonte principal é v_clean_results. Duplicatas idênticas por evento/posição
são contadas uma única vez; posições conflitantes são excluídas e reportadas.
A coluna banca legada nunca é interpretada como modalidade.
"""
from __future__ import annotations
from collections import defaultdict
from datetime import date, timedelta
import json
import math
import re

from .core import add_comparison_run, fingerprint_sources

MODALITIES = ("TODAS_MODALIDADES", "PT", "PTN", "AMBIGUA", "NAO_IDENTIFICADA")
WINDOWS = (7, 15, 30, 60, 90)


def infer_modality(source_name: str = "", original_name: str = "") -> str:
    """Só classifica PT/PTN quando há token explícito no metadado do arquivo."""
    value = f"{source_name} {original_name}".upper()
    value = value.replace("PT-RIO", " ").replace("PT_RIO", " ").replace("PTRIO", " ")
    has_ptn = bool(re.search(r"(?<![A-Z0-9])PTN(?![A-Z0-9])", value))
    has_pt = bool(re.search(r"(?<![A-Z0-9])PT(?![A-Z0-9])", value))
    if has_ptn and has_pt:
        return "AMBIGUA"
    if has_ptn:
        return "PTN"
    if has_pt:
        return "PT"
    return "NAO_IDENTIFICADA"


def _wilson(successes: int, total: int, z: float = 1.959963984540054):
    if total <= 0:
        return None, None
    p = successes / total
    den = 1 + z*z/total
    center = (p + z*z/(2*total))/den
    half = z*math.sqrt((p*(1-p)/total)+(z*z/(4*total*total)))/den
    return max(0.0, center-half), min(1.0, center+half)


def _period_summary(day_rows, start: date, end: date):
    selected = [x for x in day_rows if start <= date.fromisoformat(x["date"]) <= end]
    counts = [0]*25
    total = 0
    active_days = 0
    for row in selected:
        total += int(row["positions"])
        active_days += 1
        for i, value in enumerate(row["counts"]):
            counts[i] += int(value)
    return {"counts": counts, "positions": total, "active_days": active_days}


def _trend_rows(day_rows, modality: str, end_day: date):
    output = []
    for window in WINDOWS:
        start = end_day - timedelta(days=window-1)
        prev_end = start - timedelta(days=1)
        prev_start = prev_end - timedelta(days=window-1)
        current = _period_summary(day_rows, start, end_day)
        previous = _period_summary(day_rows, prev_start, prev_end)
        avg_positions = current["positions"]/current["active_days"] if current["active_days"] else 0
        for group in range(1, 26):
            c = current["counts"][group-1]
            p = previous["counts"][group-1]
            cr = c/current["positions"] if current["positions"] else None
            pr = p/previous["positions"] if previous["positions"] else None
            clo, chi = _wilson(c, current["positions"])
            plo, phi = _wilson(p, previous["positions"])
            if pr is None or cr is None:
                direction = "SEM_BASE"
            elif current["positions"] < 100 or previous["positions"] < 100:
                direction = "AMOSTRA_INSUFICIENTE"
            elif clo > phi:
                direction = "SUBINDO"
            elif chi < plo:
                direction = "CAINDO"
            else:
                direction = "SEM_SINAL"
            output.append({
                "modalidade": modality, "janela_dias": window, "grupo": group,
                "ocorrencias": c, "posicoes_observadas": current["positions"],
                "taxa_observada": cr, "taxa_anterior": pr,
                "variacao_pp": (100*(cr-pr)) if cr is not None and pr is not None else None,
                "direcao": direction,
                "projecao_contagem_dia": (cr*avg_positions) if cr is not None else None,
                "posicoes_dia_referencia": avg_positions,
                "chance_ao_menos_uma_na_exposicao_media": (1-(1-cr)**avg_positions) if cr is not None and avg_positions else None
            })
    return output


def calculate_daily_group_counts(con):
    """Calcula contagens diárias sem duplicar ingestões nem inferir modalidade."""
    rows = [json.loads(r["payload_json"]) for r in con.execute(
        "SELECT payload_json FROM records WHERE domain='v_clean_results' ORDER BY event_at,record_key")]
    if not rows:
        return {"status":"SEM_BASE_LIMPA","events":0,"positions":0,"daily":[],"trends":[],"conflicts":[]}

    raw_sources = {}
    for r in con.execute("SELECT payload_json FROM records WHERE domain='raw_sources'"):
        item = json.loads(r["payload_json"])
        raw_sources[str(item.get("id"))] = item

    # event -> position -> (milhar, grupo) -> modalidade observada
    slots = defaultdict(lambda: defaultdict(lambda: defaultdict(set)))
    for item in rows:
        try:
            day = date.fromisoformat(str(item.get("draw_date") or item.get("data") or "")[:10])
            slot = str(item.get("draw_time") or item.get("horario") or item.get("hora") or "")
            pos = int(re.search(r"\d+", str(item.get("position") or item.get("posicao") or "")).group())
            group = int(item.get("grupo"))
            milhar = str(item.get("milhar") or "").strip().zfill(4)
            if pos not in range(1,6) or group not in range(1,26) or milhar == "0000" or len(milhar) != 4:
                continue
        except (TypeError, ValueError, AttributeError):
            continue
        raw = raw_sources.get(str(item.get("raw_id")), {})
        modality = infer_modality(raw.get("source_name",""), raw.get("original_name",""))
        slots[(day.isoformat(),slot)][pos][(milhar,group)].add(modality)

    daily_map = defaultdict(lambda: {"counts":[0]*25,"positions":0})
    conflicts = []
    valid_events = set()
    valid_positions = 0
    for (day,slot), positions in sorted(slots.items()):
        for pos, candidates in positions.items():
            if len(candidates) != 1:
                conflicts.append({"date":day,"draw_time":slot,"position":pos,"candidate_values":len(candidates)})
                continue
            (milhar,group), observed_modalities = next(iter(candidates.items()))
            explicit = observed_modalities.intersection({"PT","PTN","AMBIGUA"})
            if "AMBIGUA" in explicit or len(explicit) > 1:
                modality = "AMBIGUA"
            elif explicit:
                modality = next(iter(explicit))
            else:
                modality = "NAO_IDENTIFICADA"
            for key in ("TODAS_MODALIDADES", modality):
                target = daily_map[(day,key)]
                target["counts"][group-1] += 1
                target["positions"] += 1
            valid_positions += 1
            valid_events.add((day,slot))

    # Contagens transcritas de prints só substituem a derivação quando as 25
    # linhas estão verificadas e a soma confere com o total de posições.
    manual = defaultdict(dict)
    manual_meta = defaultdict(list)
    for rec in con.execute("SELECT payload_json FROM records WHERE domain='daily_group_counts'"):
        item = json.loads(rec["payload_json"])
        try:
            day = date.fromisoformat(str(item.get("data") or item.get("date"))[:10]).isoformat()
            modality = str(item.get("modalidade") or "TODAS_MODALIDADES").upper()
            group = int(item.get("grupo"))
            count = int(item.get("contagem"))
            exposure = int(item.get("posicoes_validas"))
            status = str(item.get("status") or "").upper()
            if modality not in MODALITIES or group not in range(1,26) or count < 0 or exposure < 0:
                raise ValueError("campo fora do domínio")
            manual_meta[(day,modality)].append(item)
            if status == "VERIFICADO":
                manual[(day,modality)][group] = (count,exposure)
        except (TypeError,ValueError):
            continue
    manual_applied = []
    manual_pending = []
    for key, items in manual_meta.items():
        verified = manual.get(key,{})
        exposures = {v[1] for v in verified.values()}
        complete = set(verified) == set(range(1,26)) and len(exposures) == 1
        total = sum(v[0] for v in verified.values())
        exposure = next(iter(exposures)) if exposures else -1
        if complete and total == exposure:
            day,modality = key
            daily_map[key] = {"counts":[verified[g][0] for g in range(1,26)],
                              "positions":exposure}
            manual_applied.append({"date":day,"modalidade":modality,
                                   "positions":exposure,
                                   "evidence_sha256":sorted({str(x.get("evidence_sha256") or "") for x in items if x.get("evidence_sha256")})})
        else:
            manual_pending.append({"date":key[0],"modalidade":key[1],
                                   "rows":len(items),"verified_groups":len(verified),
                                   "reason":"EXIGE_25_GRUPOS_VERIFICADOS_E_SOMA_IGUAL_A_POSICOES"})
    # Recalcula o agregado do dia a partir das modalidades; um total manual
    # explicitamente verificado tem precedência sobre a soma derivada.
    all_days = {day for day,_mod in daily_map}
    for day in all_days:
        aggregate_key = (day,"TODAS_MODALIDADES")
        if any(x["date"] == day and x["modalidade"] == "TODAS_MODALIDADES" for x in manual_applied):
            continue
        counts = [0]*25
        positions = 0
        for (d,mod), values in daily_map.items():
            if d == day and mod != "TODAS_MODALIDADES":
                positions += values["positions"]
                counts = [a+b for a,b in zip(counts,values["counts"])]
        if positions:
            daily_map[aggregate_key] = {"counts":counts,"positions":positions}

    daily = []
    for (day,modality), values in sorted(daily_map.items()):
        daily.append({"date":day,"modalidade":modality,"counts":values["counts"],
                      "positions":values["positions"]})
    latest = max(date.fromisoformat(x["date"]) for x in daily)
    modalities_present = sorted({x["modalidade"] for x in daily})
    trends = []
    for modality in modalities_present:
        modality_rows = [x for x in daily if x["modalidade"] == modality]
        trends.extend(_trend_rows(modality_rows, modality, latest))
    monthly = defaultdict(lambda: {"positions":0,"events":set(),"counts":[0]*25})
    for row in daily:
        if row["modalidade"] != "TODAS_MODALIDADES":
            continue
        m = row["date"][:7]
        item = monthly[m]
        item["positions"] += row["positions"]
        for i, count in enumerate(row["counts"]):
            item["counts"][i] += count
    periods = {m:{"sample_n":v["positions"],"active_days":sum(1 for x in daily if x["date"].startswith(m) and x["modalidade"]=="TODAS_MODALIDADES"),
                  "top_group":max(range(1,26),key=lambda g:v["counts"][g-1])}
               for m,v in sorted(monthly.items())}
    result = {
        "status":"CALCULADO",
        "events":len(valid_events),
        "positions":valid_positions,
        "date_from":min(x["date"] for x in daily),
        "date_to":latest.isoformat(),
        "modalities":modalities_present,
        "daily":daily,
        "trends":trends,
        "conflicts":conflicts,
        "manual_verified_batches":manual_applied,
        "manual_pending_batches":manual_pending,
        "rules":{
            "deduplication":"Uma ocorrência por data/horário/posição quando a milhar e o grupo são únicos.",
            "modality":"PT/PTN somente por token explícito no nome da fonte/arquivo; banca legada PT-RIO não é modalidade.",
            "zero":"Zero significa grupo não observado em dia/modalidade com posições válidas; dia sem sorteio não é zero.",
            "forecast":"Projeção descritiva baseada na taxa observada e exposição média; não comprova vantagem preditiva."
        }
    }
    add_comparison_run(
        con,"daily_group_counts",result,periods,valid_positions,
        "DESCRITIVO · projeções exploratórias; sem alegação de vantagem preditiva",
        fingerprint_sources(con))
    return result
