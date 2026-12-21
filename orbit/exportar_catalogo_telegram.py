#!/usr/bin/env python3
"""Exporta a documentação Telegram a partir do catálogo único usado pelos bots."""
import sys
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
sys.path.insert(0, str(ROOT / "orbit"))
from catalogo_comandos import (
    COMANDOS, MENUS, ARQUIVOS, ARQUIVO_PATHS, ARQUIVO_TIPOS,
    ENTREGAS_INDIVIDUAIS,
)

def render():
    out = [
        "# Catálogo único do Telegram e Termux — PT-RIO ORBIT",
        "",
        "Documento gerado automaticamente de orbit/catalogo_comandos.py.",
        "O mesmo módulo alimenta o menu Telegram na nuvem, o poller local do Termux,",
        "os botões, a ajuda, os downloads e a entrega completa. A ordem abaixo é a ordem operacional.",
        "",
        "## Entrada pública",
        "",
        "| Comando | Descrição |",
        "|---|---|",
    ]
    out.extend(f"| /{cmd} | {desc} |" for cmd, desc in COMANDOS)
    out += ["", "Alias de entrada: /menu, /start, /ajuda e /help abrem a mesma central.",
            "", "## Árvore principal", "", "/orbit"]
    for menu in MENUS.values():
        out += ["", "### " + menu["titulo"]]
        for label, action, desc in menu["acoes"]:
            out.append(f"- **{label}** — ação {action}. {desc}")
    out += ["", "## Arquivos autorizados — mesma ordem do botão Arquivos", "",
            "| Rótulo | Chave /baixar | Tipo Telegram | Caminho |",
            "|---|---|---|---|"]
    for label, key in ARQUIVOS:
        tipo = "foto" if ARQUIVO_TIPOS[key] == "photo" else "documento"
        out.append(f"| {label} | {key} | {tipo} | {ARQUIVO_PATHS[key]} |")
    out += ["", "## Ordem da entrega completa", ""]
    for index, key in enumerate(ENTREGAS_INDIVIDUAIS, 1):
        tipo = "foto" if ARQUIVO_TIPOS[key] == "photo" else "documento"
        out.append(f"{index:02d}. {key} — {ARQUIVO_PATHS[key]} ({tipo})")
    out += [
        "", "## Entrega completa",
        "",
        "A ação Enviar documentos individuais usa ENTREGAS_INDIVIDUAIS no catálogo.",
        "Cada PDF, HTML, JSON, TXT, Markdown e PNG é enviado em mensagem própria.",
        "PDF/HTML/JSON/TXT/Markdown usam sendDocument; PNG usa sendPhoto.",
        "Nenhum ZIP é criado, anexado ou enviado por este fluxo.",
        "",
        "## Termux — executar no repositório",
        "",
        "python3 orbit/telegram_termux.py . tree",
        "python3 orbit/telegram_termux.py . build",
        "python3 orbit/telegram_termux.py . send",
        "python3 orbit/telegram_termux.py . all",
        "",
        "O modo all gera, valida e envia. As credenciais são lidas de ~/.ptrio_tg.env",
        "ou ~/.ptrio_segredos/telegram.json; também aceita TG_TOKEN e TG_CHAT no ambiente.",
        "O token nunca deve ser escrito no comando, no código ou em documentos.",
        "",
        "## Compatibilidade",
        "",
        "Atalhos antigos continuam aceitos como aliases, mas não aparecem como opções duplicadas.",
        "/pacote, /zip e /tudo encaminham para a entrega individual sem compactação.",
        "/backup envia os documentos selecionados separadamente. /baixar CHAVE envia somente o arquivo correspondente.",
        "",
        "## Regra de sincronização",
        "",
        "Não editar esta árvore manualmente. Alterações de menu, ordem, nome ou caminho devem ser feitas",
        "em orbit/catalogo_comandos.py e depois exportadas por orbit/exportar_catalogo_telegram.py.",
        "",
    ]
    return "\n".join(out)

if __name__ == "__main__":
    target = ROOT / "docs/CATALOGO_TELEGRAM.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render(), encoding="utf-8")
    print("CATALOGO_TELEGRAM: atualizado a partir da fonte única")
