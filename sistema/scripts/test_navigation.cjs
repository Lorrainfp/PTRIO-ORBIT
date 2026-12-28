const fs = require("node:fs");
const assert = require("node:assert/strict");

const html = fs.readFileSync("sistema/index.html", "utf8");
const js = fs.readFileSync("sistema/app.js", "utf8");
const css = fs.readFileSync("sistema/styles.css", "utf8");

const primary = [...html.matchAll(/<button[^>]*data-page="([^"]+)"[^>]*>([^<]+)<\/button>/g)]
  .map(([, page, label]) => ({ page, label: label.trim() }));
assert.deepEqual(primary, [
  { page: "overview", label: "Início" },
  { page: "motors", label: "Palpites" },
  { page: "performance", label: "Desempenho" },
  { page: "studies", label: "Análises" },
  { page: "more", label: "Mais" },
]);

const ids = [...html.matchAll(/\bid="([^"]+)"/g)].map(([, id]) => id);
assert.equal(ids.length, new Set(ids).size, "IDs duplicados");
const required = [
  "app", "view", "export-data", "today-results", "next-forecasts",
  "operational-alerts", "overall-performance", "universe", "target",
  "date-from", "date-to", "window-size", "window-position-value",
  "window-position", "apply-filter", "events-count", "distinct-mean",
  "repeat-rate", "entropy-value", "ranking", "race-chart", "race-legend",
  "db-status", "db-status-operational",
];
for (const id of required) assert.ok(ids.includes(id), "Controle removido: " + id);

for (const route of ["real", "pti", "federal", "import", "calendar", "audit"]) {
  assert.ok(js.includes("data-route='" + route + "'"), "Rota ausente em Mais: " + route);
}
for (const route of ["overview", "motors", "performance", "studies", "more", "real", "pti", "federal", "import", "calendar", "audit"]) {
  assert.ok(js.includes(route + ':"'), "Rota não declarada: " + route);
}
assert.ok(js.includes('performance:"') && js.includes("renderPerformance()"), "Tela de desempenho ausente");
assert.ok(js.includes('v.querySelectorAll("[data-route]")'), "Atalhos de Mais sem ação");
assert.ok(css.includes("@media(max-width:700px)"), "Layout móvel ausente");
assert.ok(css.includes("env(safe-area-inset-bottom)"), "Área segura inferior ausente");
assert.ok(css.includes("button:focus-visible"), "Foco acessível ausente");

console.log("Navegação, rotas secundárias, controles preservados e layout móvel: OK");
