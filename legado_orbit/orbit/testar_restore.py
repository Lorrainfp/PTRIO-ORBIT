"""Testa restauracao de arquivo .tar.gz de backup em diretorio temporario."""
import os, sqlite3, sys, tarfile, tempfile

sys.dont_write_bytecode = True
if len(sys.argv) < 2:
    print("Uso: testar_restore.py ARQUIVO_TAR_GZ")
    sys.exit(2)

arq = sys.argv[1]
with tempfile.TemporaryDirectory() as tmp:
    with tarfile.open(arq, "r:gz") as tf:
        tf.extractall(tmp)
    for db_rel in ("data/lab/lab.db", "data/store/data.db"):
        db_p = os.path.join(tmp, db_rel)
        if os.path.exists(db_p):
            con = sqlite3.connect(f"file:{db_p}?mode=ro", uri=True)
            ic = con.execute("PRAGMA integrity_check").fetchone()[0]
            con.close()
            assert ic == "ok", f"integridade falhou em {db_rel}: {ic}"
            print(f"Restore OK: {db_rel} (integrity_check={ic})")
