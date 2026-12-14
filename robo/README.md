# Robô de Contas a Pagar - ContaFacil BPO

## O que o robô faz
O robô automatiza o Contas a Pagar da ContaFacil BPO. Ele carrega a configuração do .env, mostra um menu e processa os lotes de pagamento, gerando o saida/lote_resultado.csv. As outras etapas (portal, faturas) são o objetivo final.

## Arquitetura
```
python main.py
  └─ menu()                      (main.py)
       └─ opção 1 → mostrar_config()   (main.py)
                      └─ carregar_config()   (config/settings.py)
                                                        └─ lê o arquivo .env

python main.py config
  └─ mostrar_config() → carregar_config() → .env

O main.py cuida do menu e o config/settings.py lê o .env

python main.py lote
  └─ executar_lote()   (modules/lote.py)
       └─ lê dados/lotes/*.csv e dados/fornecedores.xlsx
            └─ grava saida/lote_resultado.csv
```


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
python -m pytest tests -v: roda os testes das regras do lote

## Decisões e limitações
Decisão 1: 
Escolhi guardar senha e token no .env. Descartei escrever direto no settings.py, porque o código vai para o GitHub, que é público, e qualquer pessoa veria a senha.

Decisão 2: 
Escolhi converter com .lower() == "true". Descartei bool(), porque bool("false") retorna True, já que qualquer texto não vazio vira True.

Decisão 3: Que a nova variável SMTP_SENHA seria mascarada automaticamente, sem mudar o código. Escrevendo o nome de cada variável no if, teria que lembrar de acrescentar a nova, e se esquecesse, a senha apareceria na tela.

Decisão 4: Os logs do lote registram só o lote, o id do pagamento e o status, sem e-mail, senha ou token, para não expor dados além do necessário (LGPD). O comando config mascara senha e token com ****.

Limitação 1: As etapas portal, faturas, catálogo, ERP desktop, e-mail não foram implementadas por falta de tempo. Para completar, eu criaria um módulo para cada etapa em modules/ e ligaria no menu.

Limitação 2: Se o .env tiver MAX_RETRIES=abc, o int() gera um erro e o robô para. Para corrigir, eu usaria try/except e, em caso de erro, o valor padrão.