# Leitor de retificações

Qual era o último horário para enviar uma proposta ao Pregão Eletrônico 31/2025 de Poxoréu? Esta ferramenta lê PDFs textuais e devolve a data, a hora e a linha que fundamenta a resposta. O caso inclui as duas versões oficiais do processo 65/2025. [Portal de Poxoréu](https://transparencia.poxoreu.mt.gov.br/Licitacao-e-contratos/Pregao-eletronico/n27321/)

## Executar com Python 3.11+

~~~sh
python -m pip install -r requirements.txt
python leitor.py dados/edital-original.pdf
python leitor.py
python -m unittest -v
~~~

A primeira consulta simula o acesso ao edital original. A segunda inclui o retificado. Compare os campos data, hora e arquivo. O número da página conta a partir de 1 no leitor de PDF. O objeto referencia_horaria contém a evidência do fuso quando identificada.

## Como funciona

O extrator identifica o processo, procura a linha de encerramento e reconhece o bloco de substituição da redação. A versão retificada tem precedência independentemente da ordem dos argumentos. Prazos conflitantes na mesma prioridade exigem revisão. A abordagem por regras foi validada no par de documentos incluído. Digitalizações, suspensões, reaberturas e cadeias de múltiplas retificações exigem tratamento próprio antes de usar a ferramenta em outros certames.

## Resultado reproduzido

Com o edital original, a consulta devolve 12/09/2025 às 08h59. Com a retificação, o prazo passa a 30/09/2025 às 08h59. A evidência do prazo está na primeira página de cada versão.
