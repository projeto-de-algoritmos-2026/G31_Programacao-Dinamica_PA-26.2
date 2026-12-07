
from __future__ import annotations

import argparse
import csv
import itertools
import math
import random
import sys
import time
from pathlib import Path
from xml.sax.saxutils import escape

from src.alinhamento import casar
from src.cesta import PARES_CONFERIDOS, acerto_do_casamento
from src.guloso import comparar, guloso, guloso_corrigido
from src.mochila import CESTA_REAL, Item, mochila

ORCAMENTO_MAXIMO = 400
MARCADORES_ATE = 40
ORCAMENTOS_MARCADOS = {78: "AEE", 293: "médio integral"}
FORCA_BRUTA_ATE_PADRAO = 18
TAMANHOS_DE_ITENS = (4, 6, 8, 10, 12, 14, 16, 18, 20, 22)
ORCAMENTOS_DO_TEMPO = (100, 500, 1_000, 2_000, 4_000, 8_000)
CORTES_DO_CASAMENTO = (0.3, 0.4, 0.5, 0.6, 0.7, 0.8)

COR_GULOSO = "#c1543f"
COR_CORRIGIDO = "#d99a2b"
COR_DP = "#1E6E5A"
COR_FORCA_BRUTA = "#5b4a9e"


def forca_bruta(itens: list[Item], orcamento_centavos: int) -> tuple[float, list[int]]:
    """
    Todos os 2ⁿ subconjuntos. Serve de régua para a DP e para a curva de tempo.

    Cada subconjunto reaproveita o custo e o valor do mesmo subconjunto sem o seu
    bit mais baixo, então enumerar custa O(1) por subconjunto, não O(n).
    """
    n = len(itens)
    custos, valores = [0] * (1 << n), [0.0] * (1 << n)
    melhor, melhor_mascara = 0.0, 0
    for mascara in range(1, 1 << n):
        baixo = (mascara & -mascara).bit_length() - 1
        resto = mascara & (mascara - 1)
        custos[mascara] = custos[resto] + itens[baixo].centavos
        valores[mascara] = valores[resto] + itens[baixo].kcal
        if custos[mascara] <= orcamento_centavos and valores[mascara] > melhor:
            melhor, melhor_mascara = valores[mascara], mascara
    return melhor, [i for i in range(n) if melhor_mascara >> i & 1]


def cronometrar(funcao, *args, repeticoes: int = 1) -> float:
    """O menor tempo, em segundos, de `repeticoes` execuções."""
    melhor = math.inf
    for _ in range(repeticoes):
        inicio = time.perf_counter()
        funcao(*args)
        melhor = min(melhor, time.perf_counter() - inicio)
    return melhor


def sorteio_de_itens(n: int, semente: int, centavos_max: int = 60) -> list[Item]:
    r = random.Random(semente)
    return [Item(f"item {i}", r.randrange(1, centavos_max), float(r.randrange(10, 900)), 100.0)
            for i in range(n)]




def curva_do_gap(itens: list[Item], orcamentos) -> list[dict]:
    """Os quatro valores e os gaps em cada orçamento (em centavos)."""
    return [comparar(itens, o) for o in orcamentos]


def resumo_do_gap(linhas: list[dict], tolerancia: float = 1e-9) -> dict:
    perdas = [l for l in linhas if l["gap_do_guloso"] > tolerancia]
    pior = max(linhas, key=lambda l: l["gap_do_guloso"]) if linhas else None
    return {
        "orcamentos": len(linhas),
        "onde_perde": len(perdas),
        "fracao_que_perde": len(perdas) / len(linhas) if linhas else 0.0,
        "pior_gap": pior["gap_do_guloso"] if pior else 0.0,
        "orcamento_do_pior": pior["orcamento"] if pior else None,
        "gap_medio_quando_perde": (sum(l["gap_do_guloso"] for l in perdas) / len(perdas)) if perdas else 0.0,
        "pior_gap_do_corrigido": max((l["gap_do_corrigido"] for l in linhas), default=0.0),
        "perdas": [l["orcamento"] for l in perdas],
    }


def contraexemplo_extremo(w: int) -> dict:
    """
    O caso em que o guloso por densidade não tem garantia nenhuma.

    Um alimento de 1 centavo com 2 kcal (densidade 2) e um de `w` centavos com `w`
    kcal (densidade 1), com orçamento `w`. O guloso pega o barato e o outro deixa de
    caber; o ótimo é o caro. O gap é 1 − 2/w, que tende a 100% quando `w` cresce.
    """
    itens = [Item("barato", 1, 2.0, 100.0), Item("caro", w, float(w), 100.0)]
    return {"w": w, "guloso": guloso(itens, w)[0], "corrigido": guloso_corrigido(itens, w)[0],
            "dp": mochila(itens, w)[0]}


def garantia_em_sorteios(quantas: int = 400, n_itens: int = 9, semente: int = 0) -> dict:
    """
    Confere em instâncias sorteadas a garantia do guloso corrigido (≥ metade do
    ótimo) e quantas vezes o guloso simples já erra.
    """
    r = random.Random(semente)
    pior_corrigido, pior_simples, erros, validas = 1.0, 1.0, 0, 0
    for k in range(quantas):
        itens = sorteio_de_itens(n_itens, r.randrange(10**9), centavos_max=90)
        orcamento = r.randrange(20, 200)
        otimo = mochila(itens, orcamento)[0]
        if otimo <= 0:
            continue
        validas += 1
        simples, corrigido = guloso(itens, orcamento)[0] / otimo, guloso_corrigido(itens, orcamento)[0] / otimo
        pior_simples, pior_corrigido = min(pior_simples, simples), min(pior_corrigido, corrigido)
        erros += simples < 1 - 1e-9
    return {"instancias": validas, "erros_do_guloso": erros,
            "pior_razao_do_guloso": pior_simples, "pior_razao_do_corrigido": pior_corrigido}




def tempo_por_itens(tamanhos, orcamento: int = 60, semente: int = 0,
                    forca_bruta_ate: int = FORCA_BRUTA_ATE_PADRAO) -> list[dict]:
    """Tempo da força bruta (2ⁿ), da DP (n·W) e do guloso (n log n), com n crescendo."""
    linhas = []
    for n in tamanhos:
        itens = sorteio_de_itens(n, semente)
        t_fb = cronometrar(forca_bruta, itens, orcamento) if n <= forca_bruta_ate else None
        linha = {"n": n, "dp": cronometrar(mochila, itens, orcamento, repeticoes=3),
                 "guloso": cronometrar(guloso, itens, orcamento, repeticoes=3), "forca_bruta": t_fb}
        if t_fb is not None:
            linha["mesmo_valor"] = math.isclose(forca_bruta(itens, orcamento)[0],
                                                mochila(itens, orcamento)[0])
        linhas.append(linha)
    return linhas


def tempo_por_orcamento(orcamentos, n: int = 40, semente: int = 0) -> list[dict]:
    """A DP cresce com o orçamento (a "capacidade"), não só com o número de itens."""
    itens = sorteio_de_itens(n, semente, centavos_max=120)
    return [{"orcamento": o, "dp": cronometrar(mochila, itens, o, repeticoes=3),
             "guloso": cronometrar(guloso, itens, o, repeticoes=3)} for o in orcamentos]




def casamento_por_corte(candidatos: list[str], cortes=CORTES_DO_CASAMENTO) -> list[dict]:
    """Para cada corte: quantos pares certos, errados e sem casar, contra o gabarito."""
    produtos = list(PARES_CONFERIDOS)
    linhas = []
    for minimo in cortes:
        proposto = casar(produtos, candidatos, minimo)
        conta = acerto_do_casamento(proposto)
        linhas.append({"minimo": minimo, "certos": int(conta["certos"]),
                       "errados": int(conta["comparados"] - conta["certos"]),
                       "sem_casar": len(produtos) - len(proposto)})
    return linhas




def _ticks_lineares(maximo: float, alvo: int = 5) -> list[float]:
    if maximo <= 0:
        return [0.0]
    bruto = maximo / alvo
    potencia = 10 ** math.floor(math.log10(bruto))
    passo = next(m * potencia for m in (1, 2, 5, 10) if m * potencia >= bruto)
    ticks, v = [], 0.0
    while v <= maximo * 1.0000001:
        ticks.append(round(v, 12))
        v += passo
    return ticks


def svg_de_linhas(series: list[dict], titulo: str, rotulo_x: str, rotulo_y: str,
                  log_y: bool = False) -> str:
    """
    Gráfico de linhas. Cada série é `{"nome", "cor", "pontos": [(x, y), ...]}`;
    séries sem pontos ficam de fora. Com `log_y` o eixo vertical é logarítmico.
    """
    series = [s for s in series if s["pontos"]]
    largura, altura = 760, 460
    esq, dir_, topo, base = 82, 24, 52, 64
    area_l, area_a = largura - esq - dir_, altura - topo - base

    xs = [x for s in series for x, _ in s["pontos"]]
    ys = [y for s in series for _, y in s["pontos"] if y > 0] or [1e-6]
    x0, x1 = min(xs), max(xs)
    fx = (lambda x: (x - x0) / (x1 - x0)) if x1 > x0 else (lambda x: 0.5)

    if log_y:
        y0, y1 = 10 ** math.floor(math.log10(min(ys))), 10 ** math.ceil(math.log10(max(ys)))
        if y0 == y1:
            y1 = y0 * 10
        yticks = [10.0 ** k for k in range(round(math.log10(y0)), round(math.log10(y1)) + 1)]
        fy = lambda y: (math.log10(max(y, y0)) - math.log10(y0)) / (math.log10(y1) - math.log10(y0))
    else:
        y0, y1 = 0.0, max(ys) * 1.08
        yticks = _ticks_lineares(y1)
        fy = lambda y: (y - y0) / (y1 - y0)

    px = lambda x: esq + fx(x) * area_l
    py = lambda y: topo + area_a - fy(y) * area_a

    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {largura} {altura}" '
         f'width="{largura}" height="{altura}" font-family="Helvetica, Arial, sans-serif">',
         f'<rect width="{largura}" height="{altura}" fill="#ffffff"/>',
         f'<text x="{largura / 2}" y="28" text-anchor="middle" font-size="16" '
         f'font-weight="bold" fill="#141917">{escape(titulo)}</text>']

    for t in yticks:
        if y0 <= t <= y1 * 1.0000001:
            y = py(t)
            s.append(f'<line x1="{esq}" y1="{y:.1f}" x2="{largura - dir_}" y2="{y:.1f}" stroke="#e3e0d6"/>')
            s.append(f'<text x="{esq - 8}" y="{y + 4:.1f}" text-anchor="end" font-size="11" '
                     f'fill="#5f6b65">{escape(f"{t:g}")}</text>')
    for t in _ticks_lineares(x1) if x1 > 0 else [x0]:
        if x0 <= t <= x1 * 1.0000001:
            x = px(t)
            s.append(f'<line x1="{x:.1f}" y1="{topo}" x2="{x:.1f}" y2="{topo + area_a}" stroke="#eef0ea"/>')
            s.append(f'<text x="{x:.1f}" y="{topo + area_a + 18}" text-anchor="middle" '
                     f'font-size="11" fill="#5f6b65">{escape(f"{t:g}")}</text>')

    s.append(f'<line x1="{esq}" y1="{topo + area_a}" x2="{largura - dir_}" y2="{topo + area_a}" stroke="#141917"/>')
    s.append(f'<line x1="{esq}" y1="{topo}" x2="{esq}" y2="{topo + area_a}" stroke="#141917"/>')
    s.append(f'<text x="{esq + area_l / 2}" y="{altura - 14}" text-anchor="middle" font-size="12" '
             f'fill="#141917">{escape(rotulo_x)}</text>')
    s.append(f'<text x="18" y="{topo + area_a / 2}" text-anchor="middle" font-size="12" fill="#141917" '
             f'transform="rotate(-90 18 {topo + area_a / 2})">{escape(rotulo_y + (" — escala log" if log_y else ""))}</text>')

    for serie in series:
        pontos = " ".join(f"{px(x):.1f},{py(y if y > 0 else y0):.1f}" for x, y in serie["pontos"])
        traco = ' stroke-dasharray="7 5"' if serie.get("tracejada") else ""
        s.append(f'<polyline points="{pontos}" fill="none" stroke="{serie["cor"]}" stroke-width="2.5"{traco}/>')
        if len(serie["pontos"]) <= MARCADORES_ATE:
            for x, y in serie["pontos"]:
                s.append(f'<circle cx="{px(x):.1f}" cy="{py(y if y > 0 else y0):.1f}" r="3" fill="{serie["cor"]}"/>')

    lx, ly = esq + 20, topo + 10
    s.append(f'<rect x="{lx - 10}" y="{ly - 8}" width="270" height="{22 * len(series) + 6}" fill="#ffffff" stroke="#e3e0d6"/>')
    for k, serie in enumerate(series):
        y = ly + 22 * k
        traco = ' stroke-dasharray="7 5"' if serie.get("tracejada") else ""
        s.append(f'<line x1="{lx}" y1="{y + 6}" x2="{lx + 24}" y2="{y + 6}" stroke="{serie["cor"]}" stroke-width="2.5"{traco}/>')
        s.append(f'<text x="{lx + 32}" y="{y + 10}" font-size="12" fill="#141917">{escape(serie["nome"])}</text>')
    s.append("</svg>")
    return "\n".join(s)


def svg_do_gap(linhas: list[dict]) -> str:
    return svg_de_linhas(
        [{"nome": "guloso por densidade", "cor": COR_GULOSO,
          "pontos": [(l["orcamento"], 100 * l["gap_do_guloso"]) for l in linhas]},
         {"nome": "guloso corrigido", "cor": COR_CORRIGIDO, "tracejada": True,
          "pontos": [(l["orcamento"], 100 * l["gap_do_corrigido"]) for l in linhas]}],
        "Quanto o guloso fica abaixo da programação dinâmica", "orçamento (centavos por aluno/dia)",
        "gap (% abaixo do ótimo)")


def svg_do_tempo_por_itens(linhas: list[dict]) -> str:
    return svg_de_linhas(
        [{"nome": "força bruta, O(2ⁿ)", "cor": COR_FORCA_BRUTA,
          "pontos": [(l["n"], l["forca_bruta"]) for l in linhas if l["forca_bruta"] is not None]},
         {"nome": "programação dinâmica, O(n·W)", "cor": COR_DP,
          "pontos": [(l["n"], l["dp"]) for l in linhas]},
         {"nome": "guloso, O(n log n)", "cor": COR_GULOSO,
          "pontos": [(l["n"], l["guloso"]) for l in linhas]}],
        "Tempo conforme o número de alimentos cresce", "alimentos (n)", "segundos", log_y=True)


def svg_do_tempo_por_orcamento(linhas: list[dict]) -> str:
    return svg_de_linhas(
        [{"nome": "programação dinâmica, O(n·W)", "cor": COR_DP,
          "pontos": [(l["orcamento"], l["dp"]) for l in linhas]},
         {"nome": "guloso, O(n log n)", "cor": COR_GULOSO,
          "pontos": [(l["orcamento"], l["guloso"]) for l in linhas]}],
        "Tempo conforme o orçamento cresce (40 alimentos)", "orçamento W (centavos)", "segundos")




def _decimal(v: float, casas: int = 2) -> str:
    return f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _ms(segundos: float) -> str:
    return f"{_decimal(segundos * 1000, 3)} ms"


def _pct(v: float, casas: int = 1) -> str:
    return f"{_decimal(100 * v, casas)}%"


def relatorio_md(fonte: str, n_itens: int, resumo: dict, linhas_do_gap: list[dict],
                 extremos: list[dict], garantia: dict, por_itens: list[dict],
                 por_orcamento: list[dict], casamento: list[dict], origem_dos_nomes: str,
                 por_porcao: list[dict] | None = None) -> str:
    p = [f"# Validação — o guloso, a programação dinâmica e o casamento dos nomes\n"]

    p.append("## 1. O quanto o guloso erra (dados reais)\n")
    p.append(f"Cesta: {fonte} — {n_itens} alimentos com preço e energia. Orçamentos de 1 a "
             f"{resumo['orcamentos']} centavos por aluno por dia.\n")
    p.append("| | |")
    p.append("| --- | --- |")
    p.append(f"| orçamentos em que o guloso perde da DP | **{resumo['onde_perde']} de {resumo['orcamentos']}** "
             f"({_pct(resumo['fracao_que_perde'])}) |")
    p.append(f"| pior gap | **{_pct(resumo['pior_gap'])}**, no orçamento de {resumo['orcamento_do_pior']} centavos |")
    p.append(f"| gap médio, onde perde | {_pct(resumo['gap_medio_quando_perde'])} |")
    p.append(f"| pior gap do guloso corrigido | {_pct(resumo['pior_gap_do_corrigido'])} |")
    p.append("\n![Gap do guloso por orçamento](gap_orcamento.svg)\n")
    por_orc = {l["orcamento"]: l for l in linhas_do_gap}
    p.append("| etapa | orçamento | fracionário | DP | guloso | gap do guloso | custo da integralidade |")
    p.append("| --- | --- | --- | --- | --- | --- | --- |")
    for orc, etapa in ORCAMENTOS_MARCADOS.items():
        if orc in por_orc:
            l = por_orc[orc]
            p.append(f"| {etapa} | {orc} | {_decimal(l['fracionario'], 0)} kcal | {_decimal(l['dp'], 0)} kcal | "
                     f"{_decimal(l['guloso'], 0)} kcal | {_pct(l['gap_do_guloso'])} | {_pct(l['gap_da_integralidade'])} |")
    if n_itens <= 10:
        p.append("\nCom poucos alimentos a cesta inteira cabe num orçamento folgado — o gap de "
                 "orçamentos altos é zero por falta de escolha, não por mérito do guloso. "
                 "Com os 43 pares da TACO e da POF a tabela muda.")
    p.append("\n*Fracionário* é a mochila em que se compra qualquer quantidade — nela o guloso é ótimo, e o valor "
             "é um teto. *Custo da integralidade* é quanto a DP, com porções inteiras, fica abaixo desse teto.\n")

    if por_porcao:
        p.append("### A porção muda o gap?\n")
        p.append("| porção | orçamento | DP | guloso | gap do guloso |")
        p.append("| --- | --- | --- | --- | --- |")
        for l in por_porcao:
            p.append(f"| {l['gramas']:g} g | {l['orcamento']} | {_decimal(l['dp'], 0)} kcal | "
                     f"{_decimal(l['guloso'], 0)} kcal | {_pct(l['gap_do_guloso'])} |")
        p.append("")

    p.append("## 2. Sem a correção o guloso não tem garantia\n")
    p.append("Um alimento de 1 centavo e 2 kcal contra um de *W* centavos e *W* kcal, com orçamento *W*:\n")
    p.append("| W | guloso | guloso corrigido | DP | gap do guloso |")
    p.append("| --- | --- | --- | --- | --- |")
    for e in extremos:
        p.append(f"| {e['w']} | {_decimal(e['guloso'], 0)} | {_decimal(e['corrigido'], 0)} | "
                 f"{_decimal(e['dp'], 0)} | {_pct(1 - e['guloso'] / e['dp'])} |")
    p.append(f"\nEm {garantia['instancias']} instâncias **sorteadas** (9 alimentos, orçamento de 20 a 200): o guloso "
             f"simples errou em {garantia['erros_do_guloso']}, com pior razão de {_pct(garantia['pior_razao_do_guloso'])} "
             f"do ótimo; o corrigido nunca ficou abaixo de {_pct(garantia['pior_razao_do_corrigido'])} — "
             "dentro da garantia de 50%.\n")

    p.append("## 3. Tempo (instâncias sorteadas)\n")
    p.append("| alimentos | força bruta | programação dinâmica | guloso | mesmo valor? |")
    p.append("| --- | --- | --- | --- | --- |")
    for l in por_itens:
        fb = _ms(l["forca_bruta"]) if l["forca_bruta"] is not None else "—"
        mesmo = {True: "sim", False: "**NÃO**", None: "—"}[l.get("mesmo_valor")]
        p.append(f"| {l['n']} | {fb} | {_ms(l['dp'])} | {_ms(l['guloso'])} | {mesmo} |")
    p.append("\n![Tempo por número de alimentos](tempo_itens.svg)\n")
    p.append("| orçamento W | programação dinâmica | guloso |")
    p.append("| --- | --- | --- |")
    for l in por_orcamento:
        p.append(f"| {l['orcamento']} | {_ms(l['dp'])} | {_ms(l['guloso'])} |")
    p.append("\n![Tempo por orçamento](tempo_orcamento.svg)\n")

    p.append("## 4. O casamento dos nomes (distância de edição)\n")
    p.append(f"Contra os 43 pares conferidos à mão. Candidatos: {origem_dos_nomes}.\n")
    p.append("| corte | certos | errados | sem casar |")
    p.append("| --- | --- | --- | --- |")
    for l in casamento:
        p.append(f"| {_decimal(l['minimo'], 1)} | {l['certos']} | {l['errados']} | {l['sem_casar']} |")
    return "\n".join(p) + "\n"


def salvar_csv(linhas: list[dict], caminho: Path) -> None:
    with open(caminho, "w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["orcamento", "fracionario", "dp", "guloso", "guloso_corrigido", "gap_do_guloso"])
        for l in linhas:
            escritor.writerow([l["orcamento"], f"{l['fracionario']:.3f}", f"{l['dp']:.3f}",
                               f"{l['guloso']:.3f}", f"{l['guloso_corrigido']:.3f}", f"{l['gap_do_guloso']:.6f}"])


def _carregar_itens(sem_dados: bool):
    """(itens, fonte, alimentos, precos). Cai na cesta real da Anna se faltarem os arquivos."""
    if not sem_dados:
        try:
            from src.cesta import montar
            from src.precos import calcular
            from src.taco import carregar
            alimentos, precos = carregar(), calcular()
            return montar(alimentos, precos), "TACO + POF, 43 pares conferidos", alimentos, precos
        except (FileNotFoundError, ImportError) as erro:
            print(f"não consegui ler a TACO e a POF ({erro}); usando a cesta real de 8 alimentos",
                  file=sys.stderr)
    return list(CESTA_REAL), "a cesta real da mochila (TACO + POF)", None, None


def _argumentos(argv):
    p = argparse.ArgumentParser(description="Validação do guloso, da DP e do casamento.")
    p.add_argument("--sem-dados", action="store_true", help="ignora data/raw/ e usa só a cesta real")
    p.add_argument("--forca-bruta-ate", type=int, default=FORCA_BRUTA_ATE_PADRAO,
                   help="maior n em que a força bruta (2ⁿ) roda")
    p.add_argument("--semente", type=int, default=0)
    p.add_argument("--saida", type=Path, default=Path("resultados"))
    return p.parse_args(argv)


def _main(argv=None) -> int:
    args = _argumentos(argv)
    itens, fonte, alimentos, precos = _carregar_itens(args.sem_dados)
    args.saida.mkdir(parents=True, exist_ok=True)

    print(f"{fonte}: {len(itens)} alimentos")
    linhas = curva_do_gap(itens, range(1, ORCAMENTO_MAXIMO + 1))
    resumo = resumo_do_gap(linhas)
    print(f"  o guloso perde em {resumo['onde_perde']} de {resumo['orcamentos']} orçamentos · "
          f"pior gap {100 * resumo['pior_gap']:.1f}%")

    por_porcao = None
    if alimentos is not None:
        from src.cesta import PORCOES_TESTADAS, montar
        por_porcao = []
        for gramas in PORCOES_TESTADAS:
            itens_da_porcao = montar(alimentos, precos, gramas=gramas)
            for orcamento in ORCAMENTOS_MARCADOS:
                c = comparar(itens_da_porcao, orcamento)
                por_porcao.append({"gramas": gramas, "orcamento": orcamento,
                                   "dp": c["dp"], "guloso": c["guloso"], "gap_do_guloso": c["gap_do_guloso"]})

    print("  contraexemplo extremo, garantia e tempos…")
    extremos = [contraexemplo_extremo(w) for w in (10, 100, 1000)]
    garantia = garantia_em_sorteios(semente=args.semente)
    por_itens = tempo_por_itens(TAMANHOS_DE_ITENS, semente=args.semente, forca_bruta_ate=args.forca_bruta_ate)
    por_orcamento = tempo_por_orcamento(ORCAMENTOS_DO_TEMPO, semente=args.semente)

    candidatos, origem = list(PARES_CONFERIDOS.values()), "só os 43 nomes do gabarito (lista fechada, mais fácil)"
    if alimentos is not None:
        candidatos, origem = [a.nome for a in alimentos], f"os {len(alimentos)} alimentos da TACO"
    casamento = casamento_por_corte(candidatos)

    salvar_csv(linhas, args.saida / "gap_orcamento.csv")
    (args.saida / "gap_orcamento.svg").write_text(svg_do_gap(linhas), encoding="utf-8")
    (args.saida / "tempo_itens.svg").write_text(svg_do_tempo_por_itens(por_itens), encoding="utf-8")
    (args.saida / "tempo_orcamento.svg").write_text(svg_do_tempo_por_orcamento(por_orcamento), encoding="utf-8")
    (args.saida / "validacao.md").write_text(
        relatorio_md(fonte, len(itens), resumo, linhas, extremos, garantia, por_itens,
                     por_orcamento, casamento, origem, por_porcao), encoding="utf-8")
    if any(l.get("mesmo_valor") is False for l in por_itens):
        print("ATENÇÃO: a DP e a força bruta devolveram valores diferentes.", file=sys.stderr)
    print(f"salvo em {args.saida}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
