# A cesta mais nutritiva que cabe no orçamento do PNAE

**Número do Grupo:** 31 &nbsp;·&nbsp; **Conteúdo da Disciplina:** Programação Dinâmica

O PNAE repassa alguns centavos por aluno por dia letivo. O que cabe nesse prato?

## Alunos

| Matrícula | Aluno |
| --- | --- |
| 222006534 | Anna Clara Cardoso Evangelista Brandão |
| 231026699 | Eduarda Domingos Rodrigues |

## Vídeo de apresentação

[![A cesta mais nutritiva que cabe no orçamento do PNAE](https://img.youtube.com/vi/rVy88-4Ep20/maxresdefault.jpg)](https://www.youtube.com/watch?v=rVy88-4Ep20)

▶️ **Assista no YouTube** → https://www.youtube.com/watch?v=rVy88-4Ep20

Cinco minutos. A Anna apresenta a pergunta, as duas bases de dados e a mochila;
a Eduarda mostra a tabela da programação dinâmica, o casamento dos nomes entre
as bases e a comparação com o guloso.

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

## O guloso: a régua que a programação dinâmica tem de bater
 
Se a mochila fosse **fracionária** — comida comprada em qualquer quantidade, 180 g de
arroz, 43 g de feijão —, bastaria ordenar os alimentos por energia por centavo e
encher: é o guloso, O(n log n), e é provadamente ótimo. O trabalho morreria aí. O que
salva o problema é que uma refeição é feita de **porções**: ou o alimento entra no
cardápio numa porção padronizada, ou não entra. Com a decisão binária, o guloso perde a
garantia, e `src/guloso.py` existe para medir o quanto.
 
Tem a mesma assinatura da mochila, `(itens, orcamento_centavos) -> (valor, escolhidos)`,
e é isso que permite trocar um pelo outro no teste.
 
| função | o que faz |
| --- | --- |
| `guloso` | por energia por centavo, pulando o que não cabe mais. O que é de graça entra sempre |
| `guloso_corrigido` | o guloso ou o melhor alimento isolado que cabe — o que der mais |
| `mochila_fracionaria` | o caso em que o guloso é ótimo; seu valor é um **teto** para a DP |
| `comparar` | os quatro valores lado a lado e os gaps, para um orçamento |
 
**O caso de livro-texto** (Cormen, cap. 16): três itens de valor 60, 100 e 120 e peso
10, 20 e 30, capacidade 50. Fracionário: 240. Programação dinâmica: 220. Guloso por
densidade: 160. Está em `tests/test_guloso.py`.
 
**Sem a correção, o guloso não tem garantia.** Um alimento de 1 centavo e 2 kcal contra
um de *W* centavos e *W* kcal, com orçamento *W*: o guloso pega o barato e o outro deixa
de caber. O gap é 1 − 2/*W* — 98% com *W* = 100, 99,8% com *W* = 1000. Com a correção
(comparar com o melhor alimento isolado) o resultado é sempre **pelo menos metade do
ótimo** (Kleinberg & Tardos, cap. 11). Conferimos em 397 instâncias sorteadas: o guloso
simples errou em 129, com pior razão de 22,7%; o corrigido nunca ficou abaixo de 73,3%.
 
**Nos dados reais.** Na cesta real de 8 alimentos (preço da POF, energia da TACO), com
orçamentos de 1 a 400 centavos por aluno por dia:
 
| | |
| --- | --- |
| orçamentos em que o guloso perde da DP | **21 de 400** (5,2%) |
| pior gap | **1,8%**, em 177 centavos |
| gap médio, onde perde | 0,5% |
| custo da integralidade, orçamento do AEE (78 centavos) | 18,5% abaixo do teto fracionário |
 
O resultado é honesto: **na cesta real o guloso quase sempre empata com a DP**, e perde
pouco quando perde. O que a DP compra não é uma cesta muito melhor; é a *garantia* de
que nenhuma cesta melhor existe. E com poucos alimentos a cesta inteira cabe num
orçamento folgado (293 centavos, médio integral), então o gap é zero por falta de
escolha, não por mérito do guloso.
 
> **A preencher:** o mesmo quadro com os 43 pares da TACO e da POF
> (`python -m src.validacao`, com os arquivos em `data/raw/`), e a tabela do gap por
> porção (25 a 200 g), que o script gera sozinho.
 
## O alinhamento: casar os nomes das duas bases (extensão, item 4.5)
 
A POF diz "Arroz polido"; a TACO, "Arroz, tipo 1, cru". Cruzar as duas exige medir o
quanto dois nomes se parecem, e a medida é a **distância de edição**: o menor número de
inserções, remoções e trocas de letra que transforma um nome no outro (`src/alinhamento.py`).
É programação dinâmica, como a mochila: `tabela[i][j]` é a distância entre os `i`
primeiros caracteres de um nome e os `j` primeiros do outro, e cada célula depende de
três vizinhas — apagar, inserir ou casar/trocar. O(m·n) de tempo.
 
Três níveis, do mais simples ao que de fato casa as bases:
 
1. **Letra a letra** (`distancia_de_edicao`, `alinhar`). `alinhar` guarda a tabela inteira
   e refaz o caminho para mostrar as letras casando — é o que a interface desenha.
2. **Semiglobal** (`distancia_semiglobal`, algoritmo de Sellers). A primeira linha da
   tabela é zero e o resultado é o menor valor da última: o padrão casa com o melhor
   *pedaço* do texto, e o que sobra nas pontas não custa. É o que impede os
   qualificadores da TACO ("cru", "sem pele") de contarem como erro.
3. **Palavra a palavra** (`similaridade_de_nomes`). Cada palavra do produto procura a mais
   parecida do alimento; só conta se passar de 0,7. Isso resolve a ordem trocada ("Peito
   de frango" × "Frango, peito, sem pele, cru") e a palavra dentro de outra
   ("chocolate" em "achocolatado").
 
Dois pesos pequenos, que somam 1 com o resto da nota: o alimento **cru** ganha (a POF
registra o que se *compra*; "arroz, tipo 1, cru" e "arroz, tipo 1, cozido" empatariam), e
ganha quem abre com a mesma palavra (a TACO sempre abre com o alimento).
 
**O que mede.** Contra os 43 pares conferidos à mão, o corte de 0,5 dá:
 
| lista de candidatos | certos | errados | sem casar |
| --- | --- | --- | --- |
| os 43 nomes do gabarito (lista fechada, mais fácil) | 40 | 0 | 3 |
 
> **A preencher:** o mesmo quadro contra a TACO inteira (597 alimentos), com
> `python -m src.alinhamento` e os arquivos em `data/raw/`. Com mais candidatos há mais
> onde errar, e esse é o número que vale.
 
**Os limites, ditos com todas as letras.** O que sobra de erro não é de letra. "Arroz
polido" e "Arroz, tipo 1" são o mesmo arroz, mas não têm letra em comum (nota 0,44, abaixo
do corte). "Alface" empata entre as variedades da TACO, porque a POF não diz qual foi
comprada — `empatados` expõe esses casos. "Banana-d'água" é "nanica" na TACO. Distância de
edição resolve grafia, ordem e qualificador; **sinônimo ela não resolve**. Produtos sem
candidato à altura ficam de fora, em vez de ganhar um casamento errado.
 
O corte de 0,5 e os dois pesos foram escolhidos olhando os mesmos 43 pares em que depois se
mede o acerto, então o número é otimista. O corte controla a troca entre errar (corte
baixo) e deixar de casar (corte alto), e `python -m src.validacao` mostra a tabela inteira.
 
## Validação
 
```bash
python -m src.validacao                      # usa TACO e POF se estiverem em data/raw/
python -m src.validacao --sem-dados          # só com a cesta real de 8 alimentos
python -m src.validacao --forca-bruta-ate 22 # a curva da força bruta mais longa
```
 
Gera em `resultados/`: `validacao.md` (o relatório), `gap_orcamento.svg`, `tempo_itens.svg`,
`tempo_orcamento.svg` e `gap_orcamento.csv`. Os gráficos são SVG escritos à mão, sem
biblioteca — a mesma ideia do trabalho de Dividir e Conquistar.
 
O relatório responde quatro perguntas:
 
1. **Quanto o guloso erra?** O gap contra a DP em todos os orçamentos, nos dados reais.
2. **Ele tem garantia?** O contraexemplo extremo, e a garantia de metade do corrigido
   conferida em instâncias sorteadas.
3. **Quanto custa cada um?** Tempo conforme o número de alimentos (a força bruta é O(2ⁿ),
   a DP O(n·W), o guloso O(n log n)) e conforme o orçamento *W*. A DP cresce com a
   **capacidade**, não só com o número de itens. A força bruta é conferida contra a DP
   onde as duas rodam: sempre o mesmo valor.
4. **Quanto o casamento acerta?** A tabela por corte.
 
O gap vem de dados reais; as medidas de tempo e a checagem da garantia usam instâncias
**sorteadas**, e o relatório diz isso em cada seção.
 
## Interface
 
```bash
streamlit run app.py
```
 
Três abas. **A cesta**: escolhe a etapa (AEE ou médio integral) ou outro orçamento, a
porção, a regra do PNAE (sódio ou hortifrúti) e o algoritmo; mostra a cesta, a energia, o
sódio e os gramas de hortifrúti. **Onde o guloso perde**: o gap em qualquer orçamento, a
curva de 1 a 400 centavos e o contraexemplo extremo. **Casar os nomes**: dois nomes,
a distância de edição e o alinhamento desenhado letra por letra, e os cinco candidatos
mais parecidos na TACO para cada produto do gabarito. Sem a TACO e a POF em `data/raw/`
o app roda com a cesta real de 8 alimentos e avisa na barra lateral.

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
source .venv/bin/activate
pip install -r requirements.txt
```

## Uso

Os módulos rodam sozinhos pela linha de comando:

```bash
python -m src.taco
python -m src.precos
python -m src.mochila
python -m src.cesta
python -m src.alinhamento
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
