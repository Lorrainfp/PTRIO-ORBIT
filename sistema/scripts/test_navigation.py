from pathlib import Path
import re

html = Path("sistema/index.html").read_text(encoding="utf-8")
js = Path("sistema/app.js").read_text(encoding="utf-8")
css = Path("sistema/styles.css").read_text(encoding="utf-8")

primary = [(page, label.strip()) for page, label in re.findall(
    r'<button[^>]*data-page="([^"]+)"[^>]*>([^<]+)</button>', html
)]
assert primary == [
    ("overview", "Início"),
    ("motors", "Palpites"),
    ("performance", "Desempenho"),
    ("studies", "Análises"),
    ("more", "Mais"),
], f"Navegação principal incorreta: {primary}"

ids = re.findall(r'id="([^"]+)"', html)
assert len(ids) == len(set(ids)), "IDs HTML duplicados"
required = [
    "app", "view", "export-data", "today-results", "next-forecasts",
    "operational-alerts", "overall-performance", "universe", "target",
    "date-from", "date-to", "window-size", "window-position-value",
    "window-position", "apply-filter", "events-count", "distinct-mean",
    "repeat-rate", "entropy-value", "ranking", "race-chart", "race-legend",
    "db-status", "db-status-operational",
]
for item in required:
    assert item in ids, f"Controle legado removido: {item}"

for route in ["real", "pti", "federal", "import", "calendar", "audit"]:
    assert f"data-route='{route}'" in js, f"Rota ausente em Mais: {route}"
for route in ["overview", "motors", "performance", "studies", "more",
              "real", "pti", "federal", "import", "calendar", "audit"]:
    assert f'{route}:"' in js, f"Rota não declarada: {route}"

assert 'performance:"' in js and "renderPerformance()" in js
assert 'v.querySelectorAll("[data-route]")' in js
assert "@media(max-width:700px)" in css
assert "env(safe-area-inset-bottom)" in css
assert "button:focus-visible" in css

print("Navegação, rotas secundárias, controles preservados e layout móvel: OK")
