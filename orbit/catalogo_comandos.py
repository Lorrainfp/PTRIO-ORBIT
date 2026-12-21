"""Catalogo canonico: menus, arquivos e entregas individuais do PT-RIO ORBIT.

Este modulo e a unica fonte da ordem apresentada no Telegram e no Termux.
Atalhos antigos sao apenas aliases de compatibilidade; nao sao itens de menu.
"""

COMANDOS = [
    ("orbit", "Central PT-RIO ORBIT: operacao, painel, auditoria e administracao"),
]

MENUS = {
    "painel": {
        "titulo": "PAINEL E DOCUMENTOS",
        "acoes": [
            ("PT-RIO painel (HTML)", "painel", "Gerar, validar e enviar o painel institucional oficial."),
            ("Crítica técnica (HTML)", "critica", "Enviar a crítica técnica individual."),
            ("Auditoria forense (HTML)", "forense", "Enviar a auditoria forense individual."),
            ("Manual consolidado do sistema (PDF)", "sistema", "Enviar o PDF técnico consolidado."),
            ("Enviar documentos individuais", "documentos", "Enviar cada PDF, HTML, JSON, TXT, Markdown e PNG separadamente; sem ZIP."),
            ("Verificar arquivos e hashes", "verificar", "Conferir manifesto, tamanhos, hashes e fontes."),
            ("Relatório estatístico (PDF)", "pdf", "Enviar o relatório estatístico em PDF."),
            ("Gráfico H1 (PNG)", "h1", "Enviar o gráfico H1 como foto."),
            ("Gráfico de estratégias (PNG)", "strat", "Enviar o gráfico de estratégias como foto."),
            ("Mapa de cobertura (PNG)", "heatmap", "Enviar o mapa de cobertura como foto."),
        ],
    },
    "operacao": {
        "titulo": "OPERAÇÃO E DADOS",
        "acoes": [
            ("Status operacional", "status", "Estado operacional atual."),
            ("Resultados de hoje", "hoje", "Resultados registrados hoje."),
            ("Estado do sistema", "estado", "Enviar ESTADO.md."),
            ("Cobertura das fontes", "fontes", "Resumo das fontes coletadas."),
            ("Próxima atualização automática", "refresh", "Consultar o próximo ciclo; não força geração."),
            ("Baixar arquivo", "baixar_menu", "Abrir a lista única de arquivos autorizados."),
            ("Definir proprietário", "owner", "Uso: /owner local ou /owner cloud."),
        ],
    },
    "auditoria": {
        "titulo": "AUDITORIA E CONFIABILIDADE",
        "acoes": [
            ("Diagnóstico integrado", "integracao", "Diagnóstico de componentes e dependências."),
            ("Diagnóstico rápido", "diag", "Saúde, integridade e versão."),
            ("Auditoria das fontes", "audit", "Revisão da coleta e das fontes."),
            ("Árvore do sistema (MD)", "arvore", "Enviar inventário dos diretórios, módulos ativos e candidatos a obsolescência."),
            ("Catálogo Telegram (MD)", "catalogo_doc", "Enviar a árvore de comandos gerada pelo catálogo único."),
            ("Integridade SQLite", "integridade", "PRAGMA integrity_check em modo somente leitura."),
            ("Testes de sintaxe", "testes", "Verificação sintática dos módulos Python."),
            ("Saúde dos arquivos", "saude", "Presença e tamanho dos arquivos principais."),
            ("Logs recentes", "logs", "Últimos runs e commits."),
            ("Histórico Git", "historico", "Histórico recente de commits."),
            ("Comparar alterações", "comparar", "Resumo das alterações recentes."),
            ("Análise estatística", "analisar", "Análise somente leitura."),
            ("Versão e commit", "versao", "Branch, commit e versão Python."),
        ],
    },
    "gestao": {
        "titulo": "GESTÃO E AUTOMAÇÃO",
        "acoes": [
            ("Listar agenda", "agenda", "Listar rotinas agendadas."),
            ("Agendar rotina", "agendar", "Instruções para criar rotina agendada."),
            ("Cancelar rotina", "cancelar", "Instruções para cancelar rotina agendada."),
            ("Preparar PR de correção", "corrigir", "Preparar pull request; não faz merge."),
            ("Preparar PR de atualização", "atualizar", "Preparar pull request; não faz merge."),
            ("Deploy", "deploy", "Solicitar deploy com confirmação explícita."),
        ],
    },
}

# (chave, caminho relativo, tipo Telegram). Documentos e fotos são enviados
# separadamente; não existe item ZIP neste catálogo.
ARQUIVO_PATHS = {
    "estado": "ESTADO.md",
    "leiame": "LEIAME.md",
    "changelog": "CHANGELOG.md",
    "pendencias": "PENDENCIAS.md",
    "protocolo": "PROTOCOLO.md",
    "passagem": "PASSAGEM_IA.md",
    "dossie": "DOSSIE_PAINEL.md",
    "arquitetura": "docs/ARQUITETURA_INTEGRADA.md",
    "catalogo": "docs/CATALOGO_TELEGRAM.md",
    "inventario": "docs/INVENTARIO_ESTRUTURA.md",
    "externo": "EXTERNO.md",
    "desvios": "DESVIOS.md",
    "relatorio": "RELATORIO_H1_N250.md",
    "painel": "site/index.html",
    "critica": "site/critica.html",
    "forense": "site/forense.html",
    "forense_json": "site/forense.json",
    "resumo_forense": "site/forense_resumo.txt",
    "sistema": "site/ptrio_sistema.pdf",
    "relatorio_pdf": "site/relatorio.pdf",
    "manifesto": "site/manifesto_artefatos.txt",
    "manifesto_json": "site/manifesto_artefatos.json",
    "state": "data/state.json",
    "h1": "site/plots/h1.png",
    "estrategias": "site/plots/strategies.png",
    "cobertura": "site/plots/heatmap.png",
    "sorteios": "site/plots/draws.png",
}
ARQUIVO_TIPOS = {
    key: ("photo" if path.lower().endswith(".png") else "document")
    for key, path in ARQUIVO_PATHS.items()
}
ROTULOS_ARQUIVOS = [
    ("Estado", "estado"), ("Leia-me", "leiame"),
    ("Changelog", "changelog"), ("Pendências", "pendencias"),
    ("Protocolo", "protocolo"), ("Passagem IA", "passagem"),
    ("Dossiê do painel", "dossie"), ("Arquitetura integrada", "arquitetura"),
    ("Catálogo Telegram", "catalogo"), ("Árvore do sistema", "inventario"),
    ("Externo", "externo"), ("Desvios", "desvios"),
    ("Relatório H1", "relatorio"), ("Painel HTML", "painel"),
    ("Crítica HTML", "critica"), ("Forense HTML", "forense"),
    ("Forense JSON", "forense_json"), ("Resumo forense", "resumo_forense"),
    ("PDF sistema", "sistema"), ("Relatório PDF", "relatorio_pdf"),
    ("Manifesto TXT", "manifesto"), ("Manifesto JSON", "manifesto_json"),
    ("Estado JSON", "state"), ("Gráfico H1", "h1"),
    ("Gráfico estratégias", "estrategias"), ("Mapa de cobertura", "cobertura"),
    ("Gráfico de sorteios", "sorteios"),
]
ARQUIVOS = [(label, key) for label, key in ROTULOS_ARQUIVOS]

# Ordem única da entrega completa: primeiro documentos, depois imagens.
ENTREGAS_INDIVIDUAIS = [
    "sistema", "relatorio_pdf", "painel", "critica", "forense",
    "forense_json", "resumo_forense", "manifesto", "manifesto_json",
    "estado", "leiame", "changelog", "pendencias", "protocolo",
    "passagem", "dossie", "arquitetura", "catalogo", "inventario", "externo", "desvios", "relatorio", "state",
    "h1", "estrategias", "cobertura", "sorteios",
]

def _rows(items, prefix="act:", width=2):
    rows, row = [], []
    for label, action, *_ in items:
        row.append({"text": label, "callback_data": prefix + action})
        if len(row) == width:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    return rows

def inline_keyboard(category=None):
    if category is None:
        return {"inline_keyboard": [
            [{"text": "Painel e documentos", "callback_data": "act:cat:painel"}],
            [{"text": "Operação e dados", "callback_data": "act:cat:operacao"}],
            [{"text": "Auditoria e confiabilidade", "callback_data": "act:cat:auditoria"}],
            [{"text": "Gestão e automação", "callback_data": "act:cat:gestao"}],
            [{"text": "Arquivos", "callback_data": "act:cat:arquivos"}],
            [{"text": "Ajuda e catálogo", "callback_data": "act:ajuda"}],
        ]}
    if category == "arquivos":
        rows = _rows([(label, key) for label, key in ARQUIVOS], prefix="dl:")
        rows.append([{"text": "Voltar à central", "callback_data": "act:menu"}])
        return {"inline_keyboard": rows}
    menu = MENUS.get(category)
    if not menu:
        return inline_keyboard()
    rows = _rows(menu["acoes"])
    rows.append([{"text": "Voltar à central", "callback_data": "act:menu"}])
    return {"inline_keyboard": rows}

def ajuda_texto():
    linhas = [
        "PT-RIO ORBIT — CENTRAL ÚNICA",
        "Comando público: /orbit",
        "Os menus e a entrega local no Termux usam este mesmo catálogo e esta mesma ordem.",
        "Documentos completos são enviados individualmente por tipo; não há pacote ZIP.",
        "",
    ]
    for menu in MENUS.values():
        linhas.append(menu["titulo"])
        linhas.extend(f"• {label} — {desc}" for label, action, desc in menu["acoes"])
        linhas.append("")
    linhas.append("Arquivos disponíveis: " + ", ".join(key for _, key in ARQUIVOS))
    linhas.append("Atalhos antigos são aliases de compatibilidade; não são opções duplicadas do menu.")
    return "\n".join(linhas)
