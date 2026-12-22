# Histórico de versões

## 3.2.0 — 2026-12-21

- Anonimização visual local de imagens PNG, JPEG e BMP, com saída em PNG e relatório; imagens exigem marcação manual e revisão visual, pois não há OCR.
- Zoom de 10% a 800%, com indicador e suporte a Ctrl + roda do mouse sobre o documento.
- Janela redimensionável com painéis adaptáveis e rolagem vertical em tamanhos menores.
- Testes para imagens e para os novos comportamentos da interface.

## 3.1.0 — 2026-11-01

- Seleção de interface Português/English, preservando os termos e marcações ao trocar idioma. O idioma padrão ao abrir é português; mensagens anteriores do painel permanecem no idioma em que foram geradas.
- Versão centralizada, compilação com nome por versão e checksum SHA-256.
- Proteção contra sobrescrever o original também na função de processamento.
- Testes com PDFs sintéticos, documentação de manutenção e configuração de validação/compilação no GitHub Actions.
- Histórico Git inicial; destino público confirmado: `griback/pdf-anonimator`.
- Licença livre AGPL-3.0-only, aviso de autoria e índice de licenças de terceiros. Repositório público criado e fonte enviado ao GitHub.

## v3 — versão recebida

- Código e especificação originais preservados no primeiro commit.
- Executável original mantido localmente em `dist/AnonimizadorPDF_v3.exe`.
