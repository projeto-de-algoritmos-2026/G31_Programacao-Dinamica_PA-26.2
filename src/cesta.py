from __future__ import annotations

from dataclasses import dataclass

from src.mochila import (Item, mochila, mochila_com_hortifruti,
                         mochila_com_sodio, resumo)
from src.precos import FATOR_IPCA, Preco
from src.taco import Alimento

PORCAO_PADRAO_G = 100.0
GRAMAS_POR_QUILO = 1000.0
CENTAVOS_POR_REAL = 100.0

PARES_CONFERIDOS = {
    "Pão francês": "Pão, trigo, francês",
    "Arroz polido": "Arroz, tipo 1, cru",
    "Feijão-preto": "Feijão, preto, cru",
    "Feijão-rajado": "Feijão, rajado, cru",
    "Macarrão sem ovos": "Macarrão, trigo, cru",
    "Farinha de mandioca": "Farinha, de mandioca, crua",
    "Farinha de trigo": "Farinha, de trigo",
    "Fubá de milho": "Milho, fubá, cru",
    "Biscoito doce": "Biscoito, doce, maisena",
    "Biscoito salgado": "Biscoito, salgado, cream cracker",
    "Óleo de soja": "Óleo, de soja",
    "Margarina vegetal": "Margarina, com óleo hidrogenado, com sal (65% de lipídeos)",
    "Açúcar cristal": "Açúcar, cristal",
    "Açúcar refinado": "Açúcar, refinado",
    "Leite de vaca pasteurizado": "Leite, de vaca, integral",
    "Leite em pó integral": "Leite, de vaca, integral, pó",
    "Leite condensado": "Leite, condensado",
    "Creme de leite": "Creme de Leite",
    "Iogurte": "Iogurte, natural",
    "Queijo mozarela": "Queijo, mozarela",
    "Ovo de galinha": "Ovo, de galinha, inteiro, cru",
    "Frango abatido (inteiro)": "Frango, inteiro, com pele, cru",
    "Peito de frango": "Frango, peito, sem pele, cru",
    "Coxa de frango": "Frango, coxa, sem pele, crua",
    "Presunto": "Presunto, sem capa de gordura",
    "Mortadela": "Mortadela",
    "Batata-inglesa": "Batata, inglesa, crua",
    "Cebola": "Cebola, crua",
    "Alho": "Alho, cru",
    "Cenoura": "Cenoura, crua",
    "Tomate": "Tomate, com semente, cru",
    "Molho de tomate": "Tomate, molho industrializado",
    "Alface": "Alface, crespa, crua",
    "Pimentão": "Pimentão, verde, cru",
    "Repolho": "Repolho, branco, cru",
    "Abóbora": "Abóbora, cabotian, crua",
    "Banana-prata": "Banana, prata, crua",
    "Banana-d'água": "Banana, nanica, crua",
    "Maçã": "Maçã, Fuji, com casca, crua",
    "Mamão": "Mamão, Formosa, cru",
    "Laranja-pêra": "Laranja, pêra, crua",
    "Café moído": "Café, pó, torrado",
    "Chocolate em pó": "Achocolatado, pó",
}


@dataclass(frozen=True)
class RegrasPNAE:
    etapa: str
    centavos: int
    sodio_maximo_mg: float
    gramas_minimas_hortifruti: float
    fracao_das_necessidades: float


AEE_CONTRATURNO = RegrasPNAE("AEE em contraturno", 78, 600.0, 56.0, 0.20)
MEDIO_INTEGRAL = RegrasPNAE("ensino médio em tempo integral", 293, 1400.0, 104.0, 0.70)


def centavos_da_porcao(reais_por_kg: float, gramas: float, fator: float = FATOR_IPCA) -> int:
    if reais_por_kg < 0:
        raise ValueError("preço negativo")
    if gramas <= 0:
        raise ValueError("a porção tem de ser positiva")
    return round(reais_por_kg * fator * gramas / GRAMAS_POR_QUILO * CENTAVOS_POR_REAL)


def montar(
    alimentos: list[Alimento],
    precos: list[Preco],
    pares: dict[str, str] = PARES_CONFERIDOS,
    gramas: float = PORCAO_PADRAO_G,
    fator: float = FATOR_IPCA,
) -> list[Item]:
    por_nome = {a.nome: a for a in alimentos}
    por_produto = {p.produto: p for p in precos}
    itens = []
    for produto, nome_na_taco in sorted(pares.items()):
        preco = por_produto.get(produto)
        alimento = por_nome.get(nome_na_taco)
        if preco is None or alimento is None or alimento.energia_kcal is None:
            continue
        itens.append(
            Item(
                nome=alimento.nome,
                centavos=centavos_da_porcao(preco.reais_por_kg, gramas, fator),
                kcal=alimento.energia_kcal * gramas / 100.0,
                gramas=gramas,
                hortifruti=alimento.hortifruti,
                sodio_mg=(alimento.sodio_mg or 0.0) * gramas / 100.0,
            )
        )
    return itens


def _bloco(itens: list[Item], valor: float, escolhidos: list[int]) -> dict[str, object]:
    return {
        "kcal": valor,
        "viavel": valor != float("-inf"),
        "itens": [itens[i].nome for i in escolhidos],
        "conta": resumo(itens, escolhidos),
    }


def resolver(itens: list[Item], regras: RegrasPNAE) -> dict[str, object]:
    return {
        "etapa": regras.etapa,
        "centavos": regras.centavos,
        "sem_restricao": _bloco(itens, *mochila(itens, regras.centavos)),
        "com_sodio": _bloco(
            itens, *mochila_com_sodio(itens, regras.centavos, regras.sodio_maximo_mg)
        ),
        "com_hortifruti": _bloco(
            itens,
            *mochila_com_hortifruti(
                itens, regras.centavos, regras.gramas_minimas_hortifruti
            ),
        ),
    }


GRUPOS_DE_ENERGIA_VAZIA = ("Gorduras e óleos", "Produtos açucarados")
PORCOES_TESTADAS = (25.0, 50.0, 100.0, 150.0, 200.0)


def fracao_de_energia_vazia(
    itens: list[Item], escolhidos: list[int], grupos: dict[str, str]
) -> float:
    total = sum(itens[i].kcal for i in escolhidos)
    if total <= 0:
        return 0.0
    vazia = sum(
        itens[i].kcal
        for i in escolhidos
        if grupos.get(itens[i].nome) in GRUPOS_DE_ENERGIA_VAZIA
    )
    return vazia / total


def sensibilidade(
    alimentos: list[Alimento],
    precos: list[Preco],
    regras: RegrasPNAE,
    porcoes: tuple[float, ...] = PORCOES_TESTADAS,
    pares: dict[str, str] = PARES_CONFERIDOS,
) -> list[dict[str, float]]:
    grupos = {a.nome: a.grupo for a in alimentos}
    linhas = []
    for gramas in porcoes:
        itens = montar(alimentos, precos, pares, gramas=gramas)
        livre, escolha_livre = mochila(itens, regras.centavos)
        exigido, escolha_exigida = mochila_com_hortifruti(
            itens, regras.centavos, regras.gramas_minimas_hortifruti
        )
        viavel = exigido != float("-inf")
        linhas.append(
            {
                "gramas": gramas,
                "kcal_livre": livre,
                "kcal_com_hortifruti": exigido if viavel else None,
                "custo_da_regra": (1 - exigido / livre) if viavel and livre > 0 else None,
                "energia_vazia": fracao_de_energia_vazia(itens, escolha_livre, grupos),
                "itens_na_cesta": len(escolha_livre),
            }
        )
    return linhas


def acerto_do_casamento(proposto: dict[str, str], gabarito: dict[str, str] = PARES_CONFERIDOS) -> dict[str, float]:
    comuns = set(proposto) & set(gabarito)
    if not comuns:
        return {"comparados": 0, "certos": 0, "acerto": 0.0, "cobertura": 0.0}
    certos = sum(1 for p in comuns if proposto[p] == gabarito[p])
    return {
        "comparados": len(comuns),
        "certos": certos,
        "acerto": certos / len(comuns),
        "cobertura": len(comuns) / len(gabarito),
    }


def _decimal(valor: float, casas: int = 2) -> str:
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _mostrar(titulo: str, bloco: dict) -> None:
    print(f"  {titulo}")
    if not bloco["viavel"]:
        print("    não existe cesta que cumpra a regra dentro do orçamento")
        return
    conta = bloco["conta"]
    print(f"    {_decimal(bloco['kcal'], 0)} kcal · {conta['centavos']} centavos "
          f"· {_decimal(conta['sodio_mg'], 0)} mg de sódio "
          f"· {_decimal(conta['gramas_hortifruti'], 0)} g de hortifrúti")
    print(f"    {', '.join(bloco['itens']) or '(nada)'}")


def _main() -> int:
    from src.precos import calcular
    from src.taco import carregar

    try:
        alimentos = carregar()
        precos = calcular()
    except FileNotFoundError as erro:
        print(f"não encontrei {erro} — veja o README")
        return 1

    itens = montar(alimentos, precos)
    print(f"{len(itens)} itens montados de {len(PARES_CONFERIDOS)} pares conferidos")
    print(f"porção de {PORCAO_PADRAO_G:.0f} g · preços corrigidos pelo IPCA (x{FATOR_IPCA})\n")

    for regras in (AEE_CONTRATURNO, MEDIO_INTEGRAL):
        resultado = resolver(itens, regras)
        _ = resultado
        print(f"[{regras.etapa} · {regras.centavos} centavos por aluno/dia]")
        _mostrar("maximizando energia, sem restrição:", resultado["sem_restricao"])
        _mostrar(f"com o teto de {regras.sodio_maximo_mg:.0f} mg de sódio:",
                 resultado["com_sodio"])
        _mostrar(f"exigindo {regras.gramas_minimas_hortifruti:.0f} g de hortifrúti:",
                 resultado["com_hortifruti"])
        print()

    print("a porção de 100 g muda a conclusão? (AEE)")
    print(f"  {'porção':>7} {'kcal':>8} {'com hortifrúti':>15} {'custo da regra':>15} "
          f"{'energia vazia':>14} {'itens':>6}")
    for linha in sensibilidade(alimentos, precos, AEE_CONTRATURNO):
        com = "—" if linha["kcal_com_hortifruti"] is None else f"{linha['kcal_com_hortifruti']:.0f}"
        custo_regra = "—" if linha["custo_da_regra"] is None else f"{100 * linha['custo_da_regra']:.0f}%"
        print(f"  {linha['gramas']:>6.0f}g {linha['kcal_livre']:>8.0f} {com:>15} "
              f"{custo_regra:>15} {100 * linha['energia_vazia']:>13.0f}% "
              f"{linha['itens_na_cesta']:>6}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
