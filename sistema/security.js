(function (root) {
  "use strict";
  const entities = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, character => entities[character]);
  }
  root.ORBIT_SECURITY = Object.freeze({ escapeHtml });
})(window);
