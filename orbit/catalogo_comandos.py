"""Catalogo canonico do Telegram: um comando publico e menus por funcao.

Atalhos antigos continuam aceitos pelo dispatcher, mas nao sao registrados
como comandos publicos no Telegram. Cada acao aparece uma unica vez no menu.
"""

COMANDOS = [
    ("orbit", "Central PT-RIO ORBIT: operacao, painel, auditoria e administracao"),
]

MENUS = {
    "painel": {
        "titulo": "PAINEL E DOCUMENTOS",
        "acoes": [
            ("PT-RIO painel (HTML)", "painel", "Gerar, validar e enviar a versão atual do painel institucional."),
            ("Crítica técnica (HTML)", "critica", "Gerar e enviar a crítica técnica atual."),
            ("Auditoria forense (HTML)", "forense", "Gerar e enviar a auditoria forense."),
            ("Manual consolidado do sistema (PDF)", "sistema", "PDF técnico consolidado do sistema."),
            ("Documentos completos (ZIP + PDF + HTML)", "documentos", "Gerar, validar e enviar o pacote documental completo."),
            ("Verificar arquivos e hashes", "verificar", "Conferir manifesto, tamanhos, hashes e pacote."),
            ("Relatório estatístico (PDF)", "pdf", "Gerar e enviar o relatório estatístico."),
            ("Pacote operacional (ZIP)", "pacote", "Pacote operacional de documentos e gráficos; não é backup dos bancos."),
            ("Gráfico H1 (PNG)", "h1", "Gerar e enviar o gráfico da hipótese H1."),
            ("Gráfico de estratégias (PNG)", "strat", "Gerar e enviar o gráfico comparativo das estratégias."),
            ("Mapa de cobertura (PNG)", "heatmap", "Gerar e enviar o mapa de cobertura por horário."),
        ],
    },
    "operacao": {
        "titulo": "OPERAÇÃO E DADOS",
        "acoes": [
            ("Status operacional", "status", "Estado operacional atual."),
            ("Resultados de hoje", "hoje", "Resultados registrados hoje."),
            ("Estado do sistema", "estado", "Arquivo ESTADO.md."),
            ("Cobertura das fontes", "fontes", "Resumo de fontes coletadas."),
            ("Próxima atualização automática", "refresh", "Consultar a previsão do próximo ciclo automático; não força geração."),
            ("Baixar arquivo", "baixar_menu", "Abrir a lista de arquivos autorizados."),
            ("Definir proprietário", "owner", "Escolher local ou nuvem pelos botões do Telegram."),
        ],
    },
    "auditoria": {
        "titulo": "AUDITORIA E CONFIABILIDADE",
        "acoes": [
            ("Diagnóstico integrado", "integracao", "Diagnóstico de componentes e dependências."),
            ("Diagnóstico rápido", "diag", "Saúde, integridade e versão."),
            ("Auditoria das fontes", "audit", "Revisão da coleta e das fontes."),
            ("Integridade SQLite", "integridade", "PRAGMA integrity_check em modo somente leitura."),
            ("Testes de sintaxe", "testes", "Verificação sintática dos módulos Python."),
            ("Saúde dos arquivos", "saude", "Presença e tamanho dos artefatos principais."),
            ("Logs recentes", "logs", "Últimos runs e commits."),
            ("Histórico Git", "historico", "Histórico recente de commits."),
            ("Comparar alterações", "comparar", "Resumo das alterações recentes."),
            ("Análise estatística", "analisar", "Análise somente leitura."),
            ("Versão e commit", "versao", "Branch, commit e versão Python."),
            ("Backup operacional", "backup", "Gerar backup rápido dos arquivos selecionados."),
        ],
    },
    "gestao": {
        "titulo": "GESTÃO E AUTOMAÇÃO",
        "acoes": [
            ("Listar agenda", "agenda", "Listar rotinas agendadas."),
            ("Agendar rotina", "agendar", "Executar cadastro pelo Termux, opção 8; resposta no Telegram."),
            ("Cancelar rotina", "cancelar", "Executar cancelamento pelo Termux, opção 8; resposta no Telegram."),
            ("Preparar PR de correção", "corrigir", "Preparar pull request; não faz merge."),
            ("Preparar PR de atualização", "atualizar", "Preparar pull request; não faz merge."),
            ("Deploy", "deploy", "Solicitar deploy com confirmação explícita."),
        ],
    },
}

ARQUIVOS = [
    ("Estado", "estado"), ("Leia-me", "leiame"),
    ("Changelog", "changelog"), ("Pendências", "pendencias"),
    ("Protocolo", "protocolo"), ("Passagem IA", "passagem"),
    ("Externo", "externo"), ("Desvios", "desvios"),
    ("Relatório H1", "relatorio"), ("Painel HTML", "painel"),
    ("Crítica HTML", "critica"), ("Forense HTML", "forense"),
    ("Forense JSON", "forense_json"), ("Resumo forense", "resumo_forense"),
    ("PDF sistema", "sistema"), ("Relatório PDF", "relatorio_pdf"),
    ("Manifesto", "manifesto"), ("Estado JSON", "state"),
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
        rows = [
            [{"text": "Painel e documentos", "callback_data": "act:cat:painel"}],
            [{"text": "Operação e dados", "callback_data": "act:cat:operacao"}],
            [{"text": "Auditoria e confiabilidade", "callback_data": "act:cat:auditoria"}],
            [{"text": "Gestão e automação", "callback_data": "act:cat:gestao"}],
            [{"text": "Arquivos", "callback_data": "act:cat:arquivos"}],
            [{"text": "Ajuda e catálogo", "callback_data": "act:ajuda"}],
        ]
        return {"inline_keyboard": rows}
    if category == "arquivos":
        return {"inline_keyboard": _rows([(label, key) for label, key in ARQUIVOS], prefix="dl:")}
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
        "Use os botões para abrir as categorias. Cada ação aparece uma única vez.",
        "",
    ]
    for key, menu in MENUS.items():
        linhas.append(menu["titulo"])
        linhas.extend(f"• {label} — {desc}" for label, action, desc in menu["acoes"])
        linhas.append("")
    linhas.append("Arquivos disponíveis: " + ", ".join(key for _, key in ARQUIVOS))
    linhas.append("No Telegram, as ferramentas são acessadas pelos botões da central. Comandos operacionais avançados ficam disponíveis pelo menu do Termux.")
    return "\n".join(linhas)
