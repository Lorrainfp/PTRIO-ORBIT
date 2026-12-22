#!/usr/bin/env python3
"""Calendário legal nacional, separado da existência operacional de apurações PT-RIO.

Não bloqueia horários nem infere ausência de sorteio. Classifica datas com base
na legislação federal e no calendário administrativo federal publicado para 2026.
Feriados estaduais/municipais não são inferidos por este módulo.
"""
from __future__ import annotations

from datetime import date, timedelta

FONTES = {
    "lei_662_1949": "https://www.planalto.gov.br/ccivil_03/leis/l0662.htm",
    "lei_6802_1980": "https://www.planalto.gov.br/ccivil_03/leis/l6802.htm",
    "lei_14759_2023": "https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2023/lei/l14759.htm",
    "lei_9093_1995": "https://www.planalto.gov.br/ccivil_03/leis/l9093.htm",
    "portaria_mgi_11460_2025": "https://www.gov.br/gestao/pt-br/assuntos/noticias/2025/dezembro/confira-o-calendario-oficial-de-feriados-nacionais-e-pontos-facultativos-em-2026/",
}

FERIADOS_FIXOS = {
    (1, 1): ("Confraternização Universal", "Lei 662/1949"),
    (4, 21): ("Tiradentes", "Lei 662/1949"),
    (5, 1): ("Dia Mundial do Trabalho", "Lei 662/1949"),
    (9, 7): ("Independência do Brasil", "Lei 662/1949"),
    (10, 12): ("Nossa Senhora Aparecida", "Lei 6.802/1980"),
    (11, 2): ("Finados", "Lei 662/1949"),
    (11, 15): ("Proclamação da República", "Lei 662/1949"),
    (11, 20): ("Dia Nacional de Zumbi e da Consciência Negra", "Lei 14.759/2023"),
    (12, 25): ("Natal", "Lei 662/1949"),
}

# Pontos facultativos da Administração Pública Federal, somente para 2026.
# Não extrapolar esta lista para outros anos nem convertê-la em feriado legal.
PONTOS_FACULTATIVOS_2026 = {
    "2026-02-16": ("Carnaval", "dia inteiro"),
    "2026-02-17": ("Carnaval", "dia inteiro"),
    "2026-02-18": ("Quarta-feira de Cinzas", "até 14h"),
    "2026-04-20": ("Ponto facultativo", "dia inteiro"),
    "2026-06-04": ("Corpus Christi", "dia inteiro"),
    "2026-06-05": ("Ponto facultativo", "dia inteiro"),
    "2026-10-28": ("Dia do Servidor Público Federal", "dia inteiro"),
    "2026-12-24": ("Véspera de Natal", "após 13h"),
    "2026-12-31": ("Véspera de Ano Novo", "após 13h"),
}


def pascoa(year: int) -> date:
    """Domingo de Páscoa pelo algoritmo gregoriano Meeus/Jones/Butcher."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return date(year, month, day)


def classificar_data(value: str | date) -> dict:
    """Retorna eventos legais/administrativos sem inferir cancelamento de sorteio."""
    day = date.fromisoformat(value) if isinstance(value, str) else value
    events = []
    fixed = FERIADOS_FIXOS.get((day.month, day.day))
    if fixed:
        name, law = fixed
        source_key = "lei_14759_2023" if (day.month, day.day) == (11, 20) else (
            "lei_6802_1980" if (day.month, day.day) == (10, 12) else "lei_662_1949"
        )
        events.append({
            "name": name, "classification": "FERIADO_NACIONAL",
            "scope": "BRASIL", "legal_basis": law, "source": FONTES[source_key],
        })

    sexta_paixao = pascoa(day.year) - timedelta(days=2)
    if day == sexta_paixao:
        events.append({
            "name": "Paixão de Cristo / Sexta-feira da Paixão",
            "classification": "FERIADO_RELIGIOSO_LOCAL",
            "scope": "DEPENDE_DE_LEI_MUNICIPAL",
            "legal_basis": "Lei 9.093/1995, art. 2º",
            "source": FONTES["lei_9093_1995"],
            "federal_calendar_2026": day.year == 2026,
            "note": (
                "A Portaria MGI 11.460/2025 lista 03/04/2026 no calendário federal. "
                "A classificação geral como feriado religioso local depende da lei municipal."
            ) if day.year == 2026 else (
                "Não presumir feriado sem confirmar a legislação municipal aplicável."
            ),
        })

    optional = PONTOS_FACULTATIVOS_2026.get(day.isoformat())
    if optional:
        name, period = optional
        events.append({
            "name": name, "classification": "PONTO_FACULTATIVO_FEDERAL",
            "scope": "ADMINISTRACAO_PUBLICA_FEDERAL_2026",
            "period": period, "legal_basis": "Portaria MGI 11.460/2025",
            "source": FONTES["portaria_mgi_11460_2025"],
        })

    return {
        "date": day.isoformat(),
        "events": events,
        "national_holiday": any(x["classification"] == "FERIADO_NACIONAL" for x in events),
        "point_facultative_federal": any(
            x["classification"] == "PONTO_FACULTATIVO_FEDERAL" for x in events
        ),
        "labels": [x["name"] for x in events],
    }


def main(argv=None):
    import argparse
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("date", help="data no formato AAAA-MM-DD")
    args = parser.parse_args(argv)
    print(json.dumps(classificar_data(args.date), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
