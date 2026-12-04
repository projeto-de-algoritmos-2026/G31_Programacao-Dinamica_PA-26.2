# A cesta mais nutritiva que cabe no orçamento do PNAE

**Número do Grupo:** 31 &nbsp;·&nbsp; **Conteúdo da Disciplina:** Programação Dinâmica

O PNAE repassa alguns centavos por aluno por dia letivo. O que cabe nesse prato?

## Alunos

| Matrícula | Aluno |
| --- | --- |
| 222006534 | Anna Clara Cardoso Evangelista Brandão |
| 231026699 | Eduarda Domingos Rodrigues |

## Sobre

Dado o valor que o programa de alimentação escolar repassa por aluno por dia, e
as regras nutricionais que o cardápio precisa cumprir, **qual combinação de
alimentos entrega o maior aporte nutricional?** É o problema da mochila, com os
preços vindos dos microdados da POF e a composição nutricional vindo da tabela
TACO.

| | item da ementa | papel |
| --- | --- | --- |
| **4.3** | Mochila | algoritmo principal |
| **4.5** | Alinhamento de sequências | extensão |

A extensão não é enfeite: as duas bases chamam o mesmo alimento por nomes
diferentes — "Arroz, integral, cozido" de um lado, "Arroz polido" do outro — e
cruzar as duas exige distância de edição.

## Por que a mochila precisa de programação dinâmica

Se o problema fosse fracionário — comprar qualquer quantidade de qualquer
alimento — o guloso seria ótimo: bastaria ordenar por nutriente por real e
encher. Não haveria o que programar.

O que torna o problema uma mochila de verdade é que **uma refeição é um conjunto
de porções discretas**. Ou o alimento entra no cardápio numa porção padronizada,
ou não entra. Com a decisão binária por alimento, o guloso perde a garantia de
otimalidade, e dá para medir o quanto ele erra.

## Os dados

Os arquivos brutos não são versionados.

### Composição nutricional — TACO 4ª edição, NEPA/Unicamp

597 alimentos em 15 grupos, com energia, proteína, lipídios, carboidrato, fibra,
cálcio, ferro, sódio e vitamina C por 100 g.

Baixar em [nepa.unicamp.br/publicacoes/tabela-taco-excel](https://nepa.unicamp.br/publicacoes/tabela-taco-excel/)
e salvar em `data/raw/`. O carregamento procura por `Taco-4a-Edicao.xlsx` e,
não achando, por qualquer `.xlsx` da pasta cujo nome contenha "aco" — então o
nome com que o arquivo vier do site serve.

A leitura trata três marcadores da tabela: `Tr` (traço) vira zero, `*` (não
analisado) e célula vazia viram ausente.

### Preços — microdados da POF 2017-2018, IBGE

A caderneta de aquisição coletiva registra compra a compra: código do produto,
quantidade em quilos e valor em reais. O preço por quilo sai de **valor dividido
por quantidade**, ponderado pelo peso amostral — é uma escolha metodológica
nossa, e não um dado publicado pelo IBGE.

Usamos o campo `V8000_DEFLA`, e não o `V8000`. O dicionário do IBGE é explícito:
o valor deflacionado "deve ser utilizado no cálculo das estimativas pontuais".
A coleta durou doze meses, e sem deflacionar a média mistura preços de épocas
diferentes. Para os básicos a diferença é menor que 1%, mas para hortaliças
sazonais ela é grande: o **tomate muda 22,6%** entre os dois campos.

Os preços da POF estão em reais de **janeiro de 2018**. Para comparar com o
orçamento de 2026 aplicamos o IPCA acumulado do período, **×1,5630** (56,3% de
inflação de janeiro de 2018 a outubro de 2026), composto a partir das variações
anuais publicadas pelo IBGE. O fator está em `src/precos.py` como constante, com
a data de referência ao lado.

Baixar de [ftp.ibge.gov.br](https://ftp.ibge.gov.br/Orcamentos_Familiares/Pesquisa_de_Orcamentos_Familiares_2017_2018/Microdados/)
os arquivos `Dados_20230713.zip` e `Tradutores_20230713.zip`, e deixar em
`data/raw/`:

```
data/raw/CADERNETA_COLETIVA.txt
data/raw/Tradutor_Aquisicao_Alimentar.xls
```

### Regras do PNAE — Resolução CD/FNDE nº 4, de 26/02/2026

- Uma refeição em período parcial cobre **20%** das necessidades nutricionais
  diárias; duas ou mais, 30%; tempo integral, 70%.
- Mínimo de **280 g de frutas, legumes e verduras** por aluno por semana.
- **Sódio** até 600 mg numa refeição de período parcial.
- **Açúcar** e **gordura saturada** até 7% da energia cada.
- **200 dias letivos** por ano.

## Duas armadilhas dos dados

**A sentinela de valor não informado.** A POF usa `9999999.99` no campo de valor
quando a informação não existe, e isso não está no dicionário de variáveis. São
10.041 registros. Somados junto com o resto, eles fazem o quilo do arroz custar
**R$ 21.151,95**. Filtrando a sentinela, o arroz volta para **R$ 2,58** — que é
o preço de 2017-2018. O filtro tem teste próprio, porque é o tipo de erro que
passa despercebido: o resultado continua sendo um número.

**Carboidrato negativo na TACO.** Quatro alimentos — corimba, tucunaré, capa de
contra-filé e fígado de frango — trazem carboidrato levemente negativo, entre
−0,045 g e −0,007 g. Não é erro de digitação: a TACO calcula carboidrato *por
diferença*, subtraindo de 100 a umidade, a proteína, os lipídios e as cinzas, e
o arredondamento das parcelas pode passar de 100. São todos alimentos proteicos
com carboidrato essencialmente zero. Importa porque um nutriente negativo num
somatório de mochila vira valor de graça.

## O que saiu

Com 43 pares de alimentos conferidos à mão entre as duas bases, porção de 100 g
e preços corrigidos para 2026:

**AEE em contraturno — R$ 0,78 por aluno por dia**

| regra | energia | a cesta |
| --- | --- | --- |
| só o orçamento | **884 kcal** | óleo de soja |
| teto de 600 mg de sódio | 884 kcal | óleo de soja |
| mínimo de 56 g de hortifrúti | **478 kcal** | açúcar cristal, banana |

**Ensino médio em tempo integral — R$ 2,93 por aluno por dia**

| regra | energia | a cesta |
| --- | --- | --- |
| só o orçamento | **2.821 kcal** | arroz, açúcar cristal, açúcar refinado, banana, farinha de trigo, fubá, óleo |
| teto de 1.400 mg de sódio | 2.821 kcal | a mesma |
| mínimo de 104 g de hortifrúti | **2.532 kcal** | troca o fubá pela batata |

Três leituras saem daí.

**Maximizar energia sozinha dá óleo puro.** Com 78 centavos, a resposta ótima
para "quanta caloria cabe no prato" é uma porção de óleo de soja. O algoritmo
está certo; a pergunta é que estava mal feita. É o que justifica as restrições
existirem.

**O teto de sódio não morde.** Em nenhum dos dois orçamentos ele muda a cesta,
porque os alimentos crus e baratos quase não têm sódio — a cesta ótima soma
14 mg contra um teto de 600. A regra do sódio existe para conter o ultra
processado, e o ultraprocessado já perde na conta de caloria por centavo.

**A regra do hortifrúti tem preço, e o preço depende de como se modela a
porção.** Exigir os 56 g custa 46% da energia no orçamento do AEE com porções de
100 g. Mas esse número não é do mundo, é do modelo — ver a seção seguinte.

### A porção de 100 g muda a conclusão?

Tratar toda porção como 100 g é uma escolha nossa, e a pergunta óbvia é se o
resultado depende dela. Medimos, no orçamento do AEE:

| porção | energia máxima | com hortifrúti | custo da regra | energia de gordura e açúcar | itens na cesta |
| --- | --- | --- | --- | --- | --- |
| 25 g | 773 kcal | 636 kcal | 18% | 54% | 7 |
| 50 g | 847 kcal | 641 kcal | 24% | 98% | 4 |
| **100 g** | **884 kcal** | **478 kcal** | **46%** | **100%** | **1** |
| 150 g | 580 kcal | 137 kcal | 76% | 100% | 1 |
| 200 g | 774 kcal | 74 kcal | 90% | 100% | 1 |

**O achado principal resiste.** Em todas as porções testadas a cesta ótima é
dominada por gordura e açúcar — de 54% a 100% da energia. Maximizar caloria
escolhe caloria barata, e isso não é artefato de modelagem.

**O custo da regra do hortifrúti não resiste.** Ele vai de 18% a 90% conforme a
porção, então o "46%" é uma propriedade do modelo e não dos dados. O que se pode
afirmar é o sinal: a regra sempre custa energia, e custa mais quanto maior a
porção, porque num orçamento de 78 centavos uma porção grande é uma compra do
tipo tudo ou nada.

A energia máxima também não cresce com a porção — 884 kcal com 100 g contra
580 kcal com 150 g. É o efeito da integralidade: porção grande desperdiça
orçamento que não dá para completar com mais nada.

**Por que não usamos porções realistas.** A POF publica uma Tabela de Medidas
Caseiras, e 33 dos nossos 43 produtos aparecem nela — "arroz, colher de servir,
45 g". Só que essas medidas são do alimento **preparado**, e o nosso preço é do
alimento **comprado**: um quilo de arroz cru vira cerca de dois quilos e meio de
arroz cozido. Ligar os dois exige um fator de rendimento de cocção por alimento,
que não temos e não quisemos estimar no olho. Fica registrado como o próximo
passo, e não como algo que foi feito.

## Estrutura

```
src/taco.py          leitura da tabela nutricional
src/precos.py        caderneta da POF e o preço por quilo
src/mochila.py       a programação dinâmica, com e sem restrições
src/cesta.py         junta as duas bases e aplica as regras do PNAE
src/alinhamento.py   distância de edição e o casamento dos nomes
tests/               um arquivo de teste por módulo
```

## Instalação

Requer **Python 3.10 ou mais novo**. Os comandos rodam da raiz do repositório.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Uso

Os módulos rodam sozinhos pela linha de comando:

```bash
python -m src.taco           # os 597 alimentos, por grupo
python -m src.precos         # os produtos com preço estimado
python -m src.mochila        # o contraexemplo em que o guloso perde
python -m src.cesta          # a cesta ótima sob as regras do PNAE
python -m src.alinhamento    # exemplos de alinhamento entre as duas bases
```

## Testes

```bash
python -m unittest discover
```

Os testes que dependem dos arquivos brutos são pulados quando eles não estão em
`data/raw/`, então a suíte roda num clone recém-feito, sem download.

Um deles, `tests/test_modulos.py`, vem do nosso trabalho anterior: ele importa
todo módulo de `src/` e confere todo `from src...` do projeto contra os módulos
que existem de fato. Existe porque uma vez a suíte passou com o repositório
quebrado.

## Trabalho anterior do grupo

O guarda de módulos e o formato da divisão por fronteira de arquivo vêm do nosso
trabalho de Dividir e Conquistar, em
[G31_Dividir-e-Conquistar_PA-26.2](https://github.com/projeto-de-algoritmos-2026/G31_Dividir-e-Conquistar_PA-26.2).

## Referências

- KLEINBERG, J.; TARDOS, É. *Algorithm Design*, cap. 6 — Dynamic Programming.
- CORMEN, T. H. et al. *Introduction to Algorithms*, 3. ed., cap. 15.
- NEPA/UNICAMP. *Tabela Brasileira de Composição de Alimentos — TACO*, 4. ed.
- IBGE. *Pesquisa de Orçamentos Familiares 2017-2018 — Microdados.*
- BRASIL. Resolução CD/FNDE nº 4, de 26 de fevereiro de 2026.
