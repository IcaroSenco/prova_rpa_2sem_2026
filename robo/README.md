# Robô de Contas a Pagar - ContaFacil BPO

## O que o robô faz
O robô automatiza o Contas a Pagar da ContaFacil BPO. Ele carrega a configuração do .env, mostra um menu e processa os lotes de pagamento, gerando o saida/lote_resultado.csv. Agora ele também coleta o catálogo de produtos do portal (respeitando o robots.txt) e lança os pagamentos aprovados no ERP desktop. Ele também extrai as pendências do portal e aprova as que estão dentro da alçada, lê as faturas em PDF e gera o relatório Excel, lança as faturas na API do ERP e envia um e-mail de resumo com o relatório em anexo.
## Arquitetura
```
python main.py
└─ menu()                      (main.py)
└─ opção 1 → mostrar_config()   (main.py)
└─ carregar_config()   (config/settings.py)
└─ lê o arquivo .env

python main.py config
└─ mostrar_config() → carregar_config() → .env

python main.py lote
└─ executar_lote()   (modules/lote.py)
└─ lê dados/lotes/*.csv e dados/fornecedores.xlsx
└─ grava saida/lote_resultado.csv

python main.py catalogo
└─ executar_catalogo()   (modules/catalogo.py)
└─ grava saida/catalogo.csv

python main.py desktop
└─ executar_desktop()   (modules/desktop.py)
└─ ERP + saida/evidencias/

python main.py portal
└─ executar_portal()   (modules/portal.py)
└─ grava saida/portal_pendencias.csv e saida/portal_aprovacoes.csv

python main.py faturas
└─ executar_faturas()   (modules/faturas.py)
└─ lê PDFs e Excel → grava saida/relatorio_faturas.xlsx

python main.py erp
└─ executar_erp()   (modules/erp.py)
└─ envia para API do ERP → grava saida/lancamentos_erp.csv

python main.py email
└─ executar_email()   (modules/email_resumo.py)
└─ envia e-mail de resumo com anexo
```
O main.py cuida do menu e o config/settings.py lê o .env

## Como instalar
python -m venv .venv
.venv\Scripts\activate
pip install -r robo\requirements.txt

## Como configurar o .env
copiar o modelo: Copy-Item robo\.env.example robo\.env
abrir o .env e preencher os valores reais, principalmente PORTAL_SENHA e ERP_TOKEN. (Os nomes das variáveis estão no .env.example.)

## Como executar
python main.py: abre o menu interativo
python main.py config: mostra as configurações com o tipo de cada uma, escondendo senha e token
python main.py lote: processa os 3 lotes e gera saida/lote_resultado.csv
python main.py catalogo: coleta os produtos do catálogo respeitando o robots.txt e grava saida/catalogo.csv (precisa do servidor da prova rodando)
python main.py desktop: lança os pagamentos aprovados no ERP desktop e salva evidências em saida/evidencias/ (precisa do ERP aberto; não mexer no mouse enquanto ele digita)
python -m pytest tests -v: roda os testes das regras do lote
python main.py portal: extrai as pendências do portal e aprova faturas dentro da alçada, gerando saida/portal_pendencias.csv e saida/portal_aprovacoes.csv (precisa do servidor da prova rodando)
python main.py faturas: lê faturas em PDF e cruza com Excel, gerando saida/relatorio_faturas.xlsx
python main.py erp: lança as faturas da aba faturas do relatório na API do ERP e grava saida/lancamentos_erp.csv (precisa do servidor da prova rodando)
python main.py email: envia o e-mail de resumo com anexo
python main.py tudo --limpar-estado: executa o fluxo completo limpando o estado anterior


## Decisões e limitações
Decisão 1:
Escolhi guardar senha e token no .env. Descartei escrever direto no settings.py, porque o código vai para o GitHub, que é público, e qualquer pessoa veria a senha.

Decisão 2:
Escolhi converter com .lower() == "true". Descartei bool(), porque bool("false") retorna True, já que qualquer texto não vazio vira True.

Decisão 3:
Escolhi proteger dados sensíveis mascarando senha e token com **** e registrando nos logs apenas o mínimo necessário (lote, id do pagamento e status, sem e-mail, senha ou token, LGPD), inclusive mascarando automaticamente novas variáveis com senha ou token sem depender de listar cada nome manualmente no if. Descartei expor esses dados nos logs ou na tela e depender de lembrar de acrescentar cada variável nova manualmente.

Decisão 4:
Escolhi ler ../sistema/registros/erp_desktop.csv para pular os IDs já lançados. Descartei lançar todos os aprovados sem checar o histórico, porque reenviar um pagamento já gravado gera erro de "Pagamento ja lancado" no ERP e pode desalinhar a sequência de teclas se uma janela de erro aparecer.

Decisão 5:
Escolhi esperar com WebDriverWait a condição certa (a opção do select, o texto PRT- do comprovante). Descartei time.sleep, porque tempo fixo pode falhar se o JavaScript demorar mais que o esperado ou perder tempo à toa quando a tela carrega rápido.

Limitação 1: O estado.json só é usado no ERP. O portal ainda não guarda as aprovações no estado; numa segunda execução, ele depende de o portal não listar de novo as faturas já aprovadas. Para corrigir, eu gravaria o número, o centro de custo e o protocolo de cada aprovação no estado e pularia as já aprovadas.

Limitação 2: Se o .env tiver MAX_RETRIES=abc, o int() gera um erro e o robô para. Para corrigir, eu usaria try/except e, em caso de erro, o valor padrão.

Limitação 3: Se o ERP desktop abrir um diálogo de erro no meio do lançamento (por campo inválido ou ID repetido), o robô não trata a janela automaticamente; o ENTER ou os TABs seguintes podem cair no campo errado e atrapalhar os próximos registros do lote. Além disso, o desktop depende do cursor do ERP no campo ID e do layout do teclado, e o robô para se o foco sair do ERP.

Limitação 4: Se uma falha acontecer com a aba do comprovante aberta, o robô não volta para a aba original. Para corrigir, eu guardaria a aba no início e voltaria para ela no except.