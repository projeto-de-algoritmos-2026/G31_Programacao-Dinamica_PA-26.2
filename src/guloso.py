
from __future__ import annotations

from src.mochila import Item, mochila


def _validar(itens: list[Item], orcamento_centavos: int) -> None:
    if orcamento_centavos < 0:
        raise ValueError("o orçamento não pode ser negativo")
    for item in itens:
        if not isinstance(item, Item):
            raise TypeError("o guloso recebe uma lista de Item")


def _densidade(item: Item) -> float:
    """Energia por centavo; o que é de graça vale infinito (cabe sempre, e entra primeiro)."""
    return float("inf") if item.centavos == 0 else item.kcal / item.centavos


def _por_densidade(itens: list[Item]) -> list[int]:
    return sorted(range(len(itens)), key=lambda i: (-_densidade(itens[i]), i))


def guloso(itens: list[Item], orcamento_centavos: int) -> tuple[float, list[int]]:

    _validar(itens, orcamento_centavos)
    sobra, valor, escolhidos = orcamento_centavos, 0.0, []
    for i in _por_densidade(itens):
        if itens[i].centavos <= sobra:
            sobra -= itens[i].centavos
            valor += itens[i].kcal
            escolhidos.append(i)
    return valor, sorted(escolhidos)


def guloso_corrigido(itens: list[Item], orcamento_centavos: int) -> tuple[float, list[int]]:

    valor, escolhidos = guloso(itens, orcamento_centavos)
    cabem = [i for i in range(len(itens)) if itens[i].centavos <= orcamento_centavos]
    if cabem:
        melhor = max(cabem, key=lambda i: (itens[i].kcal, -i))
        if itens[melhor].kcal > valor:
            return itens[melhor].kcal, [melhor]
    return valor, escolhidos


def mochila_fracionaria(itens: list[Item],
                        orcamento_centavos: int) -> tuple[float, dict[int, float]]:

    _validar(itens, orcamento_centavos)
    sobra, valor, fracoes = float(orcamento_centavos), 0.0, {}
    for i in _por_densidade(itens):
        item = itens[i]
        if sobra <= 0:
            break
        if item.centavos <= sobra:
            sobra -= item.centavos
            valor += item.kcal
            fracoes[i] = 1.0
        else:
            fracao = sobra / item.centavos
            valor += item.kcal * fracao
            fracoes[i] = fracao
            sobra = 0.0
    return valor, fracoes


def comparar(itens: list[Item], orcamento_centavos: int) -> dict[str, float]:

    otimo, _ = mochila(itens, orcamento_centavos)
    ingenuo, _ = guloso(itens, orcamento_centavos)
    corrigido, _ = guloso_corrigido(itens, orcamento_centavos)
    teto, _ = mochila_fracionaria(itens, orcamento_centavos)
    return {
        "orcamento": orcamento_centavos,
        "fracionario": teto,
        "dp": otimo,
        "guloso": ingenuo,
        "guloso_corrigido": corrigido,
        "gap_do_guloso": 1 - ingenuo / otimo if otimo > 0 else 0.0,
        "gap_do_corrigido": 1 - corrigido / otimo if otimo > 0 else 0.0,
        "gap_da_integralidade": 1 - otimo / teto if teto > 0 else 0.0,
    }


def _nomes(itens: list[Item], escolhidos: list[int]) -> str:
    return ", ".join(itens[i].nome for i in escolhidos) or "(nada)"


def _main() -> int:
    from src.mochila import CESTA_REAL, ORCAMENTO_DO_CONTRAEXEMPLO

    itens, orcamento = CESTA_REAL, ORCAMENTO_DO_CONTRAEXEMPLO
    r = comparar(itens, orcamento)
    print(f"{len(itens)} alimentos da cesta real · orçamento de {orcamento} centavos\n")
    for rotulo, chave, escolha in (
        ("mochila fracionária (teto)", "fracionario", None),
        ("programação dinâmica", "dp", mochila(itens, orcamento)[1]),
        ("guloso corrigido", "guloso_corrigido", guloso_corrigido(itens, orcamento)[1]),
        ("guloso por densidade", "guloso", guloso(itens, orcamento)[1]),
    ):
        cesta = f" · {_nomes(itens, escolha)}" if escolha is not None else ""
        print(f"  {rotulo:<28} {r[chave]:>7.0f} kcal{cesta}")
    print(f"\n  o guloso fica {100 * r['gap_do_guloso']:.1f}% abaixo do ótimo")
    print(f"  porções inteiras custam {100 * r['gap_da_integralidade']:.1f}% do teto fracionário")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
