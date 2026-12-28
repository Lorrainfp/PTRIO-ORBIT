"""PT-RIO laboratorio V1 - comandos. TESTE / NAO HOMOLOGADO. Sem rede (a coleta e outro programa).

Uso: ptrio_ciclo.py PIPE_RT PARSERS_RT STORE_ROOT LAB_ROOT RAW_BASE COMANDO [args]
Comandos: init | atualizar | pontuar | backtest | prever (proximo | AAAA-MM-DD HH:00) | relatorio SAIDA.html
          | status | verificar | ciclo SAIDA.html
"""
import glob, json, sqlite3, sys
from datetime import date, datetime, timedelta
from pathlib import Path
sys.dont_write_bytecode = True

pipe_rt, par_rt, store_root, lab_root, raw_base, cmd, *args = sys.argv[1:]
sys.path.insert(0, pipe_rt)
sys.path.insert(0, par_rt)
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ptrio_data import DataStore
from ptrio_parsers import PARSERS
from ptrio_lab_core import SLOTS, TARGETS, TNAME, DEFAULT_K, PREDICTORS, LabRefusal, chance, fmt_picks, load_draws
from ptrio_lab import Lab
from ptrio_lab_report import report_html

SOURCES = [
    ("RESULTADO_FACIL", [raw_base + "/VALIDACAO_PARSER/*/*.html", raw_base + "/VALIDACAO_FORMULAS_6O_7O/*/*.html",
                         raw_base + "/COLETA_AUTOMATICA/RESULTADO_FACIL/*/*.html"]),
    ("JB_PREMIADO", [raw_base + "/CONFRONTO_EXTERNO/*/*/JBPREMIADO.html"]),
    ("PIXNOBICHO", [raw_base + "/CONFRONTO_EXTERNO/*/*/PIXNOBICHO.html", raw_base + "/COLETA_AUTOMATICA/PIXNOBICHO/*/*.html"]),
    ("OJOGODOBICHO", [raw_base + "/COLETA_AUTOMATICA/OJOGODOBICHO/*/*.html"]),
]
store, lab = DataStore(store_root), Lab(lab_root)
if cmd != "init":
    store.ensure_views()


def salvar_dataset_desconhecida(raw_id, source, path, rows):
    """Preserva coluna FED de fonte terceira como indice DESCONHECIDO; nao e Federal oficial CAIXA."""
    if not rows:
        return 0
    dest = store.root / "desconhecida_dataset.jsonl"
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_symlink():
        raise ValueError("Dataset desconhecido simbolico: escrita recusada.")
    seen = set()
    if dest.is_file() and not dest.is_symlink():
        for line in dest.read_text(encoding="utf-8").splitlines():
            try:
                old = json.loads(line)
                seen.add((old.get("data"), old.get("posicao"), old.get("milhar"), old.get("grupo"), old.get("source_name", old.get("source"))))
            except (ValueError, TypeError):
                continue
    novos = []
    for row in rows:
        key = (row.get("data"), row.get("posicao"), row.get("milhar"), row.get("grupo"), str(source))
        if key in seen:
            continue
        item = dict(row)
        item.update({"raw_id": int(raw_id), "source_name": str(source),
                     "captured_file": Path(path).name})
        novos.append(json.dumps(item, ensure_ascii=False, sort_keys=True))
        seen.add(key)
    if novos:
        with dest.open("a", encoding="utf-8") as fh:
            fh.write("\n".join(novos) + "\n")
    return len(novos)


def atualizar():
    """Importa raws novos e recupera raws ja armazenados que ainda nao tiveram parser."""
    con = sqlite3.connect(f"file:{store.db}?mode=ro", uri=True)
    done = {r[0] for r in con.execute("SELECT DISTINCT raw_id FROM parse_runs")}
    con.close()
    novos = linhas = div = vazios = falhas = sem_parser = unknown_added = 0

    def processar(rid, source, path, parser, name):
        nonlocal novos, linhas, div, vazios, falhas, unknown_added
        try:
            out = parser(Path(path).read_text(encoding="utf-8", errors="replace"))
            if not isinstance(out, dict) or not isinstance(out.get("rows"), list):
                raise ValueError("parser retornou estrutura invalida")
            if not out["rows"]:
                vazios += 1
            res = store.import_rows(rid, out["rows"], name, "1")
            unknown_added += salvar_dataset_desconhecida(rid, source, path, out.get("federal_rows", []))
            done.add(rid)
            novos += 1
            linhas += res["ok"]
            div += res["divergences"]
        except Exception as e:
            falhas += 1
            print(f"ERRO_PARSER raw_id={rid} fonte={source} arquivo={Path(path).name}: {type(e).__name__}: {e}")

    # Caminho normal: arquivos ainda presentes na arvore de coleta.
    for source, pats in SOURCES:
        name, parser = PARSERS[source]
        for f in sorted({x for p in pats for x in glob.glob(p)}):
            rid, sha, _ = store.ingest_raw(f, source)
            if rid in done:
                if source == "OJOGODOBICHO":
                    try:
                        out = parser(Path(f).read_text(encoding="utf-8", errors="replace"))
                        unknown_added += salvar_dataset_desconhecida(rid, source, f, out.get("federal_rows", []))
                    except Exception as e:
                        falhas += 1
                        print(f"ERRO_FEDERAL raw_id={rid} arquivo={Path(f).name}: {type(e).__name__}: {e}")
                continue
            processar(rid, source, f, parser, name)

    # Recuperacao: raws ja registrados no SQLite, mas fora da arvore raw_in.
    con = sqlite3.connect(f"file:{store.db}?mode=ro", uri=True)
    pendentes = con.execute(
        "SELECT id,source_name,stored_rel FROM raw_sources "
        "WHERE id NOT IN (SELECT raw_id FROM parse_runs) ORDER BY id"
    ).fetchall()
    con.close()
    for rid, source, rel in pendentes:
        if rid in done:
            continue
        spec = PARSERS.get(source)
        if spec is None:
            sem_parser += 1
            continue
        name, parser = spec
        rel_path = Path(str(rel or ""))
        if rel_path.is_absolute() or ".." in rel_path.parts:
            falhas += 1
            print(f"ERRO_RAW_PATH raw_id={rid} caminho_invalido={rel}")
            continue
        raw_path = store.root / rel_path
        if raw_path.is_symlink() or not raw_path.is_file():
            falhas += 1
            print(f"ERRO_RAW_AUSENTE raw_id={rid} caminho={raw_path}")
            continue
        processar(rid, source, raw_path, parser, name)

    return {
        "documentos_novos": novos, "linhas_novas": linhas,
        "divergencias_novas": div, "sem_tabelas": vazios,
        "falhas_parser": falhas, "fontes_sem_parser": sem_parser,
        "registros_desconhecidos_novos": unknown_added,
    }


def proximo(now):
    for s in SLOTS:
        if datetime.strptime(f"{now:%Y-%m-%d} {s}", "%Y-%m-%d %H:%M") > now:
            return now.strftime("%Y-%m-%d"), s
    return (now + timedelta(days=1)).strftime("%Y-%m-%d"), SLOTS[0]


def prever(a):
    d, s = proximo(datetime.now()) if (not a or a[0] == "proximo") else (a[0], a[1] if len(a) > 1 else "")
    try:
        picks, created = lab.prever(store.db, d, s, DEFAULT_K)
    except LabRefusal as e:
        print(f"PALPITE RECUSADO para {d} {s}: {e}")
        return 2
    print(f"PALPITES para {d} {s} (k={DEFAULT_K} grupos){'  [registrados agora no livro-razao]' if created else '  [ja estavam registrados]'}")
    for tg in TARGETS:
        target_k = 2 if tg == "TODOS" else DEFAULT_K
        print(f"\n alvo {tg} = {TNAME[tg]}   |   k={target_k} grupos   |   acerto por ACASO: {100 * chance(tg, target_k):.1f}%")
        for name in PREDICTORS:
            tag = "  (controle aleatorio)" if name == "random_v1" else ""
            print(f"   {name:18} -> {fmt_picks(picks[(name, tg)])}{tag}")
    rows = lab.summary()
    best = [r for r in rows if r["verdict"].startswith(("ACIMA", "candidato"))]
    print("\nEVIDENCIA: " + (", ".join(f"{r['predictor']}/{r['target']} ({r['mode']})" for r in best) if best else
          "nenhuma estrategia supera o acaso (corrigido por multiplas comparacoes). Estes grupos tem a mesma chance de qualquer outro."))
    return 0


def status():
    draws, skipped = load_draws(store.db)
    last = draws[-1] if draws else None
    lag = (date.today() - date.fromisoformat(last[0])).days if last else None
    rep, ver = store.report(), lab.verify()
    print(f"dados: {len(draws)} sorteios completos, ultimo {last[0] + ' ' + last[1] if last else '-'}"
          f" (defasagem {lag} dias), {skipped} ignorados | divergencias abertas: {rep['divergencias_abertas']}")
    print(f"store: {'OK' if store.verify()['ok'] else 'PROBLEMAS'} | livro-razao: {'OK' if ver['ok'] else ver['problems']}")


def write_report(out):
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(report_html(lab, store.db), encoding="utf-8")
    print("relatorio:", out)


if cmd == "init":
    lab.initialize()
    print("laboratorio criado:", lab_root)
elif cmd == "atualizar":
    resultado = atualizar()
    print("atualizar:", resultado)
    sys.exit(1 if resultado["falhas_parser"] else 0)
elif cmd == "pontuar":
    print("pontuar:", lab.pontuar(store.db))
elif cmd == "backtest":
    print("backtest:", lab.backtest(store.db))
elif cmd == "prever":
    sys.exit(prever(args))
elif cmd == "relatorio":
    write_report(args[0])
elif cmd == "status":
    status()
elif cmd == "verificar":
    v = lab.verify()
    print("livro-razao:", "OK" if v["ok"] else v["problems"])
    sys.exit(0 if v["ok"] else 1)
elif cmd == "ciclo":
    resultado = atualizar()
    print("atualizar:", resultado)
    if resultado["falhas_parser"]:
        sys.exit(1)
    print("backtest:", lab.backtest(store.db))
    print("pontuar:", lab.pontuar(store.db))
    write_report(args[0])
    status()
    rows = lab.summary()
    for tg in TARGETS:
        for r in [x for x in rows if x["mode"] == "BACKTEST" and x["target"] == tg]:
            print(f"  backtest {tg} {r['predictor']:18} n={r['n']:4} acerto={100 * r['rate']:5.1f}% acaso={100 * r['chance']:5.1f}% p={r['p']:.3f} {r['verdict']}")
else:
    print(__doc__)
    sys.exit(2)
