"""Motor de relações bicho a bicho com recortes cronológicos e origem independente.

O motor não modifica bancos nem resultados. A Federal é classificada como universo
próprio e nunca é deduplicada/mesclada com eventos de outras origens.
"""
from __future__ import annotations

import math
import re
from datetime import date

TARGETS = ("G1", "G2", "G3", "G4", "G5", "TODOS")
FEDERAL_MODES = ("COM_FEDERAL", "SEM_FEDERAL", "SOMENTE_FEDERAL")


def classificar_origem_federal(apuracao="", source="", original=""):
    """Retorna FEDERAL, OUTRAS ou NAO_IDENTIFICADA sem inferir por dia isolado."""
    ap = str(apuracao or "").strip().upper()
    if re.match(r"^FED(?:ERAL)?(?:\s|·|$)", ap):
        return "FEDERAL"
    raw = " ".join(str(x or "") for x in (source, original)).upper()
    raw = re.sub(r"PT[\s_-]*RIO", " ", raw)
    if re.search(r"(?<![A-Z0-9])FEDERAL(?![A-Z0-9])", raw):
        return "FEDERAL"
    if ap and not ap.startswith("NÃO IDENTIFICADA") and not ap.startswith("NAO IDENTIFICADA"):
        return "OUTRAS"
    if re.search(r"NAO\s+IDENTIFICADA|NÃO\s+IDENTIFICADA", raw):
        return "NAO_IDENTIFICADA"
    if raw.strip():
        return "OUTRAS"
    return "NAO_IDENTIFICADA"


def normalizar_evento(evento):
    item = dict(evento)
    item["origin"] = item.get("origin") or classificar_origem_federal(
        item.get("apuracao"), item.get("source"), item.get("original_name")
    )
    return item


def consolidar_eventos(eventos):
    """Deduplica fontes concordantes dentro da mesma origem e exclui conflitos."""
    grouped = {}
    for raw in eventos:
        ev = normalizar_evento(raw)
        key = (
            str(ev.get("date") or ""), str(ev.get("time") or ""),
            str(ev.get("modality") or ""), ev["origin"],
        )
        signature = tuple(ev.get("positions") or [])
        sources = list(ev.get("sources") or [])
        if ev.get("source") and ev["source"] not in sources:
            sources.append(ev["source"])
        if key not in grouped:
            ev["sources"] = sources
            ev["conflict"] = False
            grouped[key] = (ev, signature)
            continue
        current, previous_signature = grouped[key]
        if signature != previous_signature:
            current["conflict"] = True
        for source in sources:
            if source not in current["sources"]:
                current["sources"].append(source)
    return [
        item[0] for item in sorted(grouped.values(), key=lambda item: (
            str(item[0].get("date") or ""), str(item[0].get("time") or ""),
            str(item[0].get("origin") or "")
        )) if not item[0]["conflict"]
    ]


def filtrar_eventos(eventos, federal="COM_FEDERAL", weekdays=None,
                    apuracoes=None, modalidades=None, fontes=None,
                    dias_mes=None, data_de=None, data_ate=None):
    """Aplica os recortes ao universo antes de posicionar a janela percentual."""
    if federal not in FEDERAL_MODES:
        raise ValueError("federal deve ser COM_FEDERAL, SEM_FEDERAL ou SOMENTE_FEDERAL")
    weeks = set(weekdays or [])
    aps = set(apuracoes or [])
    mods = set(modalidades or [])
    srcs = set(fontes or [])
    months = set(dias_mes or [])
    result = []
    for raw in eventos:
        ev = normalizar_evento(raw)
        origin = ev["origin"]
        if federal == "SEM_FEDERAL" and origin == "FEDERAL":
            continue
        if federal == "SOMENTE_FEDERAL" and origin != "FEDERAL":
            continue
        if aps and ev.get("apuracao") not in aps:
            continue
        if mods and ev.get("modality") not in mods:
            continue
        if srcs and ev.get("source") not in srcs:
            continue
        d = str(ev.get("date") or "")
        if data_de and d < data_de:
            continue
        if data_ate and d > data_ate:
            continue
        try:
            day = date.fromisoformat(d)
        except ValueError:
            continue
        weekday = (day.weekday() + 1) % 7
        if weeks and weekday not in weeks:
            continue
        if months and day.day not in months:
            continue
        result.append(ev)
    return consolidar_eventos(result)


def recortar_janela(eventos, inicio_pct=0, fim_pct=100):
    """Janela única 0–100%, com dois limites móveis e fim exclusivo."""
    inicio_pct, fim_pct = float(inicio_pct), float(fim_pct)
    if not (0 <= inicio_pct <= 100 and 0 <= fim_pct <= 100):
        raise ValueError("limites da janela devem estar entre 0 e 100")
    if inicio_pct > fim_pct:
        raise ValueError("o início da janela não pode ultrapassar o fim")
    ordered = list(eventos)
    n = len(ordered)
    start = math.floor(n * inicio_pct / 100)
    end = math.ceil(n * fim_pct / 100)
    return ordered[start:end]


def lados_evento(evento, alvo="TODOS"):
    """Define A e B no mesmo evento, respeitando prêmio posicional.

    A Federal tem prêmios independentes: não cria pares entre posições e, portanto,
    não entra no denominador de coocorrência inter-prêmios.
    """
    if alvo not in TARGETS:
        raise ValueError("alvo inválido")
    if normalizar_evento(evento)["origin"] == "FEDERAL":
        return set(), set()
    positions = [int(x) for x in evento.get("positions", [])]
    if alvo == "TODOS":
        groups = set(int(x) for x in evento.get("groups", positions) if 1 <= int(x) <= 25)
        return groups, groups
    if len(positions) != 5:
        return set(), set()
    selected = int(alvo[1]) - 1
    left = {positions[selected]} if 1 <= positions[selected] <= 25 else set()
    right = {g for i, g in enumerate(positions) if i != selected and 1 <= g <= 25}
    return left, right


def calcular_relacoes(eventos, grupo_a, alvo="TODOS"):
    """Calcula 24 relações A×B no mesmo universo e denominadores explícitos."""
    eventos = consolidar_eventos(eventos)
    grupo_a = int(grupo_a)
    if not 1 <= grupo_a <= 25:
        raise ValueError("grupo A deve estar entre 1 e 25")
    if alvo not in TARGETS:
        raise ValueError("alvo inválido")
    event_pairs = [lados_evento(ev, alvo) for ev in eventos]
    federal_excluded = sum(normalizar_evento(ev)["origin"] == "FEDERAL" for ev in eventos)
    pairs = [(a, b) for a, b in event_pairs if a and b]
    n = len(pairs)
    a_count = sum(grupo_a in left for left, _ in pairs)
    rows = []
    for b in range(1, 26):
        if b == grupo_a:
            continue
        b_count = sum(b in right for _, right in pairs)
        both = sum(grupo_a in left and b in right for left, right in pairs)
        n10, n01, n00 = a_count - both, b_count - both, n - a_count - b_count + both
        den = math.sqrt((both + n10) * (both + n01) * (n01 + n00) * (n10 + n00))
        phi = (both * n00 - n10 * n01) / den if den else None
        cond_a = both / a_count if a_count else None
        cond_not = (b_count - both) / (n - a_count) if n > a_count else None
        delta = cond_a - cond_not if cond_a is not None and cond_not is not None else None
        rows.append({
            "id": b, "count": b_count, "both": both,
            "rate": b_count / n if n else 0,
            "joint": both / n if n else 0,
            "cond_a": cond_a, "cond_not": cond_not,
            "delta": delta, "phi": phi,
        })
    rows.sort(key=lambda x: (
        -x["both"], -(x["cond_a"] if x["cond_a"] is not None else -1),
        -(x["delta"] if x["delta"] is not None else -2), x["id"]
    ))
    return {
        "n": n, "events_total": len(eventos), "federal_excluded": federal_excluded,
        "a": grupo_a, "a_count": a_count, "target": alvo, "rows": rows
    }


def executar_motor(eventos, grupo_a, alvo="TODOS", inicio_pct=0, fim_pct=100,
                   federal="COM_FEDERAL", **filtros):
    """Pipeline canônico: filtrar universo → recortar janela → calcular relações."""
    universo = filtrar_eventos(eventos, federal=federal, **filtros)
    amostra = recortar_janela(universo, inicio_pct, fim_pct)
    resultado = calcular_relacoes(amostra, grupo_a, alvo)
    resultado.update({
        "universe_n": len(universo), "start_pct": float(inicio_pct),
        "end_pct": float(fim_pct), "federal": federal,
        "sample_start": (amostra[0].get("date"), amostra[0].get("time")) if amostra else None,
        "sample_end": (amostra[-1].get("date"), amostra[-1].get("time")) if amostra else None,
    })
    return resultado
