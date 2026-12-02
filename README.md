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

## Estrutura

```
src/taco.py          leitura da tabela nutricional
src/precos.py        caderneta da POF e o preço por quilo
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
