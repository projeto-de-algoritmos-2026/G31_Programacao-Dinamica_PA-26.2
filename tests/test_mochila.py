import itertools
import random
import unittest

from src.mochila import (CESTA_REAL, CONTRAEXEMPLO, ORCAMENTO_DO_CONTRAEXEMPLO,
                         Item, custo, guloso_por_densidade, mochila,
                         mochila_com_hortifruti, mochila_com_sodio, resumo)


def na_marra(itens, orcamento):
    melhor_valor, melhor_conjunto = 0.0, []
    for quantidade in range(len(itens) + 1):
        for conjunto in itertools.combinations(range(len(itens)), quantidade):
            if sum(itens[i].centavos for i in conjunto) > orcamento:
                continue
            valor = sum(itens[i].kcal for i in conjunto)
            if valor > melhor_valor:
                melhor_valor, melhor_conjunto = valor, list(conjunto)
    return melhor_valor, melhor_conjunto


def na_marra_com_sodio(itens, orcamento, sodio_maximo):
    melhor_valor, melhor_conjunto = 0.0, []
    for quantidade in range(len(itens) + 1):
        for conjunto in itertools.combinations(range(len(itens)), quantidade):
            if sum(itens[i].centavos for i in conjunto) > orcamento:
                continue
            if sum(itens[i].sodio_mg for i in conjunto) > sodio_maximo:
                continue
            valor = sum(itens[i].kcal for i in conjunto)
            if valor > melhor_valor:
                melhor_valor, melhor_conjunto = valor, list(conjunto)
    return melhor_valor, melhor_conjunto


def sorteio(n, semente, centavos_max=40, sodio_max=0):
    r = random.Random(semente)
    return [
        Item(f"item {i}", r.randrange(1, centavos_max), float(r.randrange(1, 900)),
             float(r.randrange(10, 200)), r.random() < 0.3,
             float(r.randrange(sodio_max + 1)))
        for i in range(n)
    ]


class TestItem(unittest.TestCase):

    def test_custo_negativo_e_erro(self):
        with self.assertRaises(ValueError):
            Item("x", -1, 10.0, 100.0)

    def test_valor_negativo_e_erro(self):
        with self.assertRaises(ValueError):
            Item("x", 10, -1.0, 100.0)

    def test_sodio_negativo_e_erro(self):
        with self.assertRaises(ValueError):
            Item("x", 10, 1.0, 100.0, sodio_mg=-5.0)


class TestCasosPequenos(unittest.TestCase):

    def test_sem_itens_nao_escolhe_nada(self):
        self.assertEqual(mochila([], 100), (0.0, []))

    def test_orcamento_zero_nao_escolhe_nada(self):
        self.assertEqual(mochila(CONTRAEXEMPLO, 0), (0.0, []))

    def test_orcamento_negativo_e_erro(self):
        with self.assertRaises(ValueError):
            mochila(CONTRAEXEMPLO, -1)

    def test_lista_que_nao_e_de_item_e_erro(self):
        with self.assertRaises(TypeError):
            mochila([("arroz", 10, 300)], 100)

    def test_item_caro_demais_fica_de_fora(self):
        itens = [Item("caviar", 500, 900.0, 100.0)]
        self.assertEqual(mochila(itens, 100), (0.0, []))

    def test_item_de_graca_entra(self):
        itens = [Item("água", 0, 0.0, 200.0), Item("arroz", 10, 358.0, 100.0)]
        valor, escolhidos = mochila(itens, 10)
        self.assertAlmostEqual(valor, 358.0)
        self.assertIn(1, escolhidos)

    def test_cabe_tudo_quando_o_orcamento_e_grande(self):
        valor, escolhidos = mochila(CONTRAEXEMPLO, 1000)
        self.assertEqual(sorted(escolhidos), list(range(len(CONTRAEXEMPLO))))
        self.assertAlmostEqual(valor, sum(i.kcal for i in CONTRAEXEMPLO))


class TestContraAForcaBruta(unittest.TestCase):

    def test_bate_com_a_enumeracao_em_instancias_pequenas(self):
        for semente in range(12):
            itens = sorteio(10, semente)
            for orcamento in (20, 50, 90):
                with self.subTest(semente=semente, orcamento=orcamento):
                    valor, _ = mochila(itens, orcamento)
                    self.assertAlmostEqual(valor, na_marra(itens, orcamento)[0], places=6)

    def test_bate_tambem_com_quinze_itens(self):
        for semente in range(5):
            itens = sorteio(15, semente + 100)
            with self.subTest(semente=semente):
                self.assertAlmostEqual(mochila(itens, 120)[0],
                                       na_marra(itens, 120)[0], places=6)


class TestReconstrucao(unittest.TestCase):

    def test_o_conjunto_devolvido_vale_o_que_foi_dito(self):
        for semente in range(12):
            itens = sorteio(12, semente)
            valor, escolhidos = mochila(itens, 70)
            with self.subTest(semente=semente):
                self.assertAlmostEqual(sum(itens[i].kcal for i in escolhidos), valor, places=6)

    def test_o_conjunto_cabe_no_orcamento(self):
        for semente in range(12):
            itens = sorteio(12, semente)
            _, escolhidos = mochila(itens, 70)
            with self.subTest(semente=semente):
                self.assertLessEqual(custo(itens, escolhidos), 70)

    def test_nenhum_item_repetido(self):
        for semente in range(8):
            itens = sorteio(14, semente)
            _, escolhidos = mochila(itens, 80)
            with self.subTest(semente=semente):
                self.assertEqual(len(escolhidos), len(set(escolhidos)))

    def test_os_indices_saem_em_ordem(self):
        itens = sorteio(14, 3)
        _, escolhidos = mochila(itens, 80)
        self.assertEqual(escolhidos, sorted(escolhidos))


class TestOGulosoPerde(unittest.TestCase):

    def _guloso(self, itens, orcamento):
        return guloso_por_densidade(itens, orcamento)[0]

    def test_na_cesta_real_existe_orcamento_em_que_o_guloso_perde(self):
        orcamento = ORCAMENTO_DO_CONTRAEXEMPLO
        otimo, _ = mochila(CESTA_REAL, orcamento)
        self.assertGreater(otimo, self._guloso(CESTA_REAL, orcamento))

    def test_o_guloso_perde_em_varios_orcamentos_da_cesta_real(self):
        perdas = [c for c in range(20, 300)
                  if mochila(CESTA_REAL, c)[0] - self._guloso(CESTA_REAL, c) > 1e-9]
        self.assertGreaterEqual(len(perdas), 10)
        self.assertIn(ORCAMENTO_DO_CONTRAEXEMPLO, perdas)

    def test_o_guloso_nunca_passa_do_otimo(self):
        for semente in range(20):
            itens = sorteio(12, semente)
            with self.subTest(semente=semente):
                self.assertLessEqual(self._guloso(itens, 60) - mochila(itens, 60)[0], 1e-9)

    def test_o_guloso_respeita_o_orcamento(self):
        for orcamento in (0, 19, 78, 177, 500):
            with self.subTest(orcamento=orcamento):
                _, escolhidos = guloso_por_densidade(CESTA_REAL, orcamento)
                self.assertLessEqual(custo(CESTA_REAL, escolhidos), orcamento)


class TestComSodio(unittest.TestCase):

    def test_limite_folgado_da_o_mesmo_que_sem_restricao(self):
        itens = sorteio(12, 5, sodio_max=5)
        sem, _ = mochila(itens, 60)
        com, _ = mochila_com_sodio(itens, 60, 10_000, passo_mg=1)
        self.assertAlmostEqual(sem, com, places=6)

    def test_limite_zero_so_aceita_item_sem_sodio(self):
        itens = [Item("sal", 5, 100.0, 10.0, sodio_mg=400.0),
                 Item("arroz", 5, 358.0, 100.0, sodio_mg=0.0)]
        valor, escolhidos = mochila_com_sodio(itens, 100, 0, passo_mg=1)
        self.assertEqual(escolhidos, [1])
        self.assertAlmostEqual(valor, 358.0)

    def test_bate_com_a_enumeracao(self):
        for semente in range(8):
            itens = sorteio(9, semente + 50, sodio_max=30)
            with self.subTest(semente=semente):
                valor, _ = mochila_com_sodio(itens, 50, 60, passo_mg=1)
                self.assertAlmostEqual(valor, na_marra_com_sodio(itens, 50, 60)[0], places=6)

    def test_a_restricao_so_pode_reduzir_o_valor(self):
        for semente in range(8):
            itens = sorteio(12, semente, sodio_max=50)
            with self.subTest(semente=semente):
                self.assertLessEqual(mochila_com_sodio(itens, 60, 100, passo_mg=1)[0],
                                     mochila(itens, 60)[0] + 1e-9)

    def test_o_conjunto_respeita_o_limite_de_sodio(self):
        for semente in range(8):
            itens = sorteio(12, semente, sodio_max=50)
            _, escolhidos = mochila_com_sodio(itens, 60, 100, passo_mg=1)
            with self.subTest(semente=semente):
                self.assertLessEqual(sum(itens[i].sodio_mg for i in escolhidos), 100)

    def test_passo_invalido_e_erro(self):
        with self.assertRaises(ValueError):
            mochila_com_sodio(CONTRAEXEMPLO, 50, 600, passo_mg=0)

    def test_limite_negativo_e_erro(self):
        with self.assertRaises(ValueError):
            mochila_com_sodio(CONTRAEXEMPLO, 50, -1)

    def test_o_passo_grosso_e_conservador(self):
        itens = sorteio(12, 9, sodio_max=50)
        fino, _ = mochila_com_sodio(itens, 60, 120, passo_mg=1)
        grosso, _ = mochila_com_sodio(itens, 60, 120, passo_mg=10)
        self.assertLessEqual(grosso, fino + 1e-9)


def na_marra_com_hortifruti(itens, orcamento, gramas_minimas):
    melhor_valor, melhor_conjunto = float("-inf"), []
    for quantidade in range(len(itens) + 1):
        for conjunto in itertools.combinations(range(len(itens)), quantidade):
            if sum(itens[i].centavos for i in conjunto) > orcamento:
                continue
            verdes = sum(itens[i].gramas for i in conjunto if itens[i].hortifruti)
            if verdes < gramas_minimas:
                continue
            valor = sum(itens[i].kcal for i in conjunto)
            if valor > melhor_valor:
                melhor_valor, melhor_conjunto = valor, list(conjunto)
    return melhor_valor, melhor_conjunto


class TestComHortifruti(unittest.TestCase):

    def test_minimo_zero_e_a_mochila_comum(self):
        itens = sorteio(12, 4)
        self.assertAlmostEqual(mochila_com_hortifruti(itens, 60, 0)[0],
                               mochila(itens, 60)[0], places=6)

    def test_bate_com_a_enumeracao(self):
        for semente in range(30):
            itens = sorteio(9, semente + 200)
            for minimo in (20.0, 56.0, 120.0):
                with self.subTest(semente=semente, minimo=minimo):
                    valor, _ = mochila_com_hortifruti(itens, 60, minimo)
                    esperado, _ = na_marra_com_hortifruti(itens, 60, minimo)
                    if esperado == float("-inf"):
                        self.assertEqual(valor, float("-inf"))
                    else:
                        self.assertAlmostEqual(valor, esperado, places=6)

    def test_o_conjunto_cumpre_o_minimo_e_cabe_no_orcamento(self):
        for semente in range(20):
            itens = sorteio(12, semente)
            valor, escolhidos = mochila_com_hortifruti(itens, 70, 56.0)
            if valor == float("-inf"):
                continue
            with self.subTest(semente=semente):
                self.assertLessEqual(custo(itens, escolhidos), 70)
                verdes = sum(itens[i].gramas for i in escolhidos if itens[i].hortifruti)
                self.assertGreaterEqual(verdes, 56.0)
                self.assertAlmostEqual(sum(itens[i].kcal for i in escolhidos), valor, places=6)

    def test_sem_hortifruti_disponivel_nao_ha_solucao(self):
        itens = [Item("arroz", 10, 358.0, 100.0, hortifruti=False)]
        valor, escolhidos = mochila_com_hortifruti(itens, 100, 56.0)
        self.assertEqual(valor, float("-inf"))
        self.assertEqual(escolhidos, [])

    def test_a_exigencia_so_pode_reduzir_o_valor(self):
        for semente in range(15):
            itens = sorteio(12, semente)
            exigido, _ = mochila_com_hortifruti(itens, 70, 40.0)
            livre, _ = mochila(itens, 70)
            with self.subTest(semente=semente):
                self.assertLessEqual(exigido, livre + 1e-9)

    def test_nenhum_item_repetido(self):
        for semente in range(10):
            itens = sorteio(12, semente)
            _, escolhidos = mochila_com_hortifruti(itens, 70, 40.0)
            with self.subTest(semente=semente):
                self.assertEqual(len(escolhidos), len(set(escolhidos)))

    def test_o_passo_grosso_e_conservador_nunca_otimista(self):
        for semente in range(15):
            itens = sorteio(10, semente + 300)
            fino, _ = mochila_com_hortifruti(itens, 70, 56.0, passo_g=1)
            grosso, _ = mochila_com_hortifruti(itens, 70, 56.0, passo_g=8)
            with self.subTest(semente=semente):
                self.assertLessEqual(grosso, fino + 1e-9)

    def test_minimo_negativo_e_erro(self):
        with self.assertRaises(ValueError):
            mochila_com_hortifruti(CESTA_REAL, 100, -1.0)

    def test_passo_invalido_e_erro(self):
        with self.assertRaises(ValueError):
            mochila_com_hortifruti(CESTA_REAL, 100, 56.0, passo_g=0)


class TestResumo(unittest.TestCase):

    def test_soma_o_que_foi_escolhido(self):
        itens = [Item("alface", 10, 11.0, 50.0, hortifruti=True, sodio_mg=3.0),
                 Item("arroz", 20, 358.0, 100.0, hortifruti=False, sodio_mg=1.0)]
        conta = resumo(itens, [0, 1])
        self.assertEqual(conta["centavos"], 30)
        self.assertAlmostEqual(conta["kcal"], 369.0)
        self.assertAlmostEqual(conta["gramas"], 150.0)
        self.assertAlmostEqual(conta["gramas_hortifruti"], 50.0)
        self.assertEqual(conta["itens"], 2)

    def test_conjunto_vazio_zera_tudo(self):
        conta = resumo(CONTRAEXEMPLO, [])
        self.assertEqual(conta["itens"], 0)
        self.assertEqual(conta["centavos"], 0)


if __name__ == "__main__":
    unittest.main()
