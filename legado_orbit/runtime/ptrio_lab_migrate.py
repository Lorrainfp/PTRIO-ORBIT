"""Migra o livro-razão V1 para alvos posicionais G1..G5 + agregado TODOS.

Cria backup íntegro antes da alteração. O antigo G5 era agregado e é renomeado
para TODOS; nenhum registro histórico é reinterpretado como quinto prêmio.
Execute: python3 runtime/ptrio_lab_migrate.py CAMINHO/lab.db
"""
from __future__ import annotations
import os, shutil, sqlite3, sys
from pathlib import Path

TARGETS = "'G1','G2','G3','G4','G5','TODOS'"

def migrate(path):
    db = Path(path)
    if not db.is_file() or db.is_symlink():
        raise RuntimeError("Banco ausente ou caminho simbólico; migração cancelada.")
    con = sqlite3.connect(str(db), isolation_level=None)
    backup_created = False
    try:
        con.execute("PRAGMA foreign_keys=OFF")
        con.execute("BEGIN IMMEDIATE")
        cols = [r[1] for r in con.execute("PRAGMA table_info(preds)")]
        if not cols:
            raise RuntimeError("Tabela preds não encontrada.")
        sql = con.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='preds'").fetchone()[0]
        if "TODOS" in sql:
            con.execute("ROLLBACK")
            return {"status": "ja_migrado", "backup": None}
        backup = db.with_name(db.name + ".pre_targets.bak")
        if backup.exists():
            raise FileExistsError(f"Backup já existe; não sobrescrever: {backup}")
        con.execute("ROLLBACK")
        shutil.copy2(db, backup)
        backup_created = True
        con.execute("BEGIN IMMEDIATE")
        con.execute("CREATE TABLE preds_legacy AS SELECT * FROM preds")
        con.execute("""CREATE TRIGGER preds_legacy_nu BEFORE UPDATE ON preds_legacy
          BEGIN SELECT RAISE(ABORT,'preds_legacy append-only'); END""")
        con.execute("""CREATE TRIGGER preds_legacy_nd BEFORE DELETE ON preds_legacy
          BEGIN SELECT RAISE(ABORT,'preds_legacy append-only'); END""")
        con.execute("""CREATE TABLE preds_new(
          id INTEGER PRIMARY KEY, run_id INTEGER NOT NULL REFERENCES runs(id),
          mode TEXT NOT NULL CHECK(mode IN('BACKTEST','LIVE')), predictor TEXT NOT NULL,
          target TEXT NOT NULL CHECK(target IN('G1','G2','G3','G4','G5','TODOS')),
          k INTEGER NOT NULL CHECK(k BETWEEN 1 AND 24), draw_date TEXT NOT NULL,
          draw_slot TEXT NOT NULL, picks TEXT NOT NULL, n_hist INTEGER NOT NULL,
          cutoff TEXT NOT NULL, input_hash TEXT NOT NULL, stale_days INTEGER NOT NULL,
          created_at INTEGER NOT NULL,
          UNIQUE(mode,predictor,target,k,draw_date,draw_slot))""")
        con.execute("""INSERT INTO preds_new
          SELECT id,run_id,mode,predictor,CASE WHEN target='G5' THEN 'TODOS' ELSE target END,
          k,draw_date,draw_slot,picks,n_hist,cutoff,input_hash,stale_days,created_at FROM preds""")
        old_n = con.execute("SELECT COUNT(*) FROM preds").fetchone()[0]
        con.execute("DROP TRIGGER IF EXISTS outcome_after_pred")
        con.execute("DROP TABLE preds")
        con.execute("ALTER TABLE preds_new RENAME TO preds")
        con.execute("""CREATE TRIGGER outcome_after_pred BEFORE INSERT ON outcomes WHEN NEW.scored_at <
          (SELECT created_at FROM preds WHERE id=NEW.pred_id)
          BEGIN SELECT RAISE(ABORT,'outcome before prediction'); END""")
        con.execute("""CREATE TRIGGER preds_nu BEFORE UPDATE ON preds
          BEGIN SELECT RAISE(ABORT,'preds append-only'); END""")
        con.execute("""CREATE TRIGGER preds_nd BEFORE DELETE ON preds
          BEGIN SELECT RAISE(ABORT,'preds append-only'); END""")
        fk = con.execute("PRAGMA foreign_key_check").fetchall()
        if fk:
            raise RuntimeError(f"Falha de integridade referencial: {fk[:3]}")
        con.execute("COMMIT")
        return {"status":"migrado","linhas_preservadas":old_n,"G5_antigo":"TODOS","backup":str(backup)}
    except BaseException:
        if con.in_transaction:
            con.execute("ROLLBACK")
        backup = db.with_name(db.name + ".pre_targets.bak")
        if backup_created and backup.exists():
            shutil.copy2(backup, db)
        raise
    finally:
        con.close()

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Uso: python3 runtime/ptrio_lab_migrate.py CAMINHO/lab.db")
    print(migrate(sys.argv[1]))
