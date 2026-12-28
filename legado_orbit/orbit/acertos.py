"""Palpites ao vivo que acertaram Veado (24) ou Vaca (25). So leitura."""
import json, sqlite3
con = sqlite3.connect("file:data/lab/lab.db?mode=ro", uri=True)
total = 0
for d, s, pr, tg, picks, actual in con.execute("""SELECT p.draw_date,p.draw_slot,p.predictor,p.target,p.picks,o.actual
    FROM preds p JOIN outcomes o ON o.pred_id=p.id WHERE p.mode='LIVE' AND o.hit=1 ORDER BY 1,2,3,4"""):
    a = json.loads(actual)
    g = sorted(set(json.loads(picks)) & set(a[:1] if tg == "G1" else a) & {24, 25})
    if g:
        total += 1
        print(d, s, pr, tg, "/".join("Veado" if x == 24 else "Vaca" for x in g))
print("acertos com Veado/Vaca:", total)
print("pendentes por sorteio:", con.execute("""SELECT p.draw_date||' '||p.draw_slot, COUNT(*) FROM preds p
    LEFT JOIN outcomes o ON o.pred_id=p.id WHERE p.mode='LIVE' AND o.pred_id IS NULL GROUP BY 1""").fetchall())
