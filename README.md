# Anonimizador Local de PDF

Repositório público: [griback/pdf-anonimator](https://github.com/griback/pdf-anonimator). Titular: **griback**. Licença: **GNU AGPL-3.0-only**.

Aplicativo desktop inicialmente concebido para ajudar o usuário a anonimizar documentos pessoais em PDF antes de utilizá-los no **ChatGPT, Gemini, Claude e outras ferramentas de inteligência artificial**. O objetivo é reduzir a exposição de dados pessoais ao preparar documentos para análise, resumo ou outras tarefas com IA.

A remoção de texto e áreas visuais é feita localmente, no computador do usuário. Interface em **Português** e **English**, selecionável no topo da janela. O aplicativo não envia documentos à internet; o usuário decide se e onde compartilhar o PDF resultante após revisá-lo.

## Uso

1. Abra o executável Windows em `dist/`, ou execute `python anonimizador_pdf.py` com as dependências instaladas.
2. Selecione o PDF ou uma imagem PNG, JPEG ou BMP; informe termos (um por linha) e/ou ative CPF, e-mail e telefone.
3. Analise o documento e revise todas as páginas. Arraste sobre áreas que também devam ser removidas.
4. Gere um **novo** arquivo e faça revisão visual do resultado; a verificação automática examina apenas a camada textual de PDFs. Imagens são salvas em PNG.

A detecção de CPF e telefone segue formatos brasileiros mesmo na interface em inglês. Não há OCR: imagens e páginas escaneadas exigem marcação visual; termos e padrões não são detectados em imagens. Não há garantia de anonimização completa de todo conteúdo de um PDF, como anexos ou estruturas especiais.

O relatório `*_relatorio.json` contém termos pesquisados e caminhos dos arquivos: trate-o como informação sensível e não o publique junto do PDF.

## Desenvolvimento no Windows

Python 3.14 é a versão usada na validação local e na configuração do GitHub Actions.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe anonimizador_pdf.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

`instalar.bat` prepara o ambiente local. Para gerar o executável, use `build_exe.bat`: instala as dependências de compilação, executa os testes e interrompe em caso de erro. Alternativamente, instale `requirements-build.txt` e execute `python build.py`.

Saída atual: `dist/AnonimizadorPDF_v3.2.0.exe` e arquivo `.exe.sha256`. O executável `AnonimizadorPDF_v3.exe` é o legado preservado. O arquivo `AnonimizadorPDF_v3.spec` é referência da compilação antiga; o processo atual usa `build.py`.

## Manutenção e colaboração

Use o Codex aberto nesta pasta para solicitar correções e versões. As instruções permanentes estão em `AGENTS.md`; o histórico de mudanças, em `CHANGELOG.md`. Para cada alteração: descrever o objetivo, revisar o código, executar testes e registrar um commit. Prefira uma branch por melhoria e pull request para revisão.

Veja [CONTRIBUTING.md](CONTRIBUTING.md) e [PUBLICACAO.md](PUBLICACAO.md). `dist/`, PDFs, relatórios e ambientes locais ficam fora do Git. Executáveis devem ser distribuídos em Releases com a versão exata do fonte e o checksum.

## Licença

Copyright (C) 2026 griback. Este projeto é software livre sob a **GNU Affero General Public License versão 3 (AGPL-3.0-only)**. Você pode usar, estudar, modificar e redistribuir o programa nos termos da [licença integral](LICENSE), incluindo as obrigações de disponibilizar o código-fonte correspondente quando aplicáveis. O programa é fornecido sem garantia.

O PyMuPDF é utilizado sob sua opção AGPL. Consulte [NOTICE](NOTICE), [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) e [a documentação da dependência](https://pymupdf.readthedocs.io/en/latest/about.html). O estado da publicação está em [PUBLICACAO.md](PUBLICACAO.md).

## English

Originally conceived to help users redact personal PDF documents before using them with **ChatGPT, Gemini, Claude and other AI tools**. The goal is to reduce personal data exposure when preparing documents for analysis, summarization or other AI tasks. Processing takes place locally; the app does not upload documents. Users decide whether and where to share the resulting PDF after reviewing it.

Local desktop PDF redaction tool with a Portuguese/English interface. Select a PDF or PNG, JPEG or BMP image, enter terms or enable Brazilian CPF/email/phone detection, review every page, mark additional areas and save to a new file. No OCR is included; images and scanned documents require manual visual redaction. Images are saved as PNG. Always review the result visually. Reports include sensitive search terms and paths.

Use Python 3.14, install `requirements.txt`, then run `python anonimizador_pdf.py`. Run tests with `python -m unittest discover -s tests -v`. Build on Windows using `requirements-build.txt` and `python build.py`.

Copyright (C) 2026 griback. Licensed under GNU AGPL version 3 only; see [LICENSE](LICENSE). Provided without warranty. Third-party terms are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Public repository: [griback/pdf-anonimator](https://github.com/griback/pdf-anonimator); see [PUBLICACAO.md](PUBLICACAO.md) for publication status.
