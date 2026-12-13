# PDD - Contas a Pagar ContaFacil BPO
## 4. Sistemas, credenciais, entradas e saídas

| Etapa | Sistema | Credencial (.env) | Entrada | Saída |
|---|---|---|---|---|
| Lote | Arquivos CSV | nenhuma | dados/lotes/lote_01 a 03.csv | saida/lote_resultado.csv |
| ERP desktop | Janela "ERP Legado - Contas a Pagar" | nenhuma | saida/lote_resultado.csv (APROVADOS) | saida/evidencias/ (captura antes e depois) |
| Portal | http://localhost:8000/portal/login.html | PORTAL_USUARIO, PORTAL_SENHA | Faturas pendentes no portal | saida/portal_pendencias.csv, saida/portal_aprovacoes.csv |
| Catálogo | http://localhost:8000/catalogo/ | nenhuma | Páginas do catálogo | saida/catalogo.csv |
| Faturas | Arquivos PDF + planilha | nenhuma | dados/faturas/*.pdf, dados/fornecedores.xlsx | saida/relatorio_faturas.xlsx |
| API do ERP | POST http://localhost:8000/api/erp/lancamentos | ERP_TOKEN | aba faturas do relatorio_faturas.xlsx | saida/lancamentos_erp.csv |
| E-mail | SMTP localhost:1025 | SMTP_HOST, SMTP_PORTA | resumo da execução + relatorio_faturas.xlsx (anexo) | e-mail enviado |