from __future__ import annotations

import pandas as pd
import streamlit as st

from src import precos as modulo_precos
from src import taco as modulo_taco
from src.alinhamento import (alinhar, casar, empatados, melhores, normalizar,
                             similaridade, similaridade_de_nomes)
from src.cesta import (AEE_CONTRATURNO, MEDIO_INTEGRAL, PARES_CONFERIDOS,
                       PORCAO_PADRAO_G, PORCOES_TESTADAS, montar)
from src.guloso import comparar, guloso, guloso_corrigido
from src.mochila import (CESTA_REAL, ORCAMENTO_DO_CONTRAEXEMPLO, mochila,
                         mochila_com_hortifruti, mochila_com_sodio, resumo)
from src.validacao import (ORCAMENTO_MAXIMO, casamento_por_corte,
                           contraexemplo_extremo, curva_do_gap, resumo_do_gap)

st.set_page_config(page_title="Cesta do PNAE", page_icon="🍚", layout="wide")

REGRAS = ("Só o orçamento", "Teto de sódio", "Mínimo de hortifrúti")
ALGORITMOS = ("Programação dinâmica", "Guloso corrigido", "Guloso por densidade")
INVIAVEL = float("-inf")


def _decimal(valor: float, casas: int = 0) -> str:
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


@st.cache_data(show_spinner="Lendo a TACO e a POF…")
def _carregar_dados(assinatura_arquivos: tuple[tuple[str, int, int], ...]):
    try:
        return modulo_taco.carregar(), modulo_precos.calcular()
    except (FileNotFoundError, ImportError):
        return None, None


def carregar_dados():
    pasta = modulo_taco.PASTA
    assinatura = ()
    if pasta.exists():
        assinatura = tuple(
            (str(caminho), caminho.stat().st_size, caminho.stat().st_mtime_ns)
            for caminho in sorted(pasta.iterdir())
            if caminho.is_file()
        )
    return _carregar_dados(assinatura)


def itens_para(gramas: float):
    """Os 43 pares da TACO e da POF, se os arquivos estiverem lá; senão a cesta real de 8."""
    alimentos, precos = carregar_dados()
    if alimentos is None:
        return list(CESTA_REAL), False
    return montar(alimentos, precos, gramas=gramas), True


@st.cache_data
def curva_do_gap_cacheada(gramas: float):
    itens, _ = itens_para(gramas)
    return curva_do_gap(itens, range(1, ORCAMENTO_MAXIMO + 1))


def nomes_da_taco() -> tuple[list[str], bool]:
    alimentos, _ = carregar_dados()
    if alimentos is None:
        return sorted(PARES_CONFERIDOS.values()), False
    return [a.nome for a in alimentos], True


def resolver_cesta(itens, orcamento: int, regra: str, algoritmo: str, sodio_max: float, verde_min: float):
    """(valor, escolhidos, aviso). A DP conhece as regras; o guloso só olha o orçamento."""
    if algoritmo == "Programação dinâmica":
        if regra == "Teto de sódio":
            return (*mochila_com_sodio(itens, orcamento, sodio_max), None)
        if regra == "Mínimo de hortifrúti":
            return (*mochila_com_hortifruti(itens, orcamento, verde_min), None)
        return (*mochila(itens, orcamento), None)
    funcao = guloso_corrigido if algoritmo == "Guloso corrigido" else guloso
    valor, escolhidos = funcao(itens, orcamento)
    aviso = None
    if regra != "Só o orçamento":
        aviso = "O guloso não conhece essa regra: ele só olha o orçamento. Confira se a cesta dele a cumpre."
    return valor, escolhidos, aviso


def mostrar_cesta(itens, escolhidos: list[int], titulo: str, valor: float) -> None:
    st.markdown(f"**{titulo}**")
    if valor == INVIAVEL:
        st.error("Nenhuma cesta cumpre essa regra dentro do orçamento.")
        return
    conta = resumo(itens, escolhidos)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Energia", f"{_decimal(valor)} kcal")
    c2.metric("Gasto", f"{int(conta['centavos'])} centavos")
    c3.metric("Sódio", f"{_decimal(conta['sodio_mg'])} mg")
    c4.metric("Hortifrúti", f"{_decimal(conta['gramas_hortifruti'])} g")
    if not escolhidos:
        st.info("Nenhum alimento cabe nesse orçamento.")
        return
    tabela = pd.DataFrame([{"Alimento": itens[i].nome, "Centavos": itens[i].centavos,
                            "kcal": round(itens[i].kcal), "Porção (g)": round(itens[i].gramas),
                            "Hortifrúti": "sim" if itens[i].hortifruti else ""}
                           for i in escolhidos])
    st.dataframe(tabela, hide_index=True, use_container_width=True)
    st.bar_chart(tabela.set_index("Alimento")[["kcal"]])


def aba_cesta(itens, tem_dados: bool, etapa, orcamento: int, regra: str, algoritmo: str,
              sodio_max: float, verde_min: float) -> None:
    st.subheader("A cesta mais nutritiva que cabe no orçamento")
    st.caption(
        "Maximiza a energia (kcal) sem passar do orçamento por aluno por dia, com uma "
        "porção inteira de cada alimento: ou entra, ou não entra. Isso é uma mochila 0/1, e "
        "é por isso que a programação dinâmica tem o que fazer."
    )
    valor, escolhidos, aviso = resolver_cesta(itens, orcamento, regra, algoritmo, sodio_max, verde_min)
    if aviso:
        st.warning(aviso)
    mostrar_cesta(itens, escolhidos, f"{algoritmo} · {orcamento} centavos · {regra.lower()}", valor)

    if regra == "Só o orçamento" and valor > 0:
        st.info(
            "Maximizar energia sozinha escolhe as calorias mais baratas do mercado — óleo e "
            "açúcar. O algoritmo está certo; a pergunta é que estava mal feita. É por isso que "
            "as regras do PNAE existem."
        )


def aba_guloso(itens, tem_dados: bool, gramas: float, orcamento: int) -> None:
    st.subheader("Onde o guloso perde")
    st.caption(
        "Se comida se comprasse em qualquer quantidade, o guloso por energia por centavo seria "
        "ótimo. Com porções inteiras ele perde — e aqui dá para medir o quanto."
    )

    orcamento_do_exemplo = st.slider("Orçamento (centavos)", 10, ORCAMENTO_MAXIMO,
                                     min(max(orcamento, 10), ORCAMENTO_MAXIMO),
                                     help=f"{ORCAMENTO_DO_CONTRAEXEMPLO} centavos é onde o guloso "
                                          "perde na cesta real.")
    c = comparar(itens, orcamento_do_exemplo)
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Fracionário (teto)", f"{_decimal(c['fracionario'])} kcal")
    m2.metric("Programação dinâmica", f"{_decimal(c['dp'])} kcal")
    m3.metric("Guloso corrigido", f"{_decimal(c['guloso_corrigido'])} kcal")
    m4.metric("Guloso por densidade", f"{_decimal(c['guloso'])} kcal",
              delta=f"-{_decimal(100 * c['gap_do_guloso'], 1)}% do ótimo" if c["gap_do_guloso"] > 1e-9 else "empata com a DP",
              delta_color="inverse" if c["gap_do_guloso"] > 1e-9 else "off")

    esq, dir_ = st.columns(2)
    with esq:
        v, e = mochila(itens, orcamento_do_exemplo)
        st.markdown("**Programação dinâmica**")
        st.write(", ".join(itens[i].nome for i in e) or "(nada)")
    with dir_:
        v, e = guloso(itens, orcamento_do_exemplo)
        st.markdown("**Guloso por densidade**")
        st.write(", ".join(itens[i].nome for i in e) or "(nada)")
    st.caption(
        f"O que a integralidade custa: a DP fica {_decimal(100 * c['gap_da_integralidade'], 1)}% "
        "abaixo do teto fracionário. Esse é o preço de a refeição ser feita de porções."
    )

    linhas = curva_do_gap_cacheada(gramas)
    r = resumo_do_gap(linhas)
    st.markdown("**O gap em todos os orçamentos, de 1 a 400 centavos**")
    k1, k2, k3 = st.columns(3)
    k1.metric("Orçamentos em que o guloso perde", f"{r['onde_perde']} de {r['orcamentos']}")
    k2.metric("Pior gap", f"{_decimal(100 * r['pior_gap'], 1)}%",
              help=f"no orçamento de {r['orcamento_do_pior']} centavos")
    k3.metric("Pior gap do guloso corrigido", f"{_decimal(100 * r['pior_gap_do_corrigido'], 1)}%")
    st.line_chart(pd.DataFrame({
        "guloso por densidade (%)": [100 * l["gap_do_guloso"] for l in linhas],
        "guloso corrigido (%)": [100 * l["gap_do_corrigido"] for l in linhas],
    }, index=pd.Index([l["orcamento"] for l in linhas], name="orçamento (centavos)")))
    if not tem_dados:
        st.caption("Com os 8 alimentos da cesta real, o gap aparece em poucos orçamentos. Com os "
                   "43 pares da TACO e da POF a curva muda.")

    st.markdown("**Sem a correção, o guloso não tem garantia**")
    w = st.slider("W: um alimento de 1 centavo e 2 kcal contra um de W centavos e W kcal",
                  10, 2_000, 100, step=10)
    e = contraexemplo_extremo(w)
    n1, n2, n3 = st.columns(3)
    n1.metric("Guloso", f"{_decimal(e['guloso'])} kcal")
    n2.metric("Guloso corrigido", f"{_decimal(e['corrigido'])} kcal")
    n3.metric("Programação dinâmica", f"{_decimal(e['dp'])} kcal")
    st.caption(f"O guloso pega o alimento barato e o outro deixa de caber: fica "
               f"{_decimal(100 * (1 - e['guloso'] / e['dp']), 1)}% abaixo do ótimo, e esse número "
               "tende a 100% quando W cresce.")


def aba_alinhamento() -> None:
    st.subheader("Casar os nomes das duas bases")
    st.caption(
        "A POF diz \"Arroz polido\"; a TACO diz \"Arroz, tipo 1, cru\". Cruzar as duas exige "
        "medir o quanto dois nomes se parecem: a distância de edição, uma tabela de "
        "programação dinâmica, como a da mochila."
    )

    c1, c2 = st.columns(2)
    produto = c1.text_input("Nome na POF", value="Peito de frango")
    alimento = c2.text_input("Nome na TACO", value="Frango, peito, sem pele, cru")

    a, b = normalizar(produto), normalizar(alimento)
    if a and b:
        alinhamento = alinhar(a, b)
        m1, m2, m3 = st.columns(3)
        m1.metric("Distância de edição", alinhamento.distancia, help="inserções, remoções e trocas de letra")
        m2.metric("Similaridade, letra a letra", f"{100 * similaridade(a, b):.0f}%")
        m3.metric("Similaridade, palavra a palavra", f"{100 * similaridade_de_nomes(produto, alimento):.0f}%",
                  help="alinha palavra com palavra: resolve ordem trocada e qualificadores")
        st.code(alinhamento.desenho(), language=None)
        st.caption("`|` letra igual · `x` troca · espaço: letra a mais de um lado só.")
    else:
        st.info("Digite os dois nomes.")

    st.markdown("**Procurar na TACO**")
    candidatos, tem_taco = nomes_da_taco()
    busca = st.selectbox("Produto da POF", list(PARES_CONFERIDOS))
    top = melhores(busca, candidatos, 5)
    st.dataframe(pd.DataFrame([{"Alimento da TACO": n, "Nota": round(s, 2)} for n, s in top]),
                 hide_index=True, use_container_width=True)
    esperado = PARES_CONFERIDOS[busca]
    if top and top[0][0] == esperado:
        st.success(f"Acertou: o gabarito é \"{esperado}\".")
    elif top:
        st.warning(f"O gabarito é \"{esperado}\".")
    if len(empatados(busca, candidatos)) > 1:
        st.info("Há empate no topo: o nome sozinho não decide entre as variedades.")

    st.markdown("**Quanto o corte muda o casamento**")
    if not tem_taco:
        st.caption("Sem a TACO em `data/raw/`, o teste usa só os 43 nomes do gabarito — a lista "
                   "fechada, mais fácil. Com a TACO inteira há mais onde errar.")
    linhas = casamento_por_corte(candidatos)
    tabela = pd.DataFrame(linhas).rename(columns={"minimo": "Corte", "certos": "Certos",
                                                  "errados": "Errados", "sem_casar": "Sem casar"})
    st.dataframe(tabela, hide_index=True, use_container_width=True)
    st.line_chart(tabela.set_index("Corte")[["Certos", "Errados", "Sem casar"]])
    st.caption("Corte baixo casa tudo e erra mais; corte alto erra pouco e deixa de casar. O "
               "que sobra de erro são sinônimos (\"polido\" é \"tipo 1\") e variedades que o nome "
               "não distingue — coisas que letra nenhuma resolve.")


def main() -> None:
    st.title("🍚 A cesta mais nutritiva que cabe no prato do PNAE")
    st.caption("Mochila por programação dinâmica, com preços da POF e composição da TACO; o guloso "
               "como régua; e a distância de edição para casar os nomes das duas bases.")

    with st.sidebar:
        st.header("O cardápio")
        _, tem_dados = itens_para(PORCAO_PADRAO_G)
        if not tem_dados:
            st.warning("Não consegui ler a TACO e a POF em `data/raw/` (ou falta o `openpyxl`): "
                       "usando a cesta real de 8 alimentos, porção de 100 g. Veja o README para os 43 pares.")

        escolha = st.selectbox("Etapa", [AEE_CONTRATURNO.etapa, MEDIO_INTEGRAL.etapa, "Outro orçamento"])
        regras_da_etapa = {AEE_CONTRATURNO.etapa: AEE_CONTRATURNO, MEDIO_INTEGRAL.etapa: MEDIO_INTEGRAL}.get(escolha)
        if regras_da_etapa:
            orcamento = regras_da_etapa.centavos
            st.caption(f"{orcamento} centavos por aluno por dia")
        else:
            orcamento = st.slider("Orçamento (centavos por aluno/dia)", 10, 600, 120)
        base = regras_da_etapa or AEE_CONTRATURNO

        gramas = st.select_slider("Porção (g)", options=list(PORCOES_TESTADAS),
                                  value=PORCAO_PADRAO_G, disabled=not tem_dados,
                                  format_func=lambda g: f"{g:g} g")
        regra = st.radio("Regra do PNAE", REGRAS)
        sodio_max = st.number_input("Teto de sódio (mg)", value=float(base.sodio_maximo_mg), step=50.0)
        verde_min = st.number_input("Mínimo de hortifrúti (g)", value=float(base.gramas_minimas_hortifruti), step=10.0)
        algoritmo = st.radio("Algoritmo", ALGORITMOS)

    itens, _ = itens_para(gramas if tem_dados else PORCAO_PADRAO_G)
    abas = st.tabs(["A cesta", "Onde o guloso perde", "Casar os nomes"])
    with abas[0]:
        aba_cesta(itens, tem_dados, escolha, orcamento, regra, algoritmo, sodio_max, verde_min)
    with abas[1]:
        aba_guloso(itens, tem_dados, gramas if tem_dados else PORCAO_PADRAO_G, orcamento)
    with abas[2]:
        aba_alinhamento()


if __name__ == "__main__":
    main()
