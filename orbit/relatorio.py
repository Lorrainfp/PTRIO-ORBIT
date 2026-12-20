#!/usr/bin/env python3
"""
orbit/relatorio.py - gera PDF completo do PT-RIO ORBIT (fpdf2).
Autocontido, leitura somente, ASCII-safe.
"""
import os
import sys
import unicodedata
import traceback

try:
    from fpdf import FPDF
    try:
        from fpdf.enums import XPos, YPos
    except Exception:
        XPos = YPos = None
    HAS_FPDF = True
except Exception as e:
    HAS_FPDF = False
    FPDF_ERR = str(e)
    XPos = YPos = None

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import dashboard as DASH
except Exception:
    DASH = None


def T(s):
    return unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode("ascii")


def pf(x):
    if x is None:
        return "-"
    return f"{x * 100:.1f}%"


def pn(x):
    if x is None:
        return "-"
    if x == 0:
        return "0"
    if x < 0.001:
        return f"{x:.1e}"
    return f"{x:.3g}"


def _nl(pdf, w, h, text, border=0):
    if XPos is not None and YPos is not None:
        pdf.cell(w, h, text, border=border, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    else:
        pdf.cell(w, h, text, border=border, ln=1)


def _nl_multi(pdf, w, h, text):
    if XPos is not None and YPos is not None:
        pdf.multi_cell(w, h, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    else:
        pdf.multi_cell(w, h, text, ln=1)


def _scale_widths(widths, epw):
    total = sum(widths)
    if total <= epw - 2:
        return widths
    scale = (epw - 2) / total
    return [w * scale for w in widths]


def build(raiz, outpath):
    if not HAS_FPDF:
        print(f"relatorio: fpdf2 indisponivel ({FPDF_ERR}); pulando")
        return False
    if DASH is None:
        print("relatorio: dashboard.py nao importavel; pulando")
        return False

    D = DASH.collect(raiz)
    h1 = D["h1"]

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)

    pdf.add_page()
    pdf.set_font("Helvetica", "B", 20)
    _nl(pdf, 0, 12, T("PT-RIO ORBIT"))
    pdf.set_font("Helvetica", "", 11)
    _nl(pdf, 0, 8, T(f"Relatorio gerado em {D['generated'].strftime('%d/%m/%Y %H:%M')}"))
    pdf.set_text_color(200, 0, 0)
    pdf.set_font("Helvetica", "B", 10)
    _nl(pdf, 0, 8, T("TESTE / NAO HOMOLOGADO - nao e recomendacao de aposta"))
    pdf.set_text_color(0, 0, 0)
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 13)
    _nl(pdf, 0, 8, T("1. Numeros principais"))
    pdf.set_font("Helvetica", "", 10)
    kpis = [
        ("Amostra H1", f"{h1['n']}/{h1['goal']}"),
        ("Acertos H1", f"{h1['hits']} ({pf(h1['hits'] / h1['n']) if h1['n'] else '-'})"),
        ("Sorteios completos", str(D["audit"]["comp"])),
        ("Fontes ativas", str(len(D["sources"]))),
        ("Divergencias abertas", str(D["audit"]["div"])),
        ("Linhas em quarentena", str(D["audit"]["quar"])),
        ("Palpites sem resultado", str(D["pending"])),
    ]
    for k, v in kpis:
        pdf.cell(80, 6, T(k), border=0)
        _nl(pdf, 0, 6, T(v))
    pdf.ln(3)

    h1_png = os.path.join(raiz, "site", "plots", "h1.png")
    if os.path.isfile(h1_png):
        pdf.set_font("Helvetica", "B", 13)
        _nl(pdf, 0, 8, T("2. Grafico H1 (2 eixos)"))
        try:
            w = min(180, pdf.epw - 10)
            pdf.image(h1_png, w=w)
        except Exception as e:
            _nl(pdf, 0, 6, T(f"(grafico indisponivel: {type(e).__name__})"))
        pdf.ln(3)

    pdf.set_font("Helvetica", "B", 13)
    _nl(pdf, 0, 8, T("3. Estrategias ao vivo"))
    if D["strategies"]:
        pdf.set_font("Helvetica", "B", 8)
        headers = ["estrategia", "alvo", "n", "hits", "taxa", "bt", "acaso", "p", "p aj.", "leitura"]
        widths = _scale_widths([30, 12, 12, 12, 16, 16, 14, 20, 20, 36], pdf.epw)
        for h, w in zip(headers, widths):
            pdf.cell(w, 6, T(h), border=1)
        pdf.ln()
        pdf.set_font("Helvetica", "", 8)
        for s in D["strategies"]:
            bt = f"{s['bt_rate'] * 100:.1f}%" if s["bt_rate"] is not None else "-"
            row = [
                s["predictor"], s["target"], str(s["n"]), str(s["hits"]),
                pf(s["rate"]), bt, pf(s["p0"]), pn(s["pv"]), pn(s["pa"]),
                s["reading"],
            ]
            for v, w in zip(row, widths):
                pdf.cell(w, 5, T(v), border=1)
            pdf.ln()
    else:
        pdf.set_font("Helvetica", "I", 9)
        _nl(pdf, 0, 6, T("(sem estrategias ao vivo)"))
    pdf.ln(3)

    pdf.set_font("Helvetica", "B", 13)
    _nl(pdf, 0, 8, T("4. Fontes de dados"))
    if D["sources"]:
        pdf.set_font("Helvetica", "B", 8)
        hd = ["fonte", "paginas", "linhas", "de", "ate", "sozinha"]
        ws = _scale_widths([50, 25, 25, 30, 30, 25], pdf.epw)
        for h, w in zip(hd, ws):
            pdf.cell(w, 6, T(h), border=1)
        pdf.ln()
        pdf.set_font("Helvetica", "", 8)
        for name, tup in D["sources"].items():
            pages, obs, dmin, dmax = tup
            soz = D["audit"]["unica"].get(name, 0)
            row = [name, str(pages), str(obs), dmin, dmax, str(soz)]
            for v, w in zip(row, ws):
                pdf.cell(w, 5, T(v), border=1)
            pdf.ln()
    else:
        pdf.set_font("Helvetica", "I", 9)
        _nl(pdf, 0, 6, T("(sem fontes)"))
    pdf.ln(3)

    pdf.set_font("Helvetica", "B", 13)
    _nl(pdf, 0, 8, T("5. Alertas automaticos"))
    pdf.set_font("Helvetica", "", 9)
    if D["alerts"]:
        for i, a in enumerate(D["alerts"], 1):
            _nl_multi(pdf, 0, 5, T(f"{i}. {a}"))
    else:
        _nl(pdf, 0, 5, T("Nenhum alerta."))
    pdf.ln(3)

    pdf.set_font("Helvetica", "B", 13)
    _nl(pdf, 0, 8, T("6. Perguntas para o revisor"))
    pdf.set_font("Helvetica", "", 9)
    for q in D["questions"]:
        _nl_multi(pdf, 0, 5, T(f"[ ] {q}"))
    pdf.ln(4)

    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(120, 120, 120)
    _nl_multi(
        pdf, 0, 4,
        T("PT-RIO ORBIT - leitura humana e revisao. Nada aqui e previsao nem garantia. "
          "Decisao formal da H1 so em n=250.")
    )

    os.makedirs(os.path.dirname(outpath), exist_ok=True)
    pdf.output(outpath)
    print(f"relatorio: {outpath} ({os.path.getsize(outpath)} bytes)")
    return True


if __name__ == "__main__":
    raiz = sys.argv[1] if len(sys.argv) > 1 else "."
    outpath = sys.argv[2] if len(sys.argv) > 2 else os.path.join(raiz, "site", "relatorio.pdf")
    try:
        ok = build(raiz, outpath)
        sys.exit(0 if ok else 0)
    except Exception as e:
        print(f"ERRO: {type(e).__name__}: {e}", file=sys.stderr)
        traceback.print_exc()
        sys.exit(1)
