"""PT-RIO parsers versionados (V1). Somente stdlib. Leem HTML LOCAL ja preservado.

Convencoes (decididas a partir das paginas reais inspecionadas em 11/2026):
- banca = "PT-RIO" (RJ). O sorteio e identificado pelo SLOT horario (hora cheia, "HH:00").
  Os sites divergem nos minutos (ex.: 16:00 no Resultado Facil, 16:20 no JB Premiado, "16h" no PixNoBicho),
  por isso o horario exato divulgado NAO e usado como chave; os rotulos originais ficam em `labels`.
- So posicoes 1..5 viram observacoes. 6o ("soma") e 7o ("multiplicacao") sao campos CALCULADOS pelo
  proprio site: ficam em `derived` apenas como conferencia de leitura, nunca como resultado de sorteio.
- Colunas/tabelas da Loteria Federal sao ignoradas.
"""
from __future__ import annotations

import re
from datetime import datetime
from html.parser import HTMLParser

BANCA = "PT-RIO"
POS = re.compile(r"^\s*(\d{1,2})\s*\u00ba")


class _Doc(HTMLParser):
    """Fluxo ordenado: ('text', s) fora de tabelas e ('table', attrs, linhas)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.items, self._skip, self._depth = [], 0, 0
        self._rows = self._attrs = self._cell = None

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1
            return
        if tag == "table":
            self._depth += 1
            if self._depth == 1:
                self._rows, self._attrs = [], dict(attrs)
            return
        if self._depth == 1:
            if tag == "tr":
                self._rows.append([])
            elif tag in ("td", "th") and self._rows:
                self._cell = []
            elif tag == "br" and self._cell is not None:
                self._cell.append(" ")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            if self._skip:
                self._skip -= 1
            return
        if tag in ("td", "th") and self._cell is not None and self._depth == 1 and self._rows:
            self._rows[-1].append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "table" and self._depth:
            self._depth -= 1
            if self._depth == 0:
                self.items.append(("table", self._attrs, self._rows))
                self._rows = None

    def handle_data(self, data):
        if self._skip:
            return
        if self._depth == 0:
            t = " ".join(data.split())
            if t:
                self.items.append(("text", t))
        elif self._depth == 1 and self._cell is not None:
            self._cell.append(data)


def _items(html: str):
    p = _Doc()
    p.feed(html)
    p.close()
    return p.items


def _row(data, slot, pos, milhar, grupo):
    return {"banca": BANCA, "data": data, "hora": slot, "posicao": pos,
            "milhar": milhar, "grupo": grupo, "praca": "RJ"}


def _slot(hh) -> str:
    return f"{int(hh):02d}:00"


# ---------------- Resultado Facil ----------------
RF_HEAD = re.compile(
    r"PT-RIO,\s*RJ,\s*(\d{1,2}):(\d{2}),\s*(.+?)\s*[-\u2013\u2014]\s*Resultado do dia\s*(\d{2}/\d{2}/\d{4})")


def parse_resultado_facil(html: str) -> dict:
    rows, derived, labels, ignored = [], [], [], 0
    head = None
    for it in _items(html):
        if it[0] == "text":
            m = RF_HEAD.search(it[1])
            if m:
                head = m
            continue
        trs = it[2]
        if not (trs and len(trs[0]) >= 3 and "milhar" in trs[0][1].lower()):
            continue
        if head is None:
            ignored += 1
            continue
        hh, mm, name, dt = head.group(1), head.group(2), head.group(3).strip(), head.group(4)
        slot = _slot(hh)
        labels.append({"data": dt, "slot": slot, "rotulo": f"{int(hh):02d}:{mm}", "nome": name})
        vals = {}
        for r in trs[1:]:
            m = POS.match(r[0]) if r else None
            if not m or len(r) < 2:
                continue
            pos = int(m.group(1))
            if 1 <= pos <= 5:
                rows.append(_row(dt, slot, pos, r[1], r[2] if len(r) > 2 else ""))
                vals[pos] = r[1]
            elif pos in (6, 7):
                vals[pos] = r[1]
        derived.append({"data": dt, "slot": slot, "v": vals})
        head = None
    return {"rows": rows, "derived": derived, "labels": labels, "ignored_tables": ignored}


# ---------------- JB Premiado ----------------
JB_COL = re.compile(r"-RIO\s*(\d{1,2}):(\d{2})", re.I)
JB_CELL = re.compile(r"^\s*(\d{3,4})\s*-\s*(\d{1,2})")
DATE_ONLY = re.compile(r"^\d{2}/\d{2}/\d{4}$")


def parse_jbpremiado(html: str) -> dict:
    rows, derived, labels, ignored = [], [], [], 0
    last_date = None
    for it in _items(html):
        if it[0] == "text":
            if DATE_ONLY.match(it[1]):
                last_date = it[1]
            continue
        attrs, trs = it[1], it[2]
        if "site-resultados-tabela" not in (attrs.get("class") or ""):
            continue
        if not trs or last_date is None:
            ignored += 1
            continue
        cols = []
        for j, h in enumerate(trs[0][1:], 1):
            m = JB_COL.search(h)
            if m and "FEDERAL" not in h.upper():
                cols.append((j, m.group(1), m.group(2)))
            else:
                ignored += 1
        vals = {c[0]: {} for c in cols}
        for j, hh, mm in cols:
            labels.append({"data": last_date, "slot": _slot(hh), "rotulo": f"{int(hh):02d}:{mm}",
                           "nome": trs[0][j]})
        for r in trs[1:]:
            m = POS.match(r[0]) if r else None
            if not m:
                continue
            pos = int(m.group(1))
            for j, hh, mm in cols:
                cell = r[j].strip() if j < len(r) else ""
                if not cell or cell in ("-", "\u2014"):
                    continue
                mc = JB_CELL.match(cell)
                if 1 <= pos <= 5:
                    rows.append(_row(last_date, _slot(hh), pos,
                                     mc.group(1) if mc else cell, mc.group(2) if mc else ""))
                    vals[j][pos] = mc.group(1) if mc else cell
                elif pos in (6, 7):
                    vals[j][pos] = mc.group(1) if mc else cell
        for j, hh, mm in cols:
            derived.append({"data": last_date, "slot": _slot(hh), "v": vals[j]})
    return {"rows": rows, "derived": derived, "labels": labels, "ignored_tables": ignored}


# ---------------- PixNoBicho ----------------
PIX_HEAD = re.compile(r"Deu no poste das\s*(\d{1,2})\s*h\b.*?PT Rio\s*(\d{2}/\d{2}/\d{4})", re.I)


def parse_pixnobicho(html: str) -> dict:
    rows, labels, ignored = [], [], 0
    head = None
    for it in _items(html):
        if it[0] == "text":
            m = PIX_HEAD.search(it[1])
            if m:
                head = m
            continue
        trs = it[2]
        if not (trs and len(trs[0]) >= 3 and "milhar" in trs[0][1].lower()):
            continue
        if head is None:
            ignored += 1
            continue
        hh, dt = head.group(1), head.group(2)
        slot = _slot(hh)
        labels.append({"data": dt, "slot": slot, "rotulo": f"{int(hh):02d}h", "nome": "Deu no poste"})
        for r in trs[1:]:
            m = POS.match(r[0]) if r else None
            if not m or len(r) < 2:
                continue
            pos = int(m.group(1))
            if 1 <= pos <= 5:
                rows.append(_row(dt, slot, pos, r[1], r[2] if len(r) > 2 else ""))
        head = None
    return {"rows": rows, "derived": [], "labels": labels, "ignored_tables": ignored}




# ---------------- OJOGODOBICHO ----------------
# PPT=09:00  PTM=11:00  PT=14:00  PTV=16:00  PTN=18:00
# FED (Loteria Federal) ignorada; Coruja (21:00) em outra tabela.
OJOGO_COLS = {"PPT": "09:00", "PTM": "11:00", "PT": "14:00", "PTV": "16:00", "PTN": "18:00"}
OJOGO_CELL = re.compile(r"^\s*(\d{4})\s*-\s*(\d{1,2})\s*$")
OJOGO_DATE = re.compile(r"\b(\d{2}/\d{2}/\d{4})\b")


def _pos_int(s):
    if not s:
        return None
    m = POS.match(s)
    if m:
        return int(m.group(1))
    s = s.strip() if isinstance(s, str) else ""
    if s.isdigit() and 1 <= int(s) <= 7:
        return int(s)
    return None


def parse_ojogodobicho(html: str) -> dict:
    meses = ("janeiro", "fevereiro", "mar\u00e7o", "abril", "maio", "junho", "julho",
             "agosto", "setembro", "outubro", "novembro", "dezembro")
    longa = re.compile(r"(\d{1,2})\s+de\s+(%s)\s+de\s+(\d{4})" % "|".join(meses), re.I)
    rows, federal_rows, labels, ignored = [], [], [], 0
    for bloco in re.findall(r"<table\b.*?</table>", html, re.I | re.S):
        cap = re.search(r"<caption\b[^>]*>(.*?)</caption>", bloco, re.I | re.S)
        data = longa.search(" ".join(cap.group(1).split())) if cap else None
        trs = next((it[2] for it in _items(bloco) if it[0] == "table"), [])
        if not data or not trs:
            ignored += 1
            continue
        d, mes, ano = data.groups()
        dt = f"{int(d):02d}/{meses.index(mes.lower()) + 1:02d}/{ano}"
        dia_semana = datetime.strptime(dt, "%d/%m/%Y").weekday()
        ptn_slot = "19:00" if dia_semana == 5 else "18:00"
        fed_col = next((j for j, c in enumerate(trs[0]) if c.strip().upper() == "FED"), None)
        fed_slot = "20:00" if dia_semana == 2 else ("11:00" if dia_semana == 6 else None)
        cols = {
            j: (ptn_slot if c.strip().upper() == "PTN" else OJOGO_COLS[c.strip().upper()])
            for j, c in enumerate(trs[0])
            if c.strip().upper() in OJOGO_COLS
        }
        if not cols and fed_col is None:
            ignored += 1
            continue
        for j, slot in cols.items():
            labels.append({"data": dt, "slot": slot, "rotulo": slot, "nome": trs[0][j].strip()})
        for r in trs[1:]:
            if len(r) != len(trs[0]):
                continue
            pos = _pos_int(r[0])
            if pos is None or not 1 <= pos <= 5:
                continue
            for j, slot in cols.items():
                mc = OJOGO_CELL.match(r[j])
                if mc and mc.group(1) != "0000":
                    rows.append(_row(dt, slot, pos, mc.group(1), mc.group(2)))
            if fed_col is not None and fed_col < len(r):
                fm = OJOGO_CELL.match(r[fed_col])
                if fm and fm.group(1) != "0000":
                    dezena = int(fm.group(1)[-2:])
                    grupo_derivado = 25 if dezena == 0 else (dezena - 1) // 4 + 1
                    if int(fm.group(2)) == grupo_derivado:
                        federal_rows.append({
                            "data": dt, "hora": fed_slot, "posicao": pos,
                            "milhar": fm.group(1), "grupo": grupo_derivado,
                            "calendario": "REGULAR" if fed_slot else "EXCECAO_CALENDARIO",
                            "source": "OJOGODOBICHO",
                        })
    return {"rows": rows, "federal_rows": federal_rows, "derived": [], "labels": labels, "ignored_tables": ignored}


PARSERS = {
    "RESULTADO_FACIL": ("rf_v1", parse_resultado_facil),
    "JB_PREMIADO": ("jb_v1", parse_jbpremiado),
    "PIXNOBICHO": ("pix_v1", parse_pixnobicho),
    "OJOGODOBICHO": ("ojogo_v2_federal", parse_ojogodobicho),
}


def soma_check(derived):
    """Conferencia de leitura: 6o do site == soma dos 5 primeiros mod 10000. Retorna (ok, total, falhas)."""
    ok = total = 0
    bad = []
    for d in derived:
        v = d["v"]
        if all(k in v for k in (1, 2, 3, 4, 5, 6)):
            try:
                total += 1
                if sum(int(v[k]) for k in (1, 2, 3, 4, 5)) % 10000 == int(v[6]):
                    ok += 1
                else:
                    bad.append((d["data"], d["slot"]))
            except ValueError:
                bad.append((d["data"], d["slot"]))
    return ok, total, bad
