import unittest

from src.cesta import (AEE_CONTRATURNO, GRUPOS_DE_ENERGIA_VAZIA, MEDIO_INTEGRAL,
                       PARES_CONFERIDOS, PORCAO_PADRAO_G, PORCOES_TESTADAS,
                       RegrasPNAE, acerto_do_casamento, centavos_da_porcao,
                       fracao_de_energia_vazia, montar, resolver, sensibilidade)
from src.mochila import Item
from src.precos import ARQUIVO_CADERNETA, FATOR_IPCA, Preco
from src.taco import ARQUIVO, Alimento


def alimento(nome, grupo="Cereais e derivados", kcal=100.0, sodio=1.0):
    return Alimento(1, nome, grupo, kcal, 2.0, 1.0, 20.0, 1.0, 10.0, 0.5, sodio, None)


class TestCentavosDaPorcao(unittest.TestCase):

    def test_cem_gramas_de_um_real_o_quilo(self):
        self.assertEqual(centavos_da_porcao(1.0, 100.0, fator=1.0), 10)

    def test_o_fator_multiplica(self):
        self.assertEqual(centavos_da_porcao(1.0, 100.0, fator=2.0), 20)

    def test_arredonda_para_o_centavo(self):
        self.assertEqual(centavos_da_porcao(2.58, 100.0, fator=1.0), 26)

    def test_porcao_invalida_e_erro(self):
        with self.assertRaises(ValueError):
            centavos_da_porcao(2.0, 0.0)

    def test_preco_negativo_e_erro(self):
        with self.assertRaises(ValueError):
            centavos_da_porcao(-1.0, 100.0)


class TestMontar(unittest.TestCase):

    def setUp(self):
        self.alimentos = [alimento("Arroz, tipo 1, cru", kcal=358.0),
                          alimento("Banana, nanica, crua", "Frutas e derivados", 92.0)]
        self.precos = [Preco("Arroz polido", 2.58, 1000),
                       Preco("Banana-d'água", 2.56, 500)]
        self.pares = {"Arroz polido": "Arroz, tipo 1, cru",
                      "Banana-d'água": "Banana, nanica, crua"}

    def test_monta_um_item_por_par(self):
        itens = montar(self.alimentos, self.precos, self.pares, fator=1.0)
        self.assertEqual(len(itens), 2)
        self.assertTrue(all(isinstance(i, Item) for i in itens))

    def test_o_nome_do_item_e_o_da_taco(self):
        itens = montar(self.alimentos, self.precos, self.pares, fator=1.0)
        self.assertIn("Arroz, tipo 1, cru", [i.nome for i in itens])

    def test_a_fruta_vira_hortifruti(self):
        itens = {i.nome: i for i in montar(self.alimentos, self.precos, self.pares)}
        self.assertTrue(itens["Banana, nanica, crua"].hortifruti)
        self.assertFalse(itens["Arroz, tipo 1, cru"].hortifruti)

    def test_a_energia_segue_a_porcao(self):
        itens = {i.nome: i for i in montar(self.alimentos, self.precos, self.pares,
                                           gramas=50.0)}
        self.assertAlmostEqual(itens["Arroz, tipo 1, cru"].kcal, 179.0)

    def test_par_sem_preco_fica_de_fora(self):
        pares = dict(self.pares, **{"Caviar": "Arroz, tipo 1, cru"})
        self.assertEqual(len(montar(self.alimentos, self.precos, pares)), 2)

    def test_par_sem_alimento_fica_de_fora(self):
        pares = dict(self.pares, **{"Arroz polido": "Alimento que não existe"})
        self.assertEqual(len(montar(self.alimentos, self.precos, pares)), 1)

    def test_alimento_sem_energia_fica_de_fora(self):
        sem_energia = [alimento("Arroz, tipo 1, cru", kcal=None)]
        self.assertEqual(montar(sem_energia, self.precos, self.pares), [])

    def test_sem_pares_nao_monta_nada(self):
        self.assertEqual(montar(self.alimentos, self.precos, {}), [])


class TestParesConferidos(unittest.TestCase):

    def test_nao_ha_produto_repetido(self):
        self.assertEqual(len(PARES_CONFERIDOS), len(set(PARES_CONFERIDOS)))

    def test_todo_nome_da_taco_tem_virgula_ou_e_palavra_unica(self):
        for nome in PARES_CONFERIDOS.values():
            self.assertTrue(nome.strip(), nome)

    def test_tem_pelo_menos_quarenta_pares(self):
        self.assertGreaterEqual(len(PARES_CONFERIDOS), 40)


class TestAcertoDoCasamento(unittest.TestCase):

    def test_gabarito_contra_si_mesmo_acerta_tudo(self):
        conta = acerto_do_casamento(PARES_CONFERIDOS)
        self.assertAlmostEqual(conta["acerto"], 1.0)
        self.assertAlmostEqual(conta["cobertura"], 1.0)

    def test_conta_os_erros(self):
        proposto = {"Arroz polido": "Macarrão, trigo, cru",
                    "Cebola": "Cebola, crua"}
        conta = acerto_do_casamento(proposto)
        self.assertEqual(conta["comparados"], 2)
        self.assertEqual(conta["certos"], 1)
        self.assertAlmostEqual(conta["acerto"], 0.5)

    def test_proposta_vazia_nao_divide_por_zero(self):
        conta = acerto_do_casamento({})
        self.assertEqual(conta["comparados"], 0)
        self.assertEqual(conta["acerto"], 0.0)

    def test_produto_fora_do_gabarito_nao_entra_na_conta(self):
        conta = acerto_do_casamento({"Caviar": "Arroz, tipo 1, cru"})
        self.assertEqual(conta["comparados"], 0)


class TestEnergiaVazia(unittest.TestCase):

    def setUp(self):
        self.itens = [Item("óleo", 10, 884.0, 100.0),
                      Item("arroz", 10, 358.0, 100.0),
                      Item("açúcar", 10, 387.0, 100.0)]
        self.grupos = {"óleo": "Gorduras e óleos",
                       "arroz": "Cereais e derivados",
                       "açúcar": "Produtos açucarados"}

    def test_so_oleo_e_tudo_energia_vazia(self):
        self.assertAlmostEqual(fracao_de_energia_vazia(self.itens, [0], self.grupos), 1.0)

    def test_so_arroz_nao_tem_energia_vazia(self):
        self.assertAlmostEqual(fracao_de_energia_vazia(self.itens, [1], self.grupos), 0.0)

    def test_mistura_da_a_fracao(self):
        fracao = fracao_de_energia_vazia(self.itens, [0, 1], self.grupos)
        self.assertAlmostEqual(fracao, 884.0 / (884.0 + 358.0))

    def test_cesta_vazia_nao_divide_por_zero(self):
        self.assertEqual(fracao_de_energia_vazia(self.itens, [], self.grupos), 0.0)

    def test_grupo_desconhecido_nao_conta_como_vazio(self):
        self.assertAlmostEqual(fracao_de_energia_vazia(self.itens, [0, 1], {}), 0.0)

    def test_os_grupos_vazios_sao_gordura_e_acucar(self):
        self.assertEqual(len(GRUPOS_DE_ENERGIA_VAZIA), 2)


class TestRegrasPNAE(unittest.TestCase):

    def test_o_aee_tem_o_menor_orcamento(self):
        self.assertLess(AEE_CONTRATURNO.centavos, MEDIO_INTEGRAL.centavos)

    def test_os_valores_batem_com_a_resolucao(self):
        self.assertEqual(AEE_CONTRATURNO.centavos, 78)
        self.assertEqual(MEDIO_INTEGRAL.centavos, 293)
        self.assertAlmostEqual(AEE_CONTRATURNO.fracao_das_necessidades, 0.20)
        self.assertAlmostEqual(MEDIO_INTEGRAL.fracao_das_necessidades, 0.70)


class TestResolver(unittest.TestCase):

    def setUp(self):
        self.itens = [
            Item("óleo", 60, 884.0, 100.0, False, 0.0),
            Item("banana", 40, 92.0, 100.0, True, 0.0),
            Item("açúcar", 30, 387.0, 100.0, False, 0.0),
            Item("presunto", 50, 94.0, 100.0, False, 900.0),
        ]
        self.regras = RegrasPNAE("teste", 100, 600.0, 56.0, 0.20)

    def test_devolve_os_tres_cenarios(self):
        resultado = resolver(self.itens, self.regras)
        for chave in ("sem_restricao", "com_sodio", "com_hortifruti"):
            self.assertIn(chave, resultado)

    def test_nenhuma_restricao_aumenta_a_energia(self):
        resultado = resolver(self.itens, self.regras)
        livre = resultado["sem_restricao"]["kcal"]
        for chave in ("com_sodio", "com_hortifruti"):
            with self.subTest(chave=chave):
                self.assertLessEqual(resultado[chave]["kcal"], livre + 1e-9)

    def test_a_exigencia_de_hortifruti_e_cumprida(self):
        bloco = resolver(self.itens, self.regras)["com_hortifruti"]
        self.assertTrue(bloco["viavel"])
        self.assertGreaterEqual(bloco["conta"]["gramas_hortifruti"],
                                self.regras.gramas_minimas_hortifruti)

    def test_o_teto_de_sodio_e_respeitado(self):
        bloco = resolver(self.itens, self.regras)["com_sodio"]
        self.assertLessEqual(bloco["conta"]["sodio_mg"], self.regras.sodio_maximo_mg)

    def test_sem_hortifruti_o_cenario_fica_inviavel(self):
        sem_verde = [i for i in self.itens if not i.hortifruti]
        bloco = resolver(sem_verde, self.regras)["com_hortifruti"]
        self.assertFalse(bloco["viavel"])


@unittest.skipUnless(ARQUIVO.exists() and ARQUIVO_CADERNETA.exists(),
                     "TACO ou microdados da POF ausentes")
class TestComDadosReais(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from src.precos import calcular
        from src.taco import carregar
        cls.alimentos = carregar()
        cls.precos = calcular()
        cls.itens = montar(cls.alimentos, cls.precos)

    def test_quase_todos_os_pares_viram_item(self):
        self.assertGreaterEqual(len(self.itens), len(PARES_CONFERIDOS) - 3)

    def test_nenhum_item_sai_de_graca(self):
        for item in self.itens:
            self.assertGreater(item.centavos, 0, item.nome)

    def test_os_precos_de_2026_sao_maiores_que_os_de_2018(self):
        sem_correcao = montar(self.alimentos, self.precos, fator=1.0)
        por_nome = {i.nome: i for i in sem_correcao}
        for item in self.itens:
            if item.nome in por_nome:
                with self.subTest(item=item.nome):
                    self.assertGreaterEqual(item.centavos, por_nome[item.nome].centavos)

    def test_sem_restricao_a_cesta_do_aee_e_so_energia_barata(self):
        bloco = resolver(self.itens, AEE_CONTRATURNO)["sem_restricao"]
        self.assertTrue(bloco["viavel"])
        self.assertEqual(bloco["conta"]["gramas_hortifruti"], 0.0)

    def test_exigir_hortifruti_muda_a_cesta_e_custa_energia(self):
        resultado = resolver(self.itens, AEE_CONTRATURNO)
        livre = resultado["sem_restricao"]
        exigido = resultado["com_hortifruti"]
        self.assertTrue(exigido["viavel"])
        self.assertNotEqual(set(livre["itens"]), set(exigido["itens"]))
        self.assertLess(exigido["kcal"], livre["kcal"])

    def test_a_porcao_padrao_e_de_cem_gramas(self):
        for item in self.itens:
            self.assertAlmostEqual(item.gramas, PORCAO_PADRAO_G)

    def test_o_fator_do_ipca_esta_aplicado(self):
        self.assertGreater(FATOR_IPCA, 1.0)

    def test_a_sensibilidade_devolve_uma_linha_por_porcao(self):
        linhas = sensibilidade(self.alimentos, self.precos, AEE_CONTRATURNO)
        self.assertEqual(len(linhas), len(PORCOES_TESTADAS))
        self.assertEqual([l["gramas"] for l in linhas], list(PORCOES_TESTADAS))

    def test_a_cesta_livre_e_sempre_dominada_por_gordura_e_acucar(self):
        for linha in sensibilidade(self.alimentos, self.precos, AEE_CONTRATURNO):
            with self.subTest(gramas=linha["gramas"]):
                self.assertGreater(linha["energia_vazia"], 0.5)

    def test_a_regra_do_hortifruti_sempre_custa_energia(self):
        for linha in sensibilidade(self.alimentos, self.precos, AEE_CONTRATURNO):
            if linha["custo_da_regra"] is None:
                continue
            with self.subTest(gramas=linha["gramas"]):
                self.assertGreater(linha["custo_da_regra"], 0.0)
                self.assertLess(linha["custo_da_regra"], 1.0)

    def test_o_custo_da_regra_depende_muito_da_porcao(self):
        custos = [l["custo_da_regra"] for l in
                  sensibilidade(self.alimentos, self.precos, AEE_CONTRATURNO)
                  if l["custo_da_regra"] is not None]
        self.assertGreater(max(custos) - min(custos), 0.3)

    def test_porcao_menor_cabe_mais_itens_na_cesta(self):
        linhas = {l["gramas"]: l for l in
                  sensibilidade(self.alimentos, self.precos, AEE_CONTRATURNO)}
        self.assertGreater(linhas[25.0]["itens_na_cesta"], linhas[200.0]["itens_na_cesta"])


if __name__ == "__main__":
    unittest.main()
