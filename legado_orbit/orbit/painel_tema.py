"""Tema visual compartilhado do painel institucional, crítica e auditoria forense."""
CSS_DOCUMENTOS = """
:root{color-scheme:light dark;--bg:#f4f6fa;--surface:#fff;--surface-2:#f8fafc;--fg:#172033;--muted:#667085;--line:#e6eaf0;--accent:#4263eb;--ok:#16845b;--warn:#b7791f;--danger:#c0392b;--shadow:0 8px 24px rgba(16,24,40,.045)}
@media(prefers-color-scheme:dark){:root{--bg:#0b1220;--surface:#121c2b;--surface-2:#172335;--fg:#e7edf7;--muted:#9aa9bd;--line:#26364b;--accent:#8aa5ff;--ok:#55c99a;--warn:#f0bd62;--danger:#ff8585;--shadow:0 8px 24px rgba(0,0,0,.16)}}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
main{max-width:1180px;margin:auto;padding:22px 18px 48px}
header{position:relative;overflow:hidden;background:linear-gradient(125deg,#12233f,#1d3b67 65%,#31518b);color:#fff;border-radius:20px;padding:26px 28px;box-shadow:var(--shadow);margin-bottom:14px}
header:after{content:"";position:absolute;width:220px;height:220px;border:1px solid rgba(255,255,255,.12);border-radius:50%;right:-70px;top:-105px;box-shadow:0 0 0 26px rgba(255,255,255,.035),0 0 0 54px rgba(255,255,255,.025)}
h1{font-size:clamp(23px,4vw,32px);line-height:1.15;margin:0;letter-spacing:-.035em}
h2{font-size:16px;letter-spacing:-.01em;color:var(--fg);margin:0 0 14px;font-weight:700}
header p{position:relative;z-index:1}
.sub{color:rgba(255,255,255,.78);font-size:13px;margin:8px 0 0}
.note,.m,.doc-note{color:var(--muted);font-size:12px;line-height:1.55;margin:12px 0 0}
section,.c{background:var(--surface);border:1px solid var(--line);border-radius:17px;padding:20px;margin-top:14px;box-shadow:var(--shadow);min-width:0;overflow-x:auto}
table{border-collapse:separate;border-spacing:0;width:100%;white-space:normal;font-size:13px;font-variant-numeric:tabular-nums}
th{text-align:left;font-size:10px;text-transform:uppercase;letter-spacing:.055em;color:var(--muted);font-weight:700;background:var(--surface-2);position:sticky;top:0}
td,th{padding:10px 11px;border-bottom:1px solid var(--line);vertical-align:top;text-align:left}
tr:last-child td{border-bottom:0}
tbody tr:hover td{background:color-mix(in srgb,var(--accent) 5%,transparent)}
.grid,.g{display:grid;grid-template-columns:repeat(auto-fit,minmax(155px,1fr));gap:12px;margin:14px 0}
.k{min-width:0;background:var(--surface);border:1px solid var(--line);border-radius:15px;padding:15px;box-shadow:var(--shadow)}
.k b{display:block;font-size:clamp(21px,3vw,28px);font-variant-numeric:tabular-nums;margin:4px 0}
.k span{display:block;color:var(--muted);font-size:12px}
a{color:var(--accent)}
.bad,.no{color:var(--danger);font-weight:700}
.ok{color:var(--ok);font-weight:700}
footer{padding:22px 6px;color:var(--muted);font-size:12px;text-align:center}
@media(max-width:600px){main{padding:12px 10px 32px}header{padding:20px 17px;border-radius:16px}section,.c{padding:15px;border-radius:14px}.grid,.g{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.k{padding:11px}table{font-size:12px}td,th{padding:8px 7px}}
@media print{body{background:#fff;color:#111}main{max-width:none;padding:0}header{box-shadow:none}section,.c,.k{box-shadow:none;break-inside:avoid}table{font-size:9px}th,td{padding:4px}}
"""
