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

def _official_schedule(day_iso: str) -> dict:
    """Horário oficial conhecido por vigência; exceções ficam sem horário presumido."""
    d = date.fromisoformat(day_iso)
    wd = d.weekday()  # Monday=0
    if d < date(2025, 11, 3):
        if wd in (2, 5):
            return {"horario_oficial": "19:00", "agenda_status": "REGRA_CAIXA_VIGENTE"}
    elif d < date(2026, 7, 19):
        if wd in (2, 5):
            return {"horario_oficial": "20:00", "agenda_status": "REGRA_CAIXA_VIGENTE"}
    else:
        if wd == 2:
            return {"horario_oficial": "20:00", "agenda_status": "REGRA_CAIXA_VIGENTE"}
        if wd == 6:
            return {"horario_oficial": "11:00", "agenda_status": "REGRA_CAIXA_VIGENTE"}
    return {"horario_oficial": None, "agenda_status": "EXCECAO_OU_CALENDARIO_NAO_HOMOLOGADO"}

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
                "agenda_status": schedule["agenda_status"],
                "horario_pt_rio": "FEDERAL" if schedule["horario_oficial"] else None,
                "horario_tipo": "SORTEIO_CAIXA",
            })
    return rows

def fetch_federal_history(start: int, end: int | None, out: Path, raw_dir: Path,
                          pause: float = 0.18, limit: int = 5000) -> dict:
    out = Path(out); raw_dir = Path(raw_dir)
    out.parent.mkdir(parents=True, exist_ok=True); raw_dir.mkdir(parents=True, exist_ok=True)
    latest_raw, latest = _get_json(BASE)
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
            raw_path=raw_dir/f"{contest}.json"
            if raw_path.exists() and hashlib.sha256(raw_path.read_bytes()).hexdigest()!=digest:
                raise RuntimeError(f"Resposta histórica mudou para o concurso {contest}; original preservado")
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
    return {"source":"CAIXA","start":first,"end":last,"latest_caixa":latest_n,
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
