# PDD - Contas a Pagar ContaFacil BPO

## 1. Matriz de viabilidade

| Etapa | Regras claras | Dados estruturados | Sistema estável | Automatizar? | Justificativa |
|---|---|---|---|---|---|
| Lote | sim | sim (CSV) | sim | sim | regras fixas de valor, CNPJ e alçada; arquivos em colunas |
| ERP desktop | sim | sim | parcial | sim, com cuidados | depende da janela na tela; usar FAILSAFE, ativar a janela e tirar prints de evidência |
| Portal | sim | sim | parcial | sim, com cuidados | tabela carrega via JavaScript e tem paginação; usar esperas explícitas (WebDriverWait) |
| Catálogo | sim | sim (HTML) | sim | sim | páginas padronizadas; respeitar o robots.txt |
| Faturas | sim | parcial (PDF, 3 leiautes) | sim | sim, com pendências | PDF ilegível, campo ausente ou fornecedor não cadastrado vão para um humano |
| API do ERP | sim | sim (JSON) | parcial | sim, com retry | devolve 503 às vezes; repetir com backoff e tratar 409 como já lançado |
| E-mail | sim | sim | sim | sim | resumo padronizado e envio por SMTP |

**Conclusão:** todas as etapas podem ser automatizadas, porque as regras são claras e repetitivas. As etapas com sistema instável ou dados semiestruturados (ERP desktop, portal, faturas e API) precisam de cuidados extras, e os casos fora da regra vão para um humano.

## 2. AS-IS e TO-BE

### AS-IS (hoje, feito por pessoas)
1. digitar os pagamentos num ERP antigo;
2. aprovar faturas num portal web;
3. copiar dados de PDFs para planilhas;
4. avisar o gestor por e-mail.

### TO-BE (com o robô)
1. Lote: lê os CSVs, valida e classifica cada pagamento (APROVADO, AUDITORIA...)
2. ERP desktop: digita no ERP antigo os pagamentos APROVADOS do lote, usando teclado e mouse (PyAutoGUI)
3. Catálogo: raspa os preços do site do catálogo de fornecedores
4. Faturas: lê os PDFs, extrai número, valor, datas etc. e gera o relatório Excel
5. ERP: lança as faturas na API do ERP
6. Portal: extrai as faturas pendentes do portal e aprova as que estão dentro da alçada
7. E-mail: envia o resumo da execução para o gestor, com o relatório em anexo

## 3. Regras de negócio e exceções

**O robô decide sozinho:**
- APROVADO: Valor válido, CNPJ válido e dentro dos limites.
- REJEITADO_CADASTRO: CNPJ inválido, ou seja, sem 14 dígitos ou com dígitos verificadores errados.

**Vai para um humano:**
- ERRO_CRITICO: O ERRO_CRITICO é sobre o valor: vazio, não numérico ou zero/negativo. E aí o robô usa o break: as linhas seguintes do lote viram NAO_PROCESSADO, e o lote seguinte é processado normalmente.
- AUDITORIA: Os dois casos são: valor acima do limite de alçada (R$ 10.000) e fornecedor de Marketing com valor acima de R$ 5.000.
- AGUARDANDO_HUMANO: no portal (fatura acima da alçada).
- Pendências de fatura: as pendências de fatura (PDF ilegível, campo ausente, fornecedor não cadastrado).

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

**Estado diverge do sistema:** Quando o estado diverge do sistema, o robô não lança de novo automaticamente, para não arriscar pagamento duplicado, e registra o caso no log; um humano verifica os dados antes de qualquer novo lançamento.