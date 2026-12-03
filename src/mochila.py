from __future__ import annotations

from dataclasses import dataclass

PASSO_DE_SODIO_MG = 10
PASSO_DE_HORTIFRUTI_G = 1


@dataclass(frozen=True)
class Item:
    nome: str
    centavos: int
    kcal: float
    gramas: float
    hortifruti: bool = False
    sodio_mg: float = 0.0

    def __post_init__(self):
        if self.centavos < 0:
            raise ValueError(f"{self.nome}: custo negativo")
        if self.kcal < 0:
            raise ValueError(f"{self.nome}: valor negativo")
        if self.sodio_mg < 0:
            raise ValueError(f"{self.nome}: sódio negativo")


def _validar(itens: list[Item], orcamento_centavos: int) -> None:
    if orcamento_centavos < 0:
        raise ValueError("o orçamento não pode ser negativo")
    for item in itens:
        if not isinstance(item, Item):
            raise TypeError("a mochila recebe uma lista de Item")


def mochila(itens: list[Item], orcamento_centavos: int) -> tuple[float, list[int]]:
    _validar(itens, orcamento_centavos)
    if not itens or orcamento_centavos == 0:
        return 0.0, []

    largura = orcamento_centavos + 1
    melhor = [0.0] * largura
    escolhas = [bytearray(largura) for _ in itens]

    for indice, item in enumerate(itens):
        custo = item.centavos
        if custo > orcamento_centavos:
            continue
        marcas = escolhas[indice]
        for teto in range(orcamento_centavos, custo - 1, -1):
            candidato = melhor[teto - custo] + item.kcal
            if candidato > melhor[teto]:
                melhor[teto] = candidato
                marcas[teto] = 1

    escolhidos = []
    sobra = orcamento_centavos
    for indice in range(len(itens) - 1, -1, -1):
        if escolhas[indice][sobra]:
            escolhidos.append(indice)
            sobra -= itens[indice].centavos
    escolhidos.reverse()
    return melhor[orcamento_centavos], escolhidos


def mochila_com_sodio(
    itens: list[Item],
    orcamento_centavos: int,
    sodio_maximo_mg: float,
    passo_mg: int = PASSO_DE_SODIO_MG,
) -> tuple[float, list[int]]:
    _validar(itens, orcamento_centavos)
    if sodio_maximo_mg < 0:
        raise ValueError("o limite de sódio não pode ser negativo")
    if passo_mg <= 0:
        raise ValueError("o passo de sódio tem de ser positivo")
    if not itens or orcamento_centavos == 0:
        return 0.0, []

    faixas = int(sodio_maximo_mg // passo_mg) + 1
    largura = orcamento_centavos + 1
    celulas = largura * faixas
    melhor = [0.0] * celulas
    escolhas = [bytearray(celulas) for _ in itens]

    for indice, item in enumerate(itens):
        custo = item.centavos
        gasto_de_sodio = int(-(-item.sodio_mg // passo_mg))
        if custo > orcamento_centavos or gasto_de_sodio >= faixas:
            continue
        marcas = escolhas[indice]
        for teto in range(orcamento_centavos, custo - 1, -1):
            base_atual = teto * faixas
            base_anterior = (teto - custo) * faixas
            for sal in range(faixas - 1, gasto_de_sodio - 1, -1):
                candidato = melhor[base_anterior + sal - gasto_de_sodio] + item.kcal
                if candidato > melhor[base_atual + sal]:
                    melhor[base_atual + sal] = candidato
                    marcas[base_atual + sal] = 1

    escolhidos = []
    sobra = orcamento_centavos
    sal = faixas - 1
    for indice in range(len(itens) - 1, -1, -1):
        if escolhas[indice][sobra * faixas + sal]:
            escolhidos.append(indice)
            sobra -= itens[indice].centavos
            sal -= int(-(-itens[indice].sodio_mg // passo_mg))
    escolhidos.reverse()
    return melhor[orcamento_centavos * faixas + faixas - 1], escolhidos


def mochila_com_hortifruti(
    itens: list[Item],
    orcamento_centavos: int,
    gramas_minimas: float,
    passo_g: int = PASSO_DE_HORTIFRUTI_G,
) -> tuple[float, list[int]]:
    _validar(itens, orcamento_centavos)
    if gramas_minimas < 0:
        raise ValueError("o mínimo de hortifrúti não pode ser negativo")
    if passo_g <= 0:
        raise ValueError("o passo de hortifrúti tem de ser positivo")
    if gramas_minimas == 0:
        return mochila(itens, orcamento_centavos)

    alvo = int(-(-gramas_minimas // passo_g))
    faixas = alvo + 1
    largura = orcamento_centavos + 1
    celulas = largura * faixas
    impossivel = float("-inf")
    melhor = [impossivel] * celulas
    for teto in range(largura):
        melhor[teto * faixas] = 0.0
    origens = [[0] * celulas for _ in itens]

    for indice, item in enumerate(itens):
        custo_do_item = item.centavos
        if custo_do_item > orcamento_centavos:
            continue
        ganho = int(item.gramas // passo_g) if item.hortifruti else 0
        veio_de = origens[indice]
        for teto in range(orcamento_centavos, custo_do_item - 1, -1):
            base_atual = teto * faixas
            base_anterior = (teto - custo_do_item) * faixas
            for verdes in range(faixas):
                anterior = melhor[base_anterior + verdes]
                if anterior == impossivel:
                    continue
                destino = min(alvo, verdes + ganho)
                candidato = anterior + item.kcal
                if candidato > melhor[base_atual + destino]:
                    melhor[base_atual + destino] = candidato
                    veio_de[base_atual + destino] = verdes + 1

    sobra = max(range(largura), key=lambda teto: melhor[teto * faixas + alvo])
    alvo_final = sobra * faixas + alvo
    if melhor[alvo_final] == impossivel:
        return float("-inf"), []

    escolhidos = []
    verdes = alvo
    for indice in range(len(itens) - 1, -1, -1):
        marca = origens[indice][sobra * faixas + verdes]
        if not marca:
            continue
        escolhidos.append(indice)
        sobra -= itens[indice].centavos
        verdes = marca - 1
    escolhidos.reverse()
    return melhor[alvo_final], escolhidos


def custo(itens: list[Item], escolhidos: list[int]) -> int:
    return sum(itens[i].centavos for i in escolhidos)


def resumo(itens: list[Item], escolhidos: list[int]) -> dict[str, float]:
    return {
        "centavos": sum(itens[i].centavos for i in escolhidos),
        "kcal": sum(itens[i].kcal for i in escolhidos),
        "gramas": sum(itens[i].gramas for i in escolhidos),
        "sodio_mg": sum(itens[i].sodio_mg for i in escolhidos),
        "gramas_hortifruti": sum(itens[i].gramas for i in escolhidos if itens[i].hortifruti),
        "itens": len(escolhidos),
    }


ORCAMENTO_AEE = 78
ORCAMENTO_DO_CONTRAEXEMPLO = 177

CESTA_REAL = [
    Item("óleo de soja", 38, 884.0, 100.0, False, 0.0),
    Item("açúcar cristal", 19, 387.0, 100.0, False, 0.0),
    Item("arroz polido", 26, 358.0, 100.0, False, 1.0),
    Item("feijão-preto", 44, 324.0, 100.0, False, 0.0),
    Item("batata-inglesa", 50, 129.0, 200.0, True, 0.0),
    Item("ovo de galinha", 45, 72.0, 50.0, False, 84.0),
    Item("banana-d'água", 26, 92.0, 100.0, True, 0.0),
    Item("cenoura", 28, 34.0, 100.0, True, 3.3),
]

CONTRAEXEMPLO = CESTA_REAL


def guloso_por_densidade(itens: list[Item], orcamento_centavos: int) -> tuple[float, list[int]]:
    ordem = sorted(
        (i for i in range(len(itens)) if itens[i].centavos > 0),
        key=lambda i: itens[i].kcal / itens[i].centavos,
        reverse=True,
    )
    sobra, valor, escolhidos = orcamento_centavos, 0.0, []
    for indice in ordem:
        if itens[indice].centavos <= sobra:
            sobra -= itens[indice].centavos
            valor += itens[indice].kcal
            escolhidos.append(indice)
    return valor, sorted(escolhidos)


def _nomes(itens: list[Item], escolhidos: list[int]) -> str:
    return ", ".join(itens[i].nome for i in escolhidos)


def _main() -> int:
    print("oito alimentos, com preço da POF e composição da TACO:\n")
    for item in CESTA_REAL:
        print(f"  {item.nome:<16} {item.gramas:>4.0f} g · {item.centavos:>3} centavos "
              f"· {item.kcal:>5.0f} kcal · {item.kcal / item.centavos:>5.1f} kcal por centavo")

    valor, escolhidos = mochila(CESTA_REAL, ORCAMENTO_AEE)
    print(f"\n[{ORCAMENTO_AEE} centavos, o per capita do AEE]")
    print(f"  máximo de energia: {valor:.0f} kcal")
    print(f"  cesta: {_nomes(CESTA_REAL, escolhidos)}")
    print("  é a resposta certa para a pergunta errada: maximizar caloria")
    print("  sozinha escolhe as calorias mais baratas do mercado.")

    orcamento = ORCAMENTO_DO_CONTRAEXEMPLO
    otimo, escolha_otima = mochila(CESTA_REAL, orcamento)
    aproximado, escolha_gulosa = guloso_por_densidade(CESTA_REAL, orcamento)
    print(f"\n[{orcamento} centavos, onde o guloso perde]")
    print(f"  guloso por kcal/centavo: {aproximado:>6.0f} kcal · {_nomes(CESTA_REAL, escolha_gulosa)}")
    print(f"  programação dinâmica:    {otimo:>6.0f} kcal · {_nomes(CESTA_REAL, escolha_otima)}")
    print(f"  o guloso fica {100 * (1 - aproximado / otimo):.1f}% abaixo do ótimo")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
