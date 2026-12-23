#!/usr/bin/env python3
import hashlib
import os
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forense


class ForenseTest(unittest.TestCase):
    def test_group_mapping(self):
        self.assertEqual(forense.grupo_calculado("1086"), 22)
        self.assertEqual(forense.grupo_calculado("8374"), 19)
        self.assertEqual(forense.grupo_calculado("0000"), 25)
        self.assertEqual(forense.grupo_calculado("0001"), 1)

    def test_read_only_audit_and_html_evidence(self):
        with tempfile.TemporaryDirectory() as root:
            store = os.path.join(root, "data", "store")
            rawdir = os.path.join(store, "raw")
            os.makedirs(rawdir)
            db = os.path.join(store, "data.db")
            con = sqlite3.connect(db)
            con.executescript("""
                CREATE TABLE raw_sources(
                    id INTEGER PRIMARY KEY, source_name TEXT, original_name TEXT,
                    sha256 TEXT, stored_rel TEXT
                );
                CREATE TABLE observations(
                    id INTEGER PRIMARY KEY, draw_date TEXT, draw_time TEXT,
                    position INTEGER, milhar TEXT, grupo INTEGER, banca TEXT,
                    run_id INTEGER, raw_id INTEGER
                );
                CREATE TABLE parse_runs(
                    id INTEGER PRIMARY KEY, raw_id INTEGER, parser_name TEXT,
                    parser_version TEXT, run_at INTEGER, rows_total INTEGER,
                    rows_ok INTEGER, rows_rejected INTEGER
                );
                CREATE TABLE rejected_rows(
                    id INTEGER PRIMARY KEY, run_id INTEGER, row_number INTEGER,
                    reason TEXT, row_json TEXT
                );
            """)
            captures = [
                ("OJOGODOBICHO", "20261220T052925Z.html", "1086", 22, 64),
                ("OJOGODOBICHO", "20261220T193815Z.html", "8374", 19, 73),
                ("RESULTADO_FACIL", "20261221T024441Z.html", "8374", 19, 86),
                ("BANCA_TESTE", "20261221T024500Z.html", "1086", 22, 87),
            ]
            for i, (source, name, milhar, group, run) in enumerate(captures, 1):
                rel = "raw/" + str(i) + ".html"
                payload = ("<html><body>Resultado " + milhar + "</body></html>").encode()
                with open(os.path.join(store, rel), "wb") as f:
                    f.write(payload)
                sha = hashlib.sha256(payload).hexdigest()
                con.execute(
                    "INSERT INTO raw_sources VALUES(?,?,?,?,?)",
                    (i, source, name, sha, rel),
                )
                banca = "BANCA_TESTE" if source == "BANCA_TESTE" else "PT-RIO"
                con.execute(
                    "INSERT INTO observations(draw_date,draw_time,position,milhar,grupo,banca,run_id,raw_id) "
                    "VALUES(?,?,?,?,?,?,?,?)",
                    ("2026-12-20", "09:00", 1, milhar, group, banca, run, i),
                )
            con.execute("INSERT INTO parse_runs VALUES(1,1,'TEST','1',100,2,1,1)")
            con.execute("INSERT INTO rejected_rows VALUES(?,?,?,?,?)",
                        (1, 1, 2, "grupo_invalido", '{"grupo":99}'))
            # Um raw simbolico deve ser detectado, nunca seguido.
            target = os.path.join(store, "raw", "1.html")
            link = os.path.join(store, "raw", "5.html")
            os.symlink(target, link)
            with open(target, "rb") as fh:
                payload = fh.read()
            sha = hashlib.sha256(payload).hexdigest()
            con.execute("INSERT INTO raw_sources VALUES(?,?,?,?,?)",
                        (5, "OJOGODOBICHO", "20261221T030000Z.html", sha, "raw/5.html"))
            con.execute(
                "INSERT INTO observations(draw_date,draw_time,position,milhar,grupo,banca,run_id,raw_id) "
                "VALUES(?,?,?,?,?,?,?,?)",
                ("2026-12-21", "09:00", 1, "1086", 22, "PT-RIO", 88, 5),
            )
            con.commit()
            con.close()

            before = sqlite3.connect(db).execute("SELECT COUNT(*) FROM observations").fetchone()[0]
            report = forense.audit(root)
            self.assertEqual(report["summary"]["observations"], 5)
            self.assertEqual(report["summary"]["events"], 3)
            self.assertEqual(report["summary"]["divergent_events"], 1)
            self.assertEqual(report["summary"]["raw_files"], 5)
            self.assertEqual(report["summary"]["raw_symlink_files"], 1)
            self.assertEqual(report["summary"]["raw_unreferenced_files"], 0)
            self.assertEqual(report["summary"]["raw_without_parse_run"], 4)
            self.assertEqual(report["summary"]["parse_rows_rejected"], 1)
            self.assertEqual(len(report["rejected_rows"]), 1)
            self.assertEqual(report["rejected_rows"][0]["reason"], "grupo_invalido")
            self.assertEqual(report["summary"]["repeated_observations"], 1)
            self.assertEqual(report["summary"]["same_source_conflicts"], 1)
            self.assertEqual(report["summary"]["raw_missing_files"], 0)
            self.assertEqual(report["summary"]["hash_mismatch_files"], 0)
            self.assertEqual(report["summary"]["milhar_not_found_observations"], 0)
            self.assertEqual(report["summary"]["group_mismatch_observations"], 0)
            self.assertTrue(all(x["hash_ok"] for e in report["events"] for x in e["observations"] if not x["raw_symlink"]))
            symlink = next(x for x in report["raw_file_details"] if x["raw_id"] == 5)
            self.assertTrue(symlink["raw_symlink"])
            self.assertEqual(symlink["read_error"], "symlink recusado")
            _, html_path = forense.gerar(root)
            self.assertTrue(os.path.isfile(html_path))
            with open(html_path, encoding="utf-8") as fh:
                self.assertIn("grupo_invalido", fh.read())
            after = sqlite3.connect(db).execute("SELECT COUNT(*) FROM observations").fetchone()[0]
            self.assertEqual(before, after)


    def test_zero_row_diagnostic_distinguishes_result_label_without_rows(self):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "runtime"))
            parser = os.path.join(root, "runtime", "ptrio_parsers.py")
            with open(parser, "w", encoding="utf-8") as fh:
                fh.write("\"\"\"PT-RIO parsers versionados (V1). Somente stdlib. Leem HTML LOCAL ja preservado.\n\nConvencoes (decididas a partir das paginas reais inspecionadas em 11/2026):\n- banca = \"PT-RIO\" (RJ). O sorteio e identificado pelo SLOT horario (hora cheia, \"HH:00\").\n  Os sites divergem nos minutos (ex.: 16:00 no Resultado Facil, 16:20 no JB Premiado, \"16h\" no PixNoBicho),\n  por isso o horario exato divulgado NAO e usado como chave; os rotulos originais ficam em `labels`.\n- So posicoes 1..5 viram observacoes. 6o (\"soma\") e 7o (\"multiplicacao\") sao campos CALCULADOS pelo\n  proprio site: ficam em `derived` apenas como conferencia de leitura, nunca como resultado de sorteio.\n- Colunas/tabelas da Loteria Federal sao ignoradas.\n\"\"\"\nfrom __future__ import annotations\n\nimport re\nfrom datetime import datetime\nfrom html.parser import HTMLParser\n\nBANCA = \"PT-RIO\"\nPOS = re.compile(r\"^\\s*(\\d{1,2})\\s*\\u00ba\")\n\n\nclass _Doc(HTMLParser):\n    \"\"\"Fluxo ordenado: ('text', s) fora de tabelas e ('table', attrs, linhas).\"\"\"\n\n    def __init__(self):\n        super().__init__(convert_charrefs=True)\n        self.items, self._skip, self._depth = [], 0, 0\n        self._rows = self._attrs = self._cell = None\n\n    def handle_starttag(self, tag, attrs):\n        if tag in (\"script\", \"style\"):\n            self._skip += 1\n            return\n        if tag == \"table\":\n            self._depth += 1\n            if self._depth == 1:\n                self._rows, self._attrs = [], dict(attrs)\n            return\n        if self._depth == 1:\n            if tag == \"tr\":\n                self._rows.append([])\n            elif tag in (\"td\", \"th\") and self._rows:\n                self._cell = []\n            elif tag == \"br\" and self._cell is not None:\n                self._cell.append(\" \")\n\n    def handle_endtag(self, tag):\n        if tag in (\"script\", \"style\"):\n            if self._skip:\n                self._skip -= 1\n            return\n        if tag in (\"td\", \"th\") and self._cell is not None and self._depth == 1 and self._rows:\n            self._rows[-1].append(\" \".join(\"\".join(self._cell).split()))\n            self._cell = None\n        elif tag == \"table\" and self._depth:\n            self._depth -= 1\n            if self._depth == 0:\n                self.items.append((\"table\", self._attrs, self._rows))\n                self._rows = None\n\n    def handle_data(self, data):\n        if self._skip:\n            return\n        if self._depth == 0:\n            t = \" \".join(data.split())\n            if t:\n                self.items.append((\"text\", t))\n        elif self._depth == 1 and self._cell is not None:\n            self._cell.append(data)\n\n\ndef _items(html: str):\n    p = _Doc()\n    p.feed(html)\n    p.close()\n    return p.items\n\n\ndef _row(data, slot, pos, milhar, grupo):\n    return {\"banca\": BANCA, \"data\": data, \"hora\": slot, \"posicao\": pos,\n            \"milhar\": milhar, \"grupo\": grupo, \"praca\": \"RJ\"}\n\n\ndef _slot(hh) -> str:\n    return f\"{int(hh):02d}:00\"\n\n\n# ---------------- Resultado Facil ----------------\nRF_HEAD = re.compile(\n    r\"PT-RIO,\\s*RJ,\\s*(\\d{1,2}):(\\d{2}),\\s*(.+?)\\s*[-\\u2013\\u2014]\\s*Resultado do dia\\s*(\\d{2}/\\d{2}/\\d{4})\")\n\n\ndef parse_resultado_facil(html: str) -> dict:\n    rows, derived, labels, ignored = [], [], [], 0\n    head = None\n    for it in _items(html):\n        if it[0] == \"text\":\n            m = RF_HEAD.search(it[1])\n            if m:\n                head = m\n            continue\n        trs = it[2]\n        if not (trs and len(trs[0]) >= 3 and \"milhar\" in trs[0][1].lower()):\n            continue\n        if head is None:\n            ignored += 1\n            continue\n        hh, mm, name, dt = head.group(1), head.group(2), head.group(3).strip(), head.group(4)\n        slot = _slot(hh)\n        labels.append({\"data\": dt, \"slot\": slot, \"rotulo\": f\"{int(hh):02d}:{mm}\", \"nome\": name})\n        vals = {}\n        for r in trs[1:]:\n            m = POS.match(r[0]) if r else None\n            if not m or len(r) < 2:\n                continue\n            pos = int(m.group(1))\n            if 1 <= pos <= 5:\n                rows.append(_row(dt, slot, pos, r[1], r[2] if len(r) > 2 else \"\"))\n                vals[pos] = r[1]\n            elif pos in (6, 7):\n                vals[pos] = r[1]\n        derived.append({\"data\": dt, \"slot\": slot, \"v\": vals})\n        head = None\n    return {\"rows\": rows, \"derived\": derived, \"labels\": labels, \"ignored_tables\": ignored}\n\n\n# ---------------- JB Premiado ----------------\nJB_COL = re.compile(r\"-RIO\\s*(\\d{1,2}):(\\d{2})\", re.I)\nJB_CELL = re.compile(r\"^\\s*(\\d{3,4})\\s*-\\s*(\\d{1,2})\")\nDATE_ONLY = re.compile(r\"^\\d{2}/\\d{2}/\\d{4}$\")\n\n\ndef parse_jbpremiado(html: str) -> dict:\n    rows, derived, labels, ignored = [], [], [], 0\n    last_date = None\n    for it in _items(html):\n        if it[0] == \"text\":\n            if DATE_ONLY.match(it[1]):\n                last_date = it[1]\n            continue\n        attrs, trs = it[1], it[2]\n        if \"site-resultados-tabela\" not in (attrs.get(\"class\") or \"\"):\n            continue\n        if not trs or last_date is None:\n            ignored += 1\n            continue\n        cols = []\n        for j, h in enumerate(trs[0][1:], 1):\n            m = JB_COL.search(h)\n            if m and \"FEDERAL\" not in h.upper():\n                cols.append((j, m.group(1), m.group(2)))\n            else:\n                ignored += 1\n        vals = {c[0]: {} for c in cols}\n        for j, hh, mm in cols:\n            labels.append({\"data\": last_date, \"slot\": _slot(hh), \"rotulo\": f\"{int(hh):02d}:{mm}\",\n                           \"nome\": trs[0][j]})\n        for r in trs[1:]:\n            m = POS.match(r[0]) if r else None\n            if not m:\n                continue\n            pos = int(m.group(1))\n            for j, hh, mm in cols:\n                cell = r[j].strip() if j < len(r) else \"\"\n                if not cell or cell in (\"-\", \"\\u2014\"):\n                    continue\n                mc = JB_CELL.match(cell)\n                if 1 <= pos <= 5:\n                    rows.append(_row(last_date, _slot(hh), pos,\n                                     mc.group(1) if mc else cell, mc.group(2) if mc else \"\"))\n                    vals[j][pos] = mc.group(1) if mc else cell\n                elif pos in (6, 7):\n                    vals[j][pos] = mc.group(1) if mc else cell\n        for j, hh, mm in cols:\n            derived.append({\"data\": last_date, \"slot\": _slot(hh), \"v\": vals[j]})\n    return {\"rows\": rows, \"derived\": derived, \"labels\": labels, \"ignored_tables\": ignored}\n\n\n# ---------------- PixNoBicho ----------------\nPIX_HEAD = re.compile(r\"Deu no poste das\\s*(\\d{1,2})\\s*h\\b.*?PT Rio\\s*(\\d{2}/\\d{2}/\\d{4})\", re.I)\n\n\ndef parse_pixnobicho(html: str) -> dict:\n    rows, labels, ignored = [], [], 0\n    head = None\n    for it in _items(html):\n        if it[0] == \"text\":\n            m = PIX_HEAD.search(it[1])\n            if m:\n                head = m\n            continue\n        trs = it[2]\n        if not (trs and len(trs[0]) >= 3 and \"milhar\" in trs[0][1].lower()):\n            continue\n        if head is None:\n            ignored += 1\n            continue\n        hh, dt = head.group(1), head.group(2)\n        slot = _slot(hh)\n        labels.append({\"data\": dt, \"slot\": slot, \"rotulo\": f\"{int(hh):02d}h\", \"nome\": \"Deu no poste\"})\n        for r in trs[1:]:\n            m = POS.match(r[0]) if r else None\n            if not m or len(r) < 2:\n                continue\n            pos = int(m.group(1))\n            if 1 <= pos <= 5:\n                rows.append(_row(dt, slot, pos, r[1], r[2] if len(r) > 2 else \"\"))\n        head = None\n    return {\"rows\": rows, \"derived\": [], \"labels\": labels, \"ignored_tables\": ignored}\n\n\n\n\n# ---------------- OJOGODOBICHO ----------------\n# PPT=09:00  PTM=11:00  PT=14:00  PTV=16:00  PTN=18:00\n# FED (Loteria Federal) ignorada; Coruja (21:00) em outra tabela.\nOJOGO_COLS = {\"PPT\": \"09:00\", \"PTM\": \"11:00\", \"PT\": \"14:00\", \"PTV\": \"16:00\", \"PTN\": \"18:00\"}\nOJOGO_CELL = re.compile(r\"^\\s*(\\d{4})\\s*-\\s*(\\d{1,2})\\s*$\")\nOJOGO_DATE = re.compile(r\"\\b(\\d{2}/\\d{2}/\\d{4})\\b\")\n\n\ndef _pos_int(s):\n    if not s:\n        return None\n    m = POS.match(s)\n    if m:\n        return int(m.group(1))\n    s = s.strip() if isinstance(s, str) else \"\"\n    if s.isdigit() and 1 <= int(s) <= 7:\n        return int(s)\n    return None\n\n\ndef parse_ojogodobicho(html: str) -> dict:\n    meses = (\"janeiro\", \"fevereiro\", \"mar\\u00e7o\", \"abril\", \"maio\", \"junho\", \"julho\",\n             \"agosto\", \"setembro\", \"outubro\", \"novembro\", \"dezembro\")\n    longa = re.compile(r\"(\\d{1,2})\\s+de\\s+(%s)\\s+de\\s+(\\d{4})\" % \"|\".join(meses), re.I)\n    rows, labels, ignored = [], [], 0\n    for bloco in re.findall(r\"<table\\b.*?</table>\", html, re.I | re.S):\n        cap = re.search(r\"<caption\\b[^>]*>(.*?)</caption>\", bloco, re.I | re.S)\n        data = longa.search(\" \".join(cap.group(1).split())) if cap else None\n        trs = next((it[2] for it in _items(bloco) if it[0] == \"table\"), [])\n        if not data or not trs:\n            ignored += 1\n            continue\n        d, mes, ano = data.groups()\n        dt = f\"{int(d):02d}/{meses.index(mes.lower()) + 1:02d}/{ano}\"\n        dia_semana = datetime.strptime(dt, \"%d/%m/%Y\").weekday()\n        ptn_slot = \"19:00\" if dia_semana == 5 else \"18:00\"\n        cols = {\n            j: (ptn_slot if c.strip().upper() == \"PTN\" else OJOGO_COLS[c.strip().upper()])\n            for j, c in enumerate(trs[0])\n            if c.strip().upper() in OJOGO_COLS\n        }\n        if not cols:\n            ignored += 1\n            continue\n        for j, slot in cols.items():\n            labels.append({\"data\": dt, \"slot\": slot, \"rotulo\": slot, \"nome\": trs[0][j].strip()})\n        for r in trs[1:]:\n            if len(r) != len(trs[0]):\n                continue\n            pos = _pos_int(r[0])\n            if pos is None or not 1 <= pos <= 5:\n                continue\n            for j, slot in cols.items():\n                mc = OJOGO_CELL.match(r[j])\n                if mc and mc.group(1) != \"0000\":\n                    rows.append(_row(dt, slot, pos, mc.group(1), mc.group(2)))\n    return {\"rows\": rows, \"derived\": [], \"labels\": labels, \"ignored_tables\": ignored}\n\n\nPARSERS = {\n    \"RESULTADO_FACIL\": (\"rf_v1\", parse_resultado_facil),\n    \"JB_PREMIADO\": (\"jb_v1\", parse_jbpremiado),\n    \"PIXNOBICHO\": (\"pix_v1\", parse_pixnobicho),\n    \"OJOGODOBICHO\": (\"ojogo_v1\", parse_ojogodobicho),\n}\n\n\ndef soma_check(derived):\n    \"\"\"Conferencia de leitura: 6o do site == soma dos 5 primeiros mod 10000. Retorna (ok, total, falhas).\"\"\"\n    ok = total = 0\n    bad = []\n    for d in derived:\n        v = d[\"v\"]\n        if all(k in v for k in (1, 2, 3, 4, 5, 6)):\n            try:\n                total += 1\n                if sum(int(v[k]) for k in (1, 2, 3, 4, 5)) % 10000 == int(v[6]):\n                    ok += 1\n                else:\n                    bad.append((d[\"data\"], d[\"slot\"]))\n            except ValueError:\n                bad.append((d[\"data\"], d[\"slot\"]))\n    return ok, total, bad\n")
            html = """<html><body><p>Deu no poste das 9 h PT Rio 20/12/2026</p>
            <table><tr><th>Posição</th><th>Milhar</th><th>Grupo</th></tr></table>
            </body></html>"""
            result = forense.diagnose_zero_rows(root, "PIXNOBICHO", html)
            self.assertEqual(result["classification"], "ROTULO_DE_RESULTADO_SEM_LINHAS_VALIDAS")
            self.assertEqual(result["labels"], 1)
            self.assertEqual(result["parsed_rows"], 0)

if __name__ == "__main__":
    unittest.main()
