const fs = require("node:fs");
const assert = require("node:assert/strict");

const html = fs.readFileSync("sistema/index.html", "utf8");
const js = fs.readFileSync("sistema/app.js", "utf8");
const css = fs.readFileSync("sistema/styles.css", "utf8");

const primary = [...html.matchAll(/<button[^>]*data-page="([^"]+)"[^>]*>([^<]+)<\/button>/g)]
  .map(([, page, label]) => ({ page, label: label.trim() }));
console.log("check: primary navigation", primary);\nassert.deepEqual(primary, [
  { page: "overview", label: "Início" },
  { page: "motors", label: "Palpites" },
  { page: "performance", label: "Desempenho" },
  { page: "studies", label: "Análises" },
  { page: "more", label: "Mais" },
], "A navegação principal deve ter exatamente cinco áreas, na ordem aprovada.");

const ids = [...html.matchAll(/\bid="([^"]+)"/g)].map(([, id]) => id);
console.log("check: ids", ids.length);\nassert.equal(ids.length, new Set(ids).size, "Não pode haver IDs HTML duplicados.");

for (const id of [
  "app", "view", "export-data", "today-results", "next-forecasts",
  "operational-alerts", "overall-performance", "universe", "target",
  "date-from", "date-to", "window-size", "window-position-value",
  "window-position", "apply-filter", "events-count", "distinct-mean",
  "repeat-rate", "entropy-value", "ranking", "race-chart", "race-legend",
  "db-status", "db-status-operational",
]) assert.match(html, new RegExp('id="' + id + '"'), "Controle legado preservado: " + id);

console.log("check: routes");\nfor (const route of ["real", "pti", "federal", "import", "calendar", "audit"]) {
  assert.match(js, new RegExp("data-route=['\"]" + route + "['\"]"),
    "A área Mais deve manter acesso à rota " + route);
}
console.log("check: route declarations");\nfor (const route of ["overview", "motors", "performance", "studies", "more", "real", "pti", "federal", "import", "calendar", "audit"]) {
  assert.match(js, new RegExp(route + ':"'), "Rota não declarada: " + route);
}
console.log("check: performance");\nassert.match(js, /performance:"[\s\S]*?renderPerformance\(\)/,
  "Desempenho deve ter tela própria.");
assert.match(js, /v\.querySelectorAll\("\[data-route\]"\)/,
  "Os atalhos da área Mais devem responder ao toque.");
console.log("check: css");\nassert.match(css, /@media\(max-width:700px\)/,
  "Layout móvel dedicado ausente.");
assert.match(css, /env\(safe-area-inset-bottom\)/,
  "A navegação móvel deve respeitar a área segura inferior.");
assert.match(css, /button:focus-visible/,
  "Estados de foco acessíveis ausentes.");

console.log("Navegação 5 áreas, rotas secundárias, IDs legados e regras mobile: OK");
