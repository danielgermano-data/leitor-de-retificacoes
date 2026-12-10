# Leitor de editais e retificações

Até quando uma empresa podia entregar sua proposta? O leitor consulta PDFs textuais de pregão eletrônico e devolve a data, a hora e o trecho que identifica o encerramento. Em Leme (SP), por exemplo, a errata cita o prazo antigo, o novo, a abertura das propostas e o começo dos lances na mesma página. A resposta considera o campo de encerramento na redação aplicável.

## Teste com dados públicos

O leitor reproduziu os **14 resultados esperados** do protocolo de editais municipais, incluindo consultas com prazo e casos encaminhados à revisão. Em Poxoréu, localizou o encerramento em **12/09/2025 às 08h59** no edital original e em **30/09/2025 às 08h59** na versão retificada. [Manifesto dos documentos municipais](dados/fontes-validacao.json)

O verificador confere o SHA-256 de cada PDF e compara os campos esperados, incluindo o arquivo e a página nos casos com prazo. Alguns cenários reutilizam os mesmos documentos em combinações diferentes. Os 14 resultados medem essa bateria específica. [Resultado da execução](validacao/resultado.txt) · [Verificação no GitHub Actions](https://github.com/danielgermano-data/leitor-de-retificacoes/actions/workflows/dados-publicos.yml)

<details>
<summary>Reproduzir com Python 3.12</summary>

Instale as dependências com `python -m pip install pypdf==6.14.2`. Na raiz do repositório, execute `python validar_corpus.py`.

</details>

## Executar

Requer Python 3.11 ou superior. Os dois arquivos de Poxoréu acompanham o repositório.

~~~sh
python -m pip install -r requirements.txt
python leitor.py dados/edital-original.pdf
python leitor.py
python leitor.py --exigir-prazo caminho/edital.pdf caminho/errata.pdf
~~~

A saída JSON traz `pregao`, `processo` quando identificado, `data` em formato ISO, `hora`, `arquivo`, `pagina` (contada a partir de 1) e `trecho`. O campo `referencia_horaria` cita a passagem que sustenta o horário de Brasília quando reconhecida. A consulta pode devolver `estado: revisar` e um motivo. Com `--exigir-prazo`, esse resultado produz código de saída 2.

## Casos verificados

| Pregão | Prazo nos documentos consultados | Particularidade |
| --- | --- | --- |
| Poxoréu (MT), 31/2025 | 12/09/2025 → 30/09/2025 às 08h59 | Edital completo e versão retificada. A suspensão isolada do calendário exige revisão. |
| Congonhas (MG), 90027/2025 | 03/09/2025 às 08h00 | A capa traz a sessão às 09h. O encerramento das propostas está na página 2. |
| Corumbataí (SP), 25/2025 | 11/09/2025 às 08h59 | O edital usa “data limite de acolhimento” e quebra a indicação de fuso entre linhas. |
| Leme (SP), 061/2025 | 11/07/2025 → 22/07/2025 às 08h00 | O edital e a errata funcionam nas duas ordens de entrada. A abertura das propostas ocorre às 08h01. |
| Unaí (MG), 043/2025 | 24/07/2025 às 09h00 na errata | O início da disputa aparece às 09h10 na linha seguinte. |
| Congonhas (MG), 90041/2025 | 19/11/2025 às 08h00 | Segundo pregão do mesmo órgão, selecionado depois da implementação das regras de extração. |

A tabela descreve os documentos fornecidos. Cada arquivo tem endereço oficial e SHA-256 no [manifesto de validação](dados/fontes-validacao.json).

## Reproduzir a avaliação

~~~sh
python -m unittest -v
python validar_corpus.py
python validar_corpus.py --somente-cache
python leitor.py .cache-editais/leme-edital.pdf .cache-editais/leme.pdf
~~~

Os testes locais cobrem as regras, PDFs inválidos, proteção por senha e os dois documentos incluídos. A avaliação documental exerce 14 cenários em 11 PDFs de seis pregões. Dez cenários verificam data, hora, pregão, arquivo, página e campo citado. Quatro exigem revisão. O teste de ordem usa duas combinações dos mesmos arquivos. A primeira execução baixa os PDFs externos dos portais oficiais em `.cache-editais`. Em execuções seguintes, os hashes são verificados antes da leitura. Uma substituição do PDF pelo órgão exige conferir a nova versão antes de atualizar o manifesto. A opção `--cache` aceita uma pasta alternativa.

O GitHub Actions roda os testes locais em Python 3.11 e 3.13 a cada alteração. A execução manual também consulta os portais municipais e verifica o corpus.

## Decisões e limites

A extração usa regras textuais e preserva a página de origem. Ela reconhece campos de fim, término ou limite de recebimento, datas numéricas e por extenso e blocos de substituição da redação. Para combinar dois arquivos, compara os números do pregão, os identificadores disponíveis e o vínculo entre os documentos. O vínculo pode ser estabelecido por CNPJ comum ou por município comum e confirmação do prazo original citado na errata.

Uma data de sessão sozinha, dois prazos incompatíveis, uma solicitação de alteração, um aviso de suspensão ou várias retificações sem sequência comprovada exigem revisão. A versão trabalha com documentos textuais. OCR, reconstrução de cadeias de suspensão e reabertura, fusos além dos formatos documentados e consulta contínua a novas publicações ficam fora da cobertura avaliada. Os seis pregões compõem uma amostra de engenharia escolhida por formato, sem estimativa de acurácia nacional.

## Avaliação em órgãos de fora da amostra inicial

O teste externo acompanha o primeiro resultado em cada grupo, as correções e a repetição na versão final. Os arquivos e os gabaritos são públicos. [Relatório por documento e protocolo de seleção](avaliacoes/orgaos-ineditos/README.md)

~~~sh
python validar_ineditos.py
python validar_ineditos.py --somente-cache --grupo F
~~~

Além dos campos de encerramento, o leitor reconhece uma data de sessão como prazo quando encontra uma cláusula explícita que liga o envio à abertura. A resposta inclui `vinculo_com_sessao` com a página da cláusula. Para PDFs que posicionam caracteres separadamente, o leitor tenta reconstruir o texto das duas primeiras páginas a partir do layout. A leitura continua dependendo de uma camada de texto recuperável.
