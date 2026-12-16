# Uso de IA

| Data | Ferramenta | O que perguntei / pedi | O que aproveitei |
|------|-----------|------------------------|------------------|
| 08/12|Claude     |Como Tutor              |Comandos de ambiente: fork, clone, venv, subir o servidor. Explicação do que é .gitignore e quais itens ignorar (.pytest_cache/ e *.log.* para os backups do log rotativo). Explicação de .env vs .env.example e revisão dos nomes e valores das variáveis.|
| 09/12|Claude     |Planejamento e Cronograma|Planejamento e cronograma e o que faltava|
| 11/12|Claude     |config. e main.py       |entendi por que bool('false') dá True e usei .lower() == 'true'; aprendi a ler o .env com os.getenv e valor padrão.|
| 11/12|Claude     |código                  |recebi do Claude o cabeçalho e os moldes do settings.py, o esqueleto da mostrar_config com as respostas das lacunas e o bloco if __name__ com sys.argv; eu preenchi, executei e testei|
| 13/12|Claude     |menu while True         |recebi um exemplo genérico e a estrutura com lacunas; eu adaptei para a prova e corrigi o recuo|
| 13/12|Claude     |PDD seção 4             |procurei no README as entradas, saídas e credenciais de cada etapa respondendo às perguntas do Claude; o Claude organizou minhas respostas na tabela|
| 13/12|Claude     |PDD seção 5             |respondi às perguntas sobre riscos; o Claude corrigiu e completou minhas respostas e eu reescrevi|
| 13/12|Claude     |README                  |o Claude fez perguntas e me deu modelos de frase; eu completei as decisões e limitações|
| 13 e 14/12|Claude     |lote, testes e PDD 2 e 3|o Claude explicou os conceitos e passou estruturas com lacunas; eu completei e testei. Quando o recuo quebrava, o Claude me passou a versão completa do main.py e do lote.py para substituir. No PDD, o Claude corrigiu e completou minhas respostas|
|14/12|	Claude	|PDD seção 1	|o Claude montou a tabela da matriz de viabilidade a partir das minhas respostas|
| 14/12|Claude e Gemini|Catálogo|o Claude explicou robots.txt, seletores e paginação; eu escrevi, testei e corrigi. Um colega me enviou um código, que não usei|
| 14/12|Claude e Gemini|Desktop e README|o Claude explicou o PyAutoGUI e revisou minhas funções. Recebi do Gemini versões compactas do desktop.py e do main.py e voltei para as minhas. No README, o Claude indicou o que escrever em cada seção e eu redigi|
| 15/12 | Claude e Gemini | Portal (Selenium) | Claude explicou as páginas do portal, as esperas, a correção do regex do protocolo e a espera das opções do Select; Gemini gerou a função `aprovar_fatura` e os ajustes do fluxo de aprovação |
| 15/12 | Claude e Gemini | Faturas, ERP, E-mail e fila/concorrência | Claude explicou os regex por rótulo, a normalização, o pandas e o Excel, o retry, a fila com workers, o asyncio, o RotatingFileHandler e o e-mail, além de revisar meu código; Gemini gerou a primeira versão genérica do extrair_campos (que descartei) e o Lock com try/finally da fila; eu escrevi, testei e corrigi o código; bug: o press("alt") sugerido pelo Claude no desktop engolia a primeira letra do ID e eu removi |