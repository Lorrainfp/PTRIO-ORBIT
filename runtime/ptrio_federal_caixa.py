#!/usr/bin/env python3
"""Coletor independente da Loteria Federal oficial (API interna do Portal CAIXA).

A API JSON nao e documentada como contrato publico; o coletor valida o payload,
preserva cada resposta bruta e nunca usa dados de sites de jogo do bicho como
fonte primaria. Executar: python3 runtime/ptrio_federal_caixa.py . [--backfill-from 1]
"""
from __future__ import annotations
import argparse, hashlib, json, os, re, sys, time, urllib.error, urllib.request
from datetime import datetime
from pathlib import Path

BASE = "https://servicebus2.caixa.gov.br/portaldeloterias/api/federal"
UA = "PT-RIO-ORBIT/1.0 (coleta de resultados oficiais; contato: repositorio publico)"
PAUSE = 1.0
TIMEOUT = 30

def _date(s):
    if not isinstance(s, str): raise ValueError("dataApuracao ausente")
    return datetime.strptime(s, "%d/%m/%Y").date().isoformat()

def normalize(payload, raw_sha256):
    if not isinstance(payload, dict): raise ValueError("payload nao e objeto")
    contest = payload.get("numero")
    if not isinstance(contest, int) or contest < 1: raise ValueError("numero de concurso invalido")
    day = _date(payload.get("dataApuracao"))
    nums = payload.get("listaDezenas")
    if not isinstance(nums, list) or len(nums) != 5:
        nums = payload.get("dezenasSorteadasOrdemSorteio")
    if not isinstance(nums, list) or len(nums) != 5:
        raise ValueError("CAIXA nao retornou exatamente cinco bilhetes")
    out = []
    for pos, value in enumerate(nums, 1):
        ticket = str(value).strip()
        if not re.fullmatch(r"\d{5,6}", ticket):
            raise ValueError(f"bilhete invalido na posicao {pos}: {ticket!r}")
        dezena = int(ticket[-2:])
        grupo = 25 if dezena == 0 else (dezena - 1) // 4 + 1
        out.append({
            "modalidade": "LOTERIA_FEDERAL_OFICIAL",
            "fonte_primaria": "CAIXA_PORTAL_LOTERIAS",
            "fonte_endpoint": "API_INTERNA_CAIXA",
            "concurso": contest, "data": day, "posicao": pos,
            "bilhete": ticket, "milhar": ticket[-4:],
            "centena": ticket[-3:], "dezena": ticket[-2:],
            "grupo_derivado": grupo, "raw_sha256": raw_sha256,
            "tipoJogo": payload.get("tipoJogo", "FEDERAL"),
        })
    return out

def _request(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Accept": "application/json, text/plain, */*",
        "Referer": "https://loterias.caixa.gov.br/",
    })
    with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
        raw = response.read(2 * 1024 * 1024 + 1)
    if len(raw) > 2 * 1024 * 1024: raise ValueError("resposta CAIXA excede 2 MiB")
    return raw, json.loads(raw.decode("utf-8-sig"))

def _append_jsonl(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                x=json.loads(line); existing[(int(x["concurso"]),int(x["posicao"]))]=x
            except Exception: continue
    add=[]
    for x in records:
        key=(x["concurso"],x["posicao"])
        old=existing.get(key)
        if old:
            if old.get("bilhete") != x["bilhete"] or old.get("data") != x["data"]:
                raise ValueError(f"conflito imutavel no concurso {key[0]} posicao {key[1]}")
            continue
        add.append(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")))
        existing[key]=x
    if add:
        with path.open("a",encoding="utf-8") as f:
            f.write("\n".join(add)+"\n"); f.flush(); os.fsync(f.fileno())
    return len(add)

def _first_missing_contest(dataset, latest_n):
    positions={}
    if dataset.is_file() and not dataset.is_symlink():
        for line in dataset.read_text(encoding="utf-8").splitlines():
            try:
                row=json.loads(line)
                positions.setdefault(int(row["concurso"]),set()).add(int(row["posicao"]))
            except Exception: continue
    for n in range(1,latest_n+1):
        if positions.get(n,set()) != {1,2,3,4,5}: return n
    return latest_n


def collect(root, backfill_from=None, batch_size=1, pause=PAUSE, resume=False):
    root=Path(root).resolve()
    rawdir=root/"data"/"raw_federal_caixa"
    dataset=root/"data"/"store"/"federal_caixa_dataset.jsonl"
    rawdir.mkdir(parents=True,exist_ok=True)
    latest_raw, latest = _request(BASE)
    latest_sha=hashlib.sha256(latest_raw).hexdigest()
    latest_rows=normalize(latest,latest_sha)
    latest_n=latest_rows[0]["concurso"]
    if resume:
        start=_first_missing_contest(dataset,latest_n)
        targets=list(range(start,min(latest_n,start+max(1,int(batch_size))-1)+1))
    elif backfill_from is None:
        targets=[latest_n]
    else:
        start=max(1,int(backfill_from))
        targets=list(range(start,min(latest_n,start+max(1,int(batch_size))-1)+1))
    saved=0; errors=[]
    for i,n in enumerate(targets):
        if i and pause: time.sleep(pause)
        if n==latest_n:
            raw,payload=latest_raw,latest
        else:
            try: raw,payload=_request(f"{BASE}/{n}")
            except urllib.error.HTTPError as e:
                errors.append({"concurso":n,"erro":f"HTTP {e.code}"})
                continue
        sha=hashlib.sha256(raw).hexdigest()
        raw_path=rawdir/f"{n:06d}-{sha[:12]}.json"
        if not raw_path.exists():
            fd=os.open(raw_path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
            with os.fdopen(fd,"wb") as f: f.write(raw); f.flush(); os.fsync(f.fileno())
            os.chmod(raw_path,0o400)
        rows=normalize(payload,sha)
        if rows[0]["concurso"] != n:
            raise ValueError(f"endpoint {n} retornou concurso {rows[0]['concurso']}")
        saved += _append_jsonl(dataset,rows)
    return {"ultimo_concurso":latest_n,"lote_consultado":len(targets),
            "registros_novos":saved,"erros":errors,"dataset":str(dataset),"raw_dir":str(rawdir)}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--backfill-from",type=int,default=None,
                    help="primeiro concurso do lote; omita para atualizar somente o ultimo")
    ap.add_argument("--batch-size",type=int,default=1)\n    ap.add_argument("--resume",action="store_true",help="retoma do primeiro concurso ausente, iniciando no 1")
    ap.add_argument("--pause",type=float,default=PAUSE)
    a=ap.parse_args()
    if a.resume and a.backfill_from is not None: ap.error("--resume e --backfill-from sao mutuamente exclusivos")\n    result=collect(a.root,a.backfill_from,a.batch_size,max(0,a.pause),a.resume)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if result["erros"]: return 2
    return 0
if __name__=="__main__": raise SystemExit(main())
