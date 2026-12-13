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

## 5. Controles e riscos

**Limite de alçada:** o limite de alçada é quanto dinheiro o robô pode aprovar sem um humano olhar. Quem decide esse valor é o Diretor financeiro; o dev só configura no .env.

**Segregação de funções:** O risco é ele não perceber que cometeu um erro. Existe o risco de fraude: ninguém confere de forma independente; quem lança e quem aprova devem ser diferentes (como na obra: quem mede não aprova o próprio pagamento). Faturas acima da alçada ficam para um humano.

**Duplicidade:** Cada fatura tem um número único (NF-2026-0000). O robô guarda esse número no estado.json depois de lançar e, antes de lançar de novo, confere se já está lá. Além disso, a API do ERP responde 409 quando a fatura já foi lançada.

**Interrupção:** Ele anota no estado.json, a cada item concluído (não só no fim), quais itens já terminou. Na próxima execução, pula esses e continua do ponto em que parou.