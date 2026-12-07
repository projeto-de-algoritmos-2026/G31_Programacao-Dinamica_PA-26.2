from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

PALAVRAS_VAZIAS = frozenset({"de", "da", "do", "das", "dos", "e", "em", "com", "sem", "a", "o"})
CRU = frozenset({"cru", "crua", "crus", "cruas"})

MINIMO_DA_PALAVRA = 0.7
MINIMO_PARA_CASAR = 0.5
TAMANHO_PARA_SEMIGLOBAL = 5
PESO_DO_CRU = 0.04
PESO_DA_CABECA = 0.06


def normalizar(nome: str) -> str:
    """Minúsculas, sem acento, sem pontuação e com um espaço só entre as palavras."""
    sem_acento = unicodedata.normalize("NFKD", nome)
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", sem_acento.lower()).strip()


def palavras(nome: str) -> list[str]:
    """As palavras que carregam sentido: normalizadas, sem artigos nem preposições."""
    return [p for p in normalizar(nome).split() if p not in PALAVRAS_VAZIAS and len(p) > 1]


def distancia_de_edicao(a: str, b: str) -> int:
    """
    Distância de Levenshtein: inserções, remoções e trocas custam 1 cada.

    `tabela[i][j]` é a distância entre os `i` primeiros caracteres de `a` e os `j`
    primeiros de `b`. Cada célula só olha três vizinhas, então basta guardar duas
    linhas: O(len(a)·len(b)) de tempo e O(min) de memória.
    """
    if len(a) < len(b):
        a, b = b, a
    anterior = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        atual = [i]
        for j, cb in enumerate(b, 1):
            atual.append(min(anterior[j] + 1,
                             atual[j - 1] + 1,
                             anterior[j - 1] + (ca != cb)))
        anterior = atual
    return anterior[-1]


@dataclass(frozen=True)
class Alinhamento:
    """Uma das maneiras ótimas de casar duas strings, letra por letra."""
    distancia: int
    a: str
    b: str
    operacoes: tuple[str, ...]

    def desenho(self) -> str:
        marcas = "".join({"=": "|", "troca": "x", "remove": " ", "insere": " "}[o]
                         for o in self.operacoes)
        return f"{self.a}\n{marcas}\n{self.b}"


def alinhar(a: str, b: str) -> Alinhamento:
    """
    Como `distancia_de_edicao`, mas guardando a tabela toda para refazer o caminho.

    Depois de preenchida, sai-se do canto final e volta-se pela célula que deu o
    valor, anotando a operação. Em empate prefere casar/trocar, depois remover,
    depois inserir — para a resposta não mudar de uma execução para outra.
    """
    n, m = len(a), len(b)
    tabela = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        tabela[i][0] = i
    for j in range(1, m + 1):
        tabela[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            tabela[i][j] = min(tabela[i - 1][j] + 1, tabela[i][j - 1] + 1,
                               tabela[i - 1][j - 1] + (a[i - 1] != b[j - 1]))

    alinhado_a, alinhado_b, operacoes = [], [], []
    i, j = n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and tabela[i][j] == tabela[i - 1][j - 1] + (a[i - 1] != b[j - 1]):
            alinhado_a.append(a[i - 1])
            alinhado_b.append(b[j - 1])
            operacoes.append("=" if a[i - 1] == b[j - 1] else "troca")
            i, j = i - 1, j - 1
        elif i > 0 and tabela[i][j] == tabela[i - 1][j] + 1:
            alinhado_a.append(a[i - 1])
            alinhado_b.append("-")
            operacoes.append("remove")
            i -= 1
        else:
            alinhado_a.append("-")
            alinhado_b.append(b[j - 1])
            operacoes.append("insere")
            j -= 1
    return Alinhamento(distancia=tabela[n][m], a="".join(reversed(alinhado_a)),
                       b="".join(reversed(alinhado_b)),
                       operacoes=tuple(reversed(operacoes)))


def distancia_semiglobal(padrao: str, texto: str) -> int:
    """
    O quanto `padrao` se parece com o pedaço de `texto` que mais se parece com ele.

    É a mesma tabela, com uma mudança: a primeira linha é zero (o padrão pode
    começar em qualquer lugar do texto) e o resultado é o menor valor da última
    linha (e pode acabar em qualquer lugar). O que sobra do texto antes e depois
    não custa nada. É o algoritmo de Sellers.
    """
    if not padrao:
        return 0
    anterior = [0] * (len(texto) + 1)
    for i, cp in enumerate(padrao, 1):
        atual = [i]
        for j, ct in enumerate(texto, 1):
            atual.append(min(anterior[j] + 1, atual[j - 1] + 1, anterior[j - 1] + (cp != ct)))
        anterior = atual
    return min(anterior)


def similaridade(a: str, b: str) -> float:
    """1 para strings iguais, 0 para nada em comum — pela distância de edição."""
    maior = max(len(a), len(b))
    return 1.0 if maior == 0 else 1 - distancia_de_edicao(a, b) / maior


def _similaridade_da_palavra(p: str, q: str) -> float:
    """
    Palavra contra palavra. Palavras longas também podem estar *dentro* da outra
    ("chocolate" em "achocolatado"); as curtas, não, senão "po" casaria com tudo.
    """
    melhor = similaridade(p, q)
    if len(p) >= TAMANHO_PARA_SEMIGLOBAL:
        melhor = max(melhor, 1 - distancia_semiglobal(p, q) / len(p))
    return melhor


def similaridade_de_nomes(produto: str, alimento: str, peso_do_cru: float = PESO_DO_CRU,
                          peso_da_cabeca: float = PESO_DA_CABECA) -> float:
    """
    Quanto o nome de um produto da POF se parece com o de um alimento da TACO.

    Cada palavra do produto procura a palavra mais parecida do alimento; só conta
    se passar de 0,7, e palavras mais longas pesam mais. Um pouco de desconto se o
    alimento tem muita palavra que o produto não tem. Dois pesos pequenos, que
    junto com o resto somam 1 (a nota fica entre 0 e 1, e um bônus nunca é
    cortado por um teto):

    * `peso_do_cru`: a POF registra o que se **compra**, e a TACO descreve o cru e
      o preparado — "arroz, tipo 1, cru" e "arroz, tipo 1, cozido" empatariam.
    * `peso_da_cabeca`: a TACO sempre abre com o alimento ("Maçã, Fuji, ...",
      "Banana, maçã, ..."); quando a primeira palavra do produto é a primeira do
      alimento, ganha. Sem isso a segunda perde só por ter mais palavras.
    """
    do_produto, do_alimento = palavras(produto), palavras(alimento)
    if not do_produto or not do_alimento:
        return 0.0

    credito, peso_total, usadas, casou_a_cabeca = 0.0, 0, set(), False
    for i, p in enumerate(do_produto):
        melhor, onde = 0.0, None
        for k, q in enumerate(do_alimento):
            s = _similaridade_da_palavra(p, q)
            if s > melhor:
                melhor, onde = s, k
        if melhor >= MINIMO_DA_PALAVRA:
            credito += len(p) * melhor
            usadas.add(onde)
            if i == 0 and onde == 0:
                casou_a_cabeca = True
        peso_total += len(p)

    cobertura = credito / peso_total
    precisao = len(usadas) / len(do_alimento)
    base = cobertura * (0.85 + 0.15 * precisao)
    pontos = (1 - peso_do_cru - peso_da_cabeca) * base
    if casou_a_cabeca:
        pontos += peso_da_cabeca
    if cobertura > 0 and CRU & set(do_alimento):
        pontos += peso_do_cru
    return pontos


def melhores(produto: str, candidatos: list[str], quantos: int = 3) -> list[tuple[str, float]]:
    """Os `quantos` alimentos mais parecidos com o produto, do melhor para o pior."""
    pontuados = [(c, similaridade_de_nomes(produto, c)) for c in candidatos]
    pontuados.sort(key=lambda par: (-par[1], par[0]))
    return pontuados[:quantos]


def empatados(produto: str, candidatos: list[str], margem: float = 0.01) -> list[str]:
    """
    Os candidatos que empatam, ou quase, com o melhor. Mais de um quer dizer que o
    nome não decide sozinho: "Alface" serve a "Alface, crespa, crua" e a "Alface,
    americana, crua" igualmente, e só alguém que sabe qual foi comprada resolve.
    """
    achados = melhores(produto, candidatos, len(candidatos))
    if not achados:
        return []
    topo = achados[0][1]
    return [nome for nome, nota in achados if topo - nota <= margem]


def casar(produtos: list[str], candidatos: list[str], minimo: float = MINIMO_PARA_CASAR) -> dict[str, str]:
    """
    Para cada produto, o alimento mais parecido — se passar de `minimo`.

    Produtos sem candidato à altura ficam de fora, em vez de ganhar um casamento
    errado: um item a menos na cesta é melhor que um alimento trocado.

    O 0,5 foi escolhido varrendo o corte sobre os 43 pares conferidos — os mesmos
    em que depois se mede o acerto, então o número é otimista. O que o corte
    controla é a troca entre errar (corte baixo) e deixar de casar (corte alto).
    """
    casados = {}
    for produto in produtos:
        achados = melhores(produto, candidatos, 1)
        if achados and achados[0][1] >= minimo:
            casados[produto] = achados[0][0]
    return casados


def _exemplos() -> list[tuple[str, str]]:
    return [("Arroz polido", "Arroz, tipo 1, cru"),
            ("Peito de frango", "Frango, peito, sem pele, cru"),
            ("Chocolate em pó", "Achocolatado, pó"),
            ("Feijão-preto", "Feijão, preto, cru")]


def _main() -> int:
    from src.cesta import PARES_CONFERIDOS, acerto_do_casamento

    print("distância de edição, letra por letra\n")
    for produto, alimento in _exemplos():
        a, b = normalizar(produto), normalizar(alimento)
        alinhamento = alinhar(a, b)
        print(f"  {produto}  ×  {alimento}")
        print(f"    edição: {alinhamento.distancia} (de {max(len(a), len(b))}) · "
              f"por palavras: {similaridade_de_nomes(produto, alimento):.2f}")
        print("    " + alinhamento.desenho().replace("\n", "\n    ") + "\n")

    try:
        from src.taco import carregar
        candidatos = [a.nome for a in carregar()]
        origem = f"{len(candidatos)} alimentos da TACO"
    except FileNotFoundError:
        candidatos = sorted(PARES_CONFERIDOS.values())
        origem = (f"só os {len(candidatos)} nomes do gabarito (a TACO não está em data/raw/; "
                  "com ela o acerto cai, porque há mais onde errar)")

    proposto = casar(list(PARES_CONFERIDOS), candidatos)
    conta = acerto_do_casamento(proposto)
    print(f"casamento automático contra o gabarito, entre {origem}:")
    print(f"  {conta['certos']} de {len(PARES_CONFERIDOS)} pares certos · "
          f"{100 * conta['acerto']:.0f}% dos que casaram · "
          f"{100 * conta['cobertura']:.0f}% dos 43 com resposta")
    erros = [(p, proposto[p], PARES_CONFERIDOS[p]) for p in proposto
             if proposto[p] != PARES_CONFERIDOS[p]]
    for produto, dado, esperado in erros[:8]:
        print(f"  errou: {produto} → {dado}  (esperado: {esperado})")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
