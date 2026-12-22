#!/usr/bin/env python3
"""Reconstrói o calendário histórico PT-RIO e audita a cobertura dos cinco prêmios.

A referência mensal externa determina se houve extração naquele dia/horário.
O banco ORBIT determina se as posições 1..5 foram efetivamente ingeridas.
Nenhum arquivo em data/ é escrito ou alterado.
"""
from __future__ import annotations

import argparse
import calendar
import csv
import hashlib
import html
from html.parser import HTMLParser
import json
import re
import sqlite3
import sys
import time
from datetime import date, datetime
from pathlib import Path

try:
    from feriados_nacionais import classificar_data
except ModuleNotFoundError:
    from orbit.feriados_nacionais import classificar_data
from urllib.request import Request, urlopen

BASE_URL = "https://www.eojogodobicho.com/resultados/rio/arquivo-{year}-{month:02d}.html"
BASE_DAY_URL = "https://www.eojogodobicho.com/resultados/rio/resultados-do-bicho-{day}.html"
SOURCE_NAME = "Arquivo mensal de resultados PT-RIO (referência independente)"
SLOT_MAP = {
    "PPT": "09:00",
    "PTM": "11:00",
    "PT": "14:00",
    "PTV": "16:00",
    "PTN": "18:00",
    "COR": "21:00",
    "CORUJA": "21:00",
    "CORUJINHA": "21:00",
}
DASHES = {"", "-", "—", "–", "−", "N/A", "NA"}


class _Tables(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []
        self._depth = 0
        self._rows = None
        self._row = None
        self._cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self._depth += 1
            if self._depth == 1:
                self._rows = []
        elif self._depth == 1:
            if tag == "tr":
                self._row = []
            elif tag in ("td", "th") and self._row is not None:
                self._cell = []

    def handle_data(self, data):
        if self._depth == 1 and self._cell is not None:
            self._cell.append(data)

    def handle_endtag(self, tag):
        if self._depth == 1 and tag in ("td", "th") and self._cell is not None:
            self._row.append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif self._depth == 1 and tag == "tr" and self._row is not None:
            self._rows.append(self._row)
            self._row = None
        elif tag == "table" and self._depth:
            self._depth -= 1
            if self._depth == 0:
                self.tables.append(self._rows or [])
                self._rows = None


class _DayTables(HTMLParser):
    """Captura as tabelas de prêmios associadas aos títulos de cada apuração."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []
        self.headings = []
        self.heading = ""
        self._heading_depth = 0
        self._heading_parts = []
        self._table_depth = 0
        self._table_heading = ""
        self._rows = None
        self._row = None
        self._cell = None

    def handle_starttag(self, tag, attrs):
        if tag in ("h2", "h3"):
            self._heading_depth += 1
            self._heading_parts = []
        elif tag == "table":
            self._table_depth += 1
            if self._table_depth == 1:
                self._table_heading = self.heading
                self._rows = []
        elif self._table_depth == 1:
            if tag == "tr":
                self._row = []
            elif tag in ("td", "th") and self._row is not None:
                self._cell = []

    def handle_data(self, data):
        if self._heading_depth:
            self._heading_parts.append(data)
        if self._table_depth == 1 and self._cell is not None:
            self._cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("h2", "h3") and self._heading_depth:
            self.heading = " ".join("".join(self._heading_parts).split())
            self.headings.append(self.heading)
            self._heading_depth = 0
            self._heading_parts = []
        elif self._table_depth == 1 and tag in ("td", "th") and self._cell is not None:
            self._row.append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif self._table_depth == 1 and tag == "tr" and self._row is not None:
            self._rows.append(self._row)
            self._row = None
        elif tag == "table" and self._table_depth:
            self._table_depth -= 1
            if self._table_depth == 0:
                self.tables.append((self._table_heading, self._rows or []))
                self._rows = None


def _norm_header(value: str) -> str:
    s = re.sub(r"[^A-Z]", "", (value or "").upper())
    if s.startswith("CORUJA"):
        return "CORUJA"
    if s.startswith("COR"):
        return "COR"
    for key in ("PPT", "PTM", "PTV", "PTN", "PT"):
        if s.startswith(key):
            return key
    if s.startswith("FED"):
        return "FEDERAL"
    return ""


def _has_result(value: str) -> bool:
    s = " ".join((value or "").replace("\xa0", " ").split()).strip()
    return s.upper() not in DASHES and bool(re.search(r"\d", s))


def parse_month_archive(source: str, year: int, month: int) -> dict:
    """Lê a tabela mensal: presença do 1º prêmio identifica a extração publicada."""
    parser = _Tables()
    parser.feed(source)
    parser.close()
    chosen = None
    headers = None
    for table in parser.tables:
        for idx, row in enumerate(table):
            normalized = [_norm_header(c) for c in row]
            if "PPT" in normalized and "PT" in normalized and ("PTV" in normalized or "PTN" in normalized):
                chosen, headers = table, (idx, normalized)
                break
        if chosen is not None:
            break
    if chosen is None:
        raise ValueError(f"tabela mensal de extrações não identificada em {year:04d}-{month:02d}")

    header_idx, normalized = headers
    col_map = {}
    for col, name in enumerate(normalized):
        if name in SLOT_MAP or name == "FEDERAL":
            col_map[col] = name

    days = {}
    for row in chosen[header_idx + 1:]:
        if not row:
            continue
        first = row[0].strip()
        match = re.match(r"^(\d{1,2})\s+", first)
        if not match:
            continue
        day = int(match.group(1))
        if not 1 <= day <= calendar.monthrange(year, month)[1]:
            continue
        dt = date(year, month, day)
        slots = {}
        federal = False
        for col, name in col_map.items():
            cell = row[col] if col < len(row) else ""
            if name == "FEDERAL":
                federal = _has_result(cell)
                continue
            if _has_result(cell):
                slot = SLOT_MAP[name]
                if name == "PTN" and dt.weekday() == 5:
                    slot = "19:00"
                slots[slot] = name
        days[dt.isoformat()] = {
            "slots": slots,
            "federal_reference": federal,
            "weekday": dt.weekday(),
        }
    if not days:
        raise ValueError(f"tabela mensal sem linhas de calendário em {year:04d}-{month:02d}")
    return {"year": year, "month": month, "days": days}


def parse_day_archive(source: str, day: str) -> dict:
    """Extrai somente posições 1º a 5º de cada apuração própria no quadro diário."""
    dt = date.fromisoformat(day)
    parser = _DayTables()
    parser.feed(source)
    parser.close()
    recognized_slots = set()
    for heading in parser.headings:
        match = re.search(r"Resultado\s+(PPT|PTM|PTV|PTN|PT|CORUJINHA|COR)\b", heading, re.I)
        if match:
            label = match.group(1).upper()
            slot = SLOT_MAP.get(label)
            if slot:
                if label == "PTN" and dt.weekday() == 5:
                    slot = "19:00"
                recognized_slots.add(slot)
    results = {}
    for heading, table in parser.tables:
        match = re.search(r"Resultado\s+(PPT|PTM|PTV|PTN|PT|CORUJINHA|COR)\b", heading, re.I)
        if not match:
            continue
        label = match.group(1).upper()
        slot = SLOT_MAP.get(label)
        if not slot:
            continue
        if label == "PTN" and dt.weekday() == 5:
            slot = "19:00"
        header_idx = next((i for i, row in enumerate(table)
                           if len(row) >= 3 and "MILHAR" in row[1].upper()
                           and "GRUPO" in row[2].upper()), None)
        if header_idx is None:
            continue
        for row in table[header_idx + 1:]:
            if len(row) < 3:
                continue
            pos_match = re.match(r"^\s*([1-5])\s*º?", row[0])
            if not pos_match:
                continue
            milhar = re.sub(r"\D", "", row[1])
            group_text = re.sub(r"\D", "", row[2])
            if len(milhar) != 4 or not group_text:
                continue
            results[(slot, int(pos_match.group(1)))] = {
                "milhar": milhar, "group": int(group_text),
                "derived_group": _group_from_milhar(milhar),
                "section": heading,
            }
    return {"date": day, "results": results, "slots": sorted(recognized_slots)}


def _month_iter(start: date, end: date):
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month):
        yield y, m
        if m == 12:
            y, m = y + 1, 1
        else:
            m += 1


def _cache_age(path: Path):
    try:
        return max(0, int(time.time() - path.stat().st_mtime))
    except OSError:
        return None


def _cache_stale(path: Path, ttl_seconds: int):
    age = _cache_age(path)
    return age is None or age > ttl_seconds


def _fetch_month(year: int, month: int, cache_dir: Path, refresh=False) -> tuple[dict, dict]:
    cache_dir.mkdir(parents=True, exist_ok=True)
    path = cache_dir / f"{year:04d}-{month:02d}.html"
    url = BASE_URL.format(year=year, month=month)
    today = date.today()
    month_start = date(year, month, 1)
    current_month = (year, month) == (today.year, today.month)
    age_days = max(0, (today - month_start).days)
    ttl = 3600 if current_month else (86400 if age_days <= 30 else 30 * 86400)
    fetched = False
    stale = False
    if refresh or _cache_stale(path, ttl):
        try:
            req = Request(url, headers={"User-Agent": "PT-RIO-ORBIT-calendar-audit/1.0"})
            with urlopen(req, timeout=25) as response:
                downloaded = response.read(8_000_001)
                if len(downloaded) > 8_000_000:
                    raise ValueError("página mensal excede limite de 8 MB")
            path.write_bytes(downloaded)
            fetched = True
        except Exception:
            if not path.is_file():
                raise
            stale = True
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    parsed = parse_month_archive(raw.decode("utf-8", errors="replace"), year, month)
    return parsed, {"url": url, "cache_file": str(path), "sha256": digest,
                    "fetched": fetched, "stale": stale, "cache_age_seconds": _cache_age(path)}


def _fetch_day(day: str, cache_dir: Path, refresh=False) -> tuple[dict, dict]:
    day_dir = cache_dir / "dias"
    day_dir.mkdir(parents=True, exist_ok=True)
    dt = date.fromisoformat(day)
    path = day_dir / f"{day}.html"
    url = BASE_DAY_URL.format(day=dt.strftime("%d-%m-%Y"))
    age_days = max(0, (date.today() - dt).days)
    ttl = 3600 if age_days <= 7 else 30 * 86400
    fetched = False
    stale = False
    if refresh or _cache_stale(path, ttl):
        try:
            req = Request(url, headers={"User-Agent": "PT-RIO-ORBIT-calendar-audit/1.0"})
            with urlopen(req, timeout=25) as response:
                downloaded = response.read(8_000_001)
                if len(downloaded) > 8_000_000:
                    raise ValueError("página diária excede limite de 8 MB")
            path.write_bytes(downloaded)
            fetched = True
        except Exception:
            if not path.is_file():
                raise
            stale = True
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    parsed = parse_day_archive(raw.decode("utf-8", errors="replace"), day)
    return parsed, {"date": day, "url": url, "cache_file": str(path),
                    "sha256": digest, "fetched": fetched, "stale": stale,
                    "cache_age_seconds": _cache_age(path)}


def _iso_date(value):
    text = str(value or "").strip()
    if not text:
        return None
    try:
        if re.fullmatch(r"\d{2}/\d{2}/\d{4}", text):
            return datetime.strptime(text, "%d/%m/%Y").date().isoformat()
        return date.fromisoformat(text[:10]).isoformat()
    except ValueError:
        return None


def _normal_slot(value, day):
    text = str(value or "").strip()
    match = re.search(r"(\d{1,2})\s*[:hH]\s*(\d{2})", text)
    if not match:
        return None
    hour = int(match.group(1))
    if hour == 18 and date.fromisoformat(day).weekday() == 5:
        return "19:00"
    if hour in (9, 11, 14, 16, 18, 19, 21):
        return f"{hour:02d}:00"
    return None


def _enrich_group_zero(findings, cache_dir: Path, refresh=False):
    dates = sorted({d for item in findings if (d := _iso_date(item.get("date")))})
    sources, warnings, daily, meta_by_day = [], [], {}, {}
    total_days = len(dates)
    started = time.time()
    for index, day in enumerate(dates, 1):
        try:
            parsed, meta = _fetch_day(day, cache_dir, refresh=refresh)
            daily[day] = parsed
            sources.append(meta)
            meta_by_day[day] = meta
            if meta.get("stale"):
                warnings.append(f"{day}: página diária indisponível; usando cache antigo")
        except Exception as exc:
            warnings.append(f"{day}: {type(exc).__name__}: {exc}")
            daily[day] = None
        elapsed = time.time() - started
        eta = elapsed * (total_days - index) / max(index, 1)
        print(f"[CALENDARIO] páginas diárias {index}/{total_days} ({100*index/max(total_days,1):.1f}%) ETA {eta:.0f}s", flush=True)

    for item in findings:
        day = _iso_date(item.get("date"))
        slot = _normal_slot(item.get("time"), day) if day else None
        try:
            position = int(item.get("position"))
        except (TypeError, ValueError):
            position = None
        reference = daily.get(day) if day else None
        reference_row = reference["results"].get((slot, position)) if reference is not None and slot and position else None
        informed = str(item.get("informed_group", "")).strip()
        raw_milhar = re.sub(r"\D", "", str(item.get("milhar", "") or ""))
        local_milhar = raw_milhar.zfill(4) if len(raw_milhar) == 4 else raw_milhar
        if reference is None:
            item["reference_state"] = "DAY_PAGE_UNAVAILABLE"
            item["reference_milhar"] = None
            item["reference_group"] = None
            if local_milhar == "0000" and informed == "0":
                item["classification"] = "ambiguous_0000_group_zero"
        elif reference_row is not None:
            item["reference_milhar"] = reference_row["milhar"]
            item["reference_group"] = reference_row["group"]
            item["reference_section"] = reference_row["section"]
            if reference_row.get("derived_group") != reference_row["group"]:
                item["reference_state"] = "SOURCE_PAGE_GROUP_INCONSISTENT"
                item["classification"] = "reference_source_inconsistent"
                item["reason"] = (
                    f"A página diária informa grupo {reference_row['group']} para "
                    f"milhar {reference_row['milhar']}, cujo grupo derivado é "
                    f"{reference_row.get('derived_group')}."
                )
            elif local_milhar != reference_row["milhar"]:
                item["reference_state"] = "RESULT_FOUND"
                item["classification"] = "source_milhar_mismatch"
                item["reason"] = (
                    f"Milhar local {local_milhar} difere da página diária "
                    f"({reference_row['milhar']}, grupo {reference_row['group']})."
                )
            elif informed and informed != str(reference_row["group"]):
                item["reference_state"] = "RESULT_FOUND"
                item["classification"] = "confirmed_group_mismatch"
                item["reason"] = (
                    f"Milhar confere com a página diária, mas grupo informado {informed} "
                    f"difere do grupo publicado {reference_row['group']}."
                )
            else:
                item["reference_state"] = "RESULT_FOUND"
                item["classification"] = "reference_matches"
        else:
            item["reference_milhar"] = None
            item["reference_group"] = None
            if slot in reference["slots"]:
                item["reference_state"] = "NO_RESULT_AT_POSITION"
                if local_milhar == "0000" and informed == "0":
                    item["classification"] = "placeholder_candidate"
                    item["reason"] = "A página diária reconhece a apuração, mas não publica resultado nessa posição; candidato a placeholder, não confirmado como resultado."
                else:
                    item["classification"] = "no_reference_result_at_position"
                    item["reason"] = "A página diária reconhece a apuração, mas não contém resultado para essa posição."
            else:
                item["reference_state"] = "SLOT_NOT_VERIFIED"
                item["classification"] = "reference_unverified_slot"
                item["reason"] = "A página diária não confirma a seção/horário; não classificar como placeholder."
        item["reference_date"] = day
        item["reference_time"] = slot
        item["reference_sha256"] = meta_by_day.get(day, {}).get("sha256")
        item["reference_url"] = BASE_DAY_URL.format(day=date.fromisoformat(day).strftime("%d-%m-%Y")) if day else None
    return sources, warnings


def _group_from_milhar(milhar: str):
    if not re.fullmatch(r"\d{4}", str(milhar or "")):
        return None
    dezena = int(str(milhar)[-2:])
    return 25 if dezena == 0 else (dezena - 1) // 4 + 1


def _read_actual(db_path: Path, start: str, end: str):
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        rows = con.execute(
            "SELECT draw_date,draw_time,position,milhar,grupo "
            "FROM observations WHERE banca='PT-RIO' AND draw_date BETWEEN ? AND ? "
            "ORDER BY draw_date,draw_time,position", (start, end)
        ).fetchall()
        actual = {}
        for day, slot, pos, milhar, group in rows:
            key = (str(day), str(slot))
            actual.setdefault(key, {}).setdefault(int(pos), []).append(
                (str(milhar), int(group) if group is not None else None)
            )
        return actual
    finally:
        con.close()


def _audit_group_zero(db_path: Path):
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    findings = []
    try:
        for row in con.execute(
            "SELECT o.id,o.banca,o.draw_date,o.draw_time,o.position,o.milhar,o.grupo,"
            "r.source_name,r.original_name FROM observations o "
            "LEFT JOIN raw_sources r ON r.id=o.raw_id "
            "WHERE o.banca='PT-RIO' AND (o.grupo=0 OR o.grupo NOT BETWEEN 1 AND 25) ORDER BY o.draw_date,o.draw_time,o.position"
        ):
            expected = _group_from_milhar(row["milhar"])
            findings.append({
                "kind": "stored_group_zero_or_out_of_range",
                "observation_id": row["id"], "banca": row["banca"],
                "date": row["draw_date"], "time": row["draw_time"],
                "position": row["position"], "milhar": row["milhar"],
                "informed_group": row["grupo"], "derived_group": expected,
                "classification": "invalid_milhar" if expected is None
                    else ("informed_zero_with_valid_milhar" if str(row["grupo"]).strip() == "0"
                          else "group_mismatch"),
                "source": row["source_name"], "original_file": row["original_name"],
            })
        rejected = con.execute(
            "SELECT p.raw_id,p.parser_name,p.parser_version,p.run_at,"
            "r.source_name,r.original_name,x.row_number,x.reason,x.row_json "
            "FROM rejected_rows x JOIN parse_runs p ON p.id=x.run_id "
            "LEFT JOIN raw_sources r ON r.id=p.raw_id "
            "WHERE (lower(x.reason) LIKE '%grupo%' OR (lower(x.row_json) LIKE '%0000%' AND lower(x.row_json) LIKE '%grupo%')) AND lower(x.row_json) LIKE '%pt-rio%' "
            "ORDER BY p.run_at,x.row_number"
        )
        for row in rejected:
            try:
                payload = json.loads(row["row_json"])
            except (TypeError, ValueError):
                payload = {}
            milhar = str(payload.get("milhar", payload.get("milhar_resultado", "")) or "").strip()
            informed = payload.get("grupo", "")
            derived = _group_from_milhar(milhar)
            zero = str(informed).strip() == "0"
            findings.append({
                "kind": "rejected_group_row",
                "observation_id": None, "banca": payload.get("banca", ""),
                "date": payload.get("data", payload.get("draw_date", "")),
                "time": payload.get("hora", payload.get("draw_time", "")),
                "position": payload.get("posicao", payload.get("position", "")),
                "milhar": milhar, "informed_group": informed,
                "derived_group": derived,
                "classification": "informed_zero_with_valid_milhar" if zero and derived is not None
                    else ("group_mismatch" if derived is not None else "invalid_or_unparsed"),
                "source": row["source_name"], "original_file": row["original_name"],
                "parser": row["parser_name"], "parser_version": row["parser_version"],
                "parse_run": row["run_at"], "row_number": row["row_number"],
                "reason": row["reason"], "raw_row": row["row_json"],
            })
    finally:
        con.close()
    return findings


def audit(root: Path, output_dir: Path, cache_dir: Path, refresh=False):
    db_path = root / "data" / "store" / "data.db"
    if not db_path.is_file():
        raise FileNotFoundError(f"banco não encontrado: {db_path}")
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        start_s, end_s = con.execute(
            "SELECT MIN(draw_date),MAX(draw_date) FROM observations WHERE banca='PT-RIO'"
        ).fetchone()
    finally:
        con.close()
    if not start_s or not end_s:
        raise ValueError("observations não contém datas para reconstruir o calendário")
    start, end = date.fromisoformat(start_s), date.fromisoformat(end_s)

    months, sources, warnings = {}, [], []
    month_list = list(_month_iter(start, end))
    month_total = len(month_list)
    started = time.time()
    print(f"[CALENDARIO] intervalo {start.isoformat()} a {end.isoformat()} · {month_total} meses", flush=True)
    for index, (year, month) in enumerate(month_list, 1):
        try:
            parsed, meta = _fetch_month(year, month, cache_dir, refresh=refresh)
            months.update(parsed["days"])
            sources.append(meta)
            if meta.get("stale"):
                warnings.append(f"{year:04d}-{month:02d}: página mensal indisponível; usando cache antigo")
        except Exception as exc:
            warnings.append(f"{year:04d}-{month:02d}: {type(exc).__name__}: {exc}")
        elapsed = time.time() - started
        eta = elapsed * (month_total - index) / max(index, 1)
        print(f"[CALENDARIO] meses {index}/{month_total} ({100*index/max(month_total,1):.1f}%) ETA {eta:.0f}s", flush=True)

    actual = _read_actual(db_path, start_s, end_s)
    days = []
    totals = {"expected_draws": 0, "complete_draws": 0, "incomplete_draws": 0,
              "missing_draws": 0, "unexpected_observed_draws": 0, "unverified_days": 0,
              "no_draw_reference_days": 0, "duplicate_positions": 0, "extra_positions": 0}
    for offset in range((end - start).days + 1):
        day = (start.fromordinal(start.toordinal() + offset)).isoformat()
        reference = months.get(day)
        if reference is None:
            totals["unverified_days"] += 1
            observed = []
            for (actual_day, slot), positions in sorted(actual.items()):
                if actual_day == day:
                    observed.append({
                        "time": slot, "reference_label": "referência indisponível",
                        "expected": None, "state": "OBSERVED_REFERENCE_UNVERIFIED",
                        "present_positions": sorted(positions),
                        "missing_positions": [], "invalid_positions": [],
                    })
            days.append({"date": day, "state": "UNVERIFIED_REFERENCE", "slots": observed,
                         "note": "A página mensal de referência não forneceu este dia."})
            continue
        expected = reference["slots"]
        slots = []
        for slot, label in sorted(expected.items()):
            totals["expected_draws"] += 1
            positions = actual.get((day, slot), {})
            present, missing, invalid, duplicates = [], [], [], []
            for p in range(1, 6):
                vals = positions.get(p, [])
                if not vals:
                    missing.append(p)
                elif len(vals) > 1:
                    invalid.append(p)
                    duplicates.append(p)
                else:
                    milhar, group = vals[0]
                    derived = _group_from_milhar(milhar)
                    if derived is None or group != derived:
                        invalid.append(p)
                    else:
                        present.append(p)
            extra_positions = sorted(p for p in positions if p not in (1, 2, 3, 4, 5))
            totals["duplicate_positions"] += len(duplicates)
            totals["extra_positions"] += len(extra_positions)
            if not positions:
                state = "MISSING_DRAW"
                totals["missing_draws"] += 1
            elif missing or invalid or extra_positions:
                state = "INCOMPLETE_OR_CONFLICT"
                totals["incomplete_draws"] += 1
            else:
                state = "COMPLETE_5_PRIZES"
                totals["complete_draws"] += 1
            slots.append({
                "time": slot, "reference_label": label, "expected": True,
                "state": state, "present_positions": present,
                "missing_positions": missing, "invalid_positions": invalid,
                "duplicate_positions": duplicates, "extra_positions": extra_positions,
            })
        for (actual_day, slot), positions in sorted(actual.items()):
            if actual_day == day and slot not in expected:
                slots.append({
                    "time": slot, "reference_label": "observado_no_ORBIT",
                    "expected": False, "state": "UNEXPECTED_OBSERVED",
                    "present_positions": sorted(positions),
                    "missing_positions": [], "invalid_positions": [],
                })
                totals["unexpected_observed_draws"] += 1
        unexpected = any(s["state"] == "UNEXPECTED_OBSERVED" for s in slots)
        if not expected:
            totals["no_draw_reference_days"] += 1
            day_state = "UNEXPECTED_OBSERVATION_ON_NO_DRAW_DAY" if unexpected else "NO_DRAW_IN_REFERENCE"
        elif unexpected:
            day_state = "HAS_UNEXPECTED_OBSERVATION"
        elif any(s["state"] in ("MISSING_DRAW", "INCOMPLETE_OR_CONFLICT") for s in slots):
            day_state = "HAS_COVERAGE_GAP"
        else:
            day_state = "COVERED"
        days.append({
            "date": day, "state": day_state,
            "federal_reference": bool(reference.get("federal_reference")),
            "slots": sorted(slots, key=lambda x: x["time"]),
        })

    # Classificação legal do dia é metadado independente da existência de apuração.
    for day_item in days:
        day_item["holiday"] = classificar_data(day_item["date"])
    totals["national_holiday_days"] = sum(bool(x["holiday"]["national_holiday"]) for x in days)
    totals["federal_point_facultative_days_2026"] = sum(
        bool(x["holiday"]["point_facultative_federal"]) for x in days
    )

    group_zero = _audit_group_zero(db_path)
    group_zero_sources, group_zero_warnings = _enrich_group_zero(group_zero, cache_dir, refresh=refresh)
    warnings.extend(group_zero_warnings)
    output_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "range": {"start": start_s, "end": end_s},
        "reference": SOURCE_NAME,
        "reference_url_pattern": BASE_URL,
        "holiday_calendar": {
            "scope": "feriados nacionais legais e pontos facultativos federais publicados para 2026",
            "sources": [
                "https://www.planalto.gov.br/ccivil_03/leis/l0662.htm",
                "https://www.planalto.gov.br/ccivil_03/leis/l6802.htm",
                "https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2023/lei/l14759.htm",
                "https://www.planalto.gov.br/ccivil_03/leis/l9093.htm",
                "https://www.gov.br/gestao/pt-br/assuntos/noticias/2025/dezembro/confira-o-calendario-oficial-de-feriados-nacionais-e-pontos-facultativos-em-2026/"
            ],
            "note": "Feriados estaduais/municipais não são inferidos. A classificação do dia não bloqueia nem cria horário de apuração."
        },
        "source_months": sources,
        "warnings": warnings,
        "summary": totals,
        "group_zero_reference_sources": group_zero_sources,
        "group_zero_summary": {
            "total_findings": len(group_zero),
            "informed_zero_total": sum(str(x.get("informed_group", "")).strip() == "0" for x in group_zero),
            "stored_zero_total": sum(x["kind"] == "stored_group_zero_or_out_of_range" and str(x.get("informed_group", "")).strip() == "0" for x in group_zero),
            "placeholder_0000": sum(x["classification"] == "placeholder_candidate" for x in group_zero),
            "ambiguous_0000_group_zero": sum(x["classification"] == "ambiguous_0000_group_zero" for x in group_zero),
            "informed_zero_with_valid_milhar": sum(str(x.get("informed_group", "")).strip() == "0" and x.get("derived_group") is not None for x in group_zero),
            "confirmed_group_mismatch": sum(x["classification"] == "confirmed_group_mismatch" for x in group_zero),
            "source_milhar_mismatch": sum(x["classification"] == "source_milhar_mismatch" for x in group_zero),
            "reference_source_inconsistent": sum(x["classification"] == "reference_source_inconsistent" for x in group_zero),
            "reference_unverified": sum(x.get("reference_state") in ("DAY_PAGE_UNAVAILABLE", "SLOT_NOT_VERIFIED") for x in group_zero),
            "group_mismatch": sum(x["classification"] in ("group_mismatch", "confirmed_group_mismatch") for x in group_zero),
            "stored_invalid": sum(x["kind"] == "stored_group_zero_or_out_of_range" for x in group_zero),
        },
        "group_zero_findings": group_zero,
        "days": days,
        "method": [
            "O primeiro prêmio na matriz mensal externa identifica a existência do sorteio.",
            "Cada sorteio esperado deve conter exatamente as posições 1, 2, 3, 4 e 5 em observations, sem duplicidade e com grupo coerente com a milhar.",
            "FEDERAL é referência de calendário e não é incluída como apuração própria PT-RIO.",
            "Datas sem extração na referência não são contadas como sorteios ausentes; o motivo (feriado, suspensão ou ausência de publicação) não é inferido.",
            "Diferenças entre minutos de publicação são normalizadas pelo slot operacional HH:00; PTN de sábado usa 19:00.",
            "O grupo é recalculado a partir da milhar; milhar 0000 é válida e deriva para o grupo 25; grupo 0 informado é cruzado com a página diária antes de ser classificado como placeholder candidato ou divergência.",
            "A consulta ao banco é somente leitura; nenhum arquivo em data/ é escrito."
        ],
    }
    json_path = output_dir / "calendario_historico.json"
    csv_path = output_dir / "calendario_historico.csv"
    with csv_path.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=[
            "date", "time", "expected", "state", "present_positions",
            "missing_positions", "invalid_positions", "duplicate_positions",
            "extra_positions", "reference_label", "national_holiday",
            "point_facultative_federal", "holiday_labels", "holiday_classifications"
        ])
        writer.writeheader()
        for day in days:
            for slot in day["slots"]:
                writer.writerow({
                    "date": day["date"], "time": slot["time"],
                    "expected": slot["expected"], "state": slot["state"],
                    "present_positions": ",".join(map(str, slot["present_positions"])),
                    "missing_positions": ",".join(map(str, slot["missing_positions"])),
                    "invalid_positions": ",".join(map(str, slot["invalid_positions"])),
                    "duplicate_positions": ",".join(map(str, slot.get("duplicate_positions", []))),
                    "extra_positions": ",".join(map(str, slot.get("extra_positions", []))),
                    "reference_label": slot["reference_label"],
                    "national_holiday": day.get("holiday", {}).get("national_holiday", False),
                    "point_facultative_federal": day.get("holiday", {}).get("point_facultative_federal", False),
                    "holiday_labels": " | ".join(day.get("holiday", {}).get("labels", [])),
                    "holiday_classifications": " | ".join(
                        x["classification"] for x in day.get("holiday", {}).get("events", [])
                    ),
                })
    group_zero_csv_path = output_dir / "calendario_grupo_zero.csv"
    group_zero_fields = [
        "kind", "observation_id", "banca", "date", "time", "position", "milhar",
        "informed_group", "derived_group", "classification", "reference_state",
        "reference_date", "reference_time", "reference_milhar", "reference_group",
        "reference_section", "reference_url", "reference_sha256", "source", "original_file", "parser",
        "parser_version", "parse_run", "row_number", "reason", "raw_row",
    ]
    with group_zero_csv_path.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=group_zero_fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(group_zero)
    report["group_zero_csv"] = str(group_zero_csv_path)
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report, json_path, csv_path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".", help="raiz do repositório PT-RIO ORBIT")
    ap.add_argument("--output", default="site", help="pasta dos relatórios derivados")
    ap.add_argument("--cache", default="reports/calendario_referencia", help="cache das páginas mensais e diárias; fora de data/")
    ap.add_argument("--refresh", action="store_true", help="baixa novamente todas as páginas mensais e diárias consultadas")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    output = (root / args.output).resolve()
    cache = (root / args.cache).resolve()
    report, json_path, csv_path = audit(root, output, cache, refresh=args.refresh)
    print(json.dumps({
        "periodo": report["range"],
        "resumo": report["summary"],
        "grupo_zero": report["group_zero_summary"],
        "avisos": report["warnings"],
        "json": str(json_path),
        "csv": str(csv_path),
        "grupo_zero_csv": str(report["group_zero_csv"]),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
