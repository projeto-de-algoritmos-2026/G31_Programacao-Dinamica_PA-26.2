import tempfile
import unittest
from pathlib import Path
from unittest import mock

from src.precos import (ARQUIVO_CADERNETA, CAMPOS, FATOR_IPCA, VALOR_SENTINELA,
                        Preco, _campo, _linha_util, _numero, achar_tradutor,
                        calcular, deflacionar)

TAMANHO_DA_LINHA = 138


def montar_linha(codigo="63001", forma=1, valor=10.0, peso=300.0, quantidade=5.0,
                 deflacionado=None):
    linha = [" "] * TAMANHO_DA_LINHA
    if deflacionado is None:
        deflacionado = valor

    def por(nome, texto):
        inicio, tamanho = CAMPOS[nome]
        texto = texto.rjust(tamanho)[:tamanho]
        linha[inicio - 1 : inicio - 1 + tamanho] = list(texto)

    por("produto", f"{codigo}01")
    por("forma", str(forma))
    por("valor", f"{valor:.2f}")
    por("valor_deflacionado", f"{deflacionado:.2f}")
    por("peso", f"{peso:.8f}")
    por("quantidade", f"{quantidade:.3f}")
    return "".join(linha)


class TestCampo(unittest.TestCase):

    def test_recorta_pela_posicao_do_dicionario(self):
        linha = montar_linha(codigo="63018")
        self.assertEqual(_campo(linha, *CAMPOS["produto"]).strip(), "6301801")

    def test_a_linha_montada_tem_o_tamanho_do_arquivo_real(self):
        self.assertEqual(len(montar_linha()), TAMANHO_DA_LINHA)


class TestNumero(unittest.TestCase):

    def test_le_decimal(self):
        self.assertAlmostEqual(_numero("  12.34 "), 12.34)

    def test_vazio_e_lixo_viram_ausente(self):
        self.assertIsNone(_numero("    "))
        self.assertIsNone(_numero("abc"))


class TestLinhaUtil(unittest.TestCase):

    def test_compra_monetaria_passa(self):
        util = _linha_util(montar_linha(forma=1, valor=12.9, quantidade=5.0))
        self.assertIsNotNone(util)
        codigo, valor, quantidade, peso = util
        self.assertEqual(codigo, "63001")
        self.assertAlmostEqual(valor, 12.9)
        self.assertAlmostEqual(quantidade, 5.0)
        self.assertGreater(peso, 0)

    def test_doacao_e_producao_propria_saem(self):
        for forma in (7, 8, 9, 10, 11):
            with self.subTest(forma=forma):
                self.assertIsNone(_linha_util(montar_linha(forma=forma)))

    def test_as_seis_formas_monetarias_entram(self):
        for forma in range(1, 7):
            with self.subTest(forma=forma):
                self.assertIsNotNone(_linha_util(montar_linha(forma=forma)))

    def test_a_sentinela_de_valor_nao_informado_e_descartada(self):
        self.assertIsNone(_linha_util(montar_linha(valor=VALOR_SENTINELA)))
        self.assertIsNone(_linha_util(montar_linha(valor=9_999_999.99)))

    def test_quantidade_zero_sai(self):
        self.assertIsNone(_linha_util(montar_linha(quantidade=0.0)))

    def test_valor_zero_sai(self):
        self.assertIsNone(_linha_util(montar_linha(valor=0.0)))

    def test_peso_amostral_zero_sai(self):
        self.assertIsNone(_linha_util(montar_linha(peso=0.0)))


class TestValorDeflacionado(unittest.TestCase):

    def test_por_padrao_usa_o_campo_deflacionado(self):
        linha = montar_linha(valor=10.0, deflacionado=12.0, quantidade=5.0)
        _, valor, _, _ = _linha_util(linha)
        self.assertAlmostEqual(valor, 12.0)

    def test_pedindo_nominal_usa_o_v8000(self):
        linha = montar_linha(valor=10.0, deflacionado=12.0, quantidade=5.0)
        _, valor, _, _ = _linha_util(linha, deflacionado=False)
        self.assertAlmostEqual(valor, 10.0)

    def test_sem_deflator_a_linha_sai(self):
        linha = montar_linha(valor=10.0, deflacionado=0.0)
        self.assertIsNone(_linha_util(linha))
        self.assertIsNotNone(_linha_util(linha, deflacionado=False))

    def test_a_sentinela_no_campo_deflacionado_tambem_e_descartada(self):
        self.assertIsNone(_linha_util(montar_linha(deflacionado=9_999_999.99)))


class TestCalcular(unittest.TestCase):

    def _rodar(self, linhas, nomes, minimo=1):
        with tempfile.TemporaryDirectory() as pasta:
            caderneta = Path(pasta) / "CADERNETA_COLETIVA.txt"
            caderneta.write_text("\n".join(linhas) + "\n", encoding="latin-1")
            with mock.patch("src.precos.ler_tradutor", return_value=nomes):
                return calcular(caderneta, minimo_de_registros=minimo)

    def test_preco_e_valor_sobre_quantidade(self):
        linhas = [montar_linha(valor=10.0, quantidade=5.0, peso=1.0)]
        precos = self._rodar(linhas, {"63001": "Arroz polido"})
        self.assertEqual(len(precos), 1)
        self.assertAlmostEqual(precos[0].reais_por_kg, 2.0)
        self.assertEqual(precos[0].registros, 1)

    def test_a_media_e_ponderada_pelo_peso_amostral(self):
        linhas = [
            montar_linha(valor=10.0, quantidade=5.0, peso=1.0),
            montar_linha(valor=30.0, quantidade=5.0, peso=9.0),
        ]
        precos = self._rodar(linhas, {"63001": "Arroz polido"})
        self.assertAlmostEqual(precos[0].reais_por_kg, (10 + 270) / (5 + 45))

    def test_a_sentinela_nao_contamina_a_media(self):
        bons = [montar_linha(valor=10.0, quantidade=5.0, peso=1.0) for _ in range(3)]
        ruim = [montar_linha(valor=9_999_999.99, quantidade=5.0, peso=1.0)]
        precos = self._rodar(bons + ruim, {"63001": "Arroz polido"})
        self.assertAlmostEqual(precos[0].reais_por_kg, 2.0)
        self.assertEqual(precos[0].registros, 3)

    def test_produto_fora_do_tradutor_e_ignorado(self):
        linhas = [montar_linha(codigo="99999")]
        self.assertEqual(self._rodar(linhas, {"63001": "Arroz polido"}), [])

    def test_o_minimo_de_registros_corta_produto_raro(self):
        linhas = [montar_linha() for _ in range(3)]
        self.assertEqual(self._rodar(linhas, {"63001": "Arroz"}, minimo=10), [])
        self.assertEqual(len(self._rodar(linhas, {"63001": "Arroz"}, minimo=3)), 1)

    def test_caderneta_ausente_e_erro(self):
        with self.assertRaises(FileNotFoundError):
            calcular(Path("nao/existe.txt"))


class TestDeflacionar(unittest.TestCase):

    def test_o_fator_do_ipca_e_plausivel(self):
        self.assertTrue(1.2 < FATOR_IPCA < 2.5)

    def test_sem_fator_usa_o_do_ipca(self):
        novo = deflacionar([Preco("Arroz polido", 2.0, 100)])[0]
        self.assertAlmostEqual(novo.reais_por_kg, 2.0 * FATOR_IPCA)

    def test_multiplica_o_preco(self):
        precos = [Preco("Arroz polido", 2.0, 100)]
        self.assertAlmostEqual(deflacionar(precos, 1.5)[0].reais_por_kg, 3.0)

    def test_preserva_produto_e_registros(self):
        novo = deflacionar([Preco("Feijão", 4.0, 7)], 2.0)[0]
        self.assertEqual(novo.produto, "Feijão")
        self.assertEqual(novo.registros, 7)

    def test_fator_nao_positivo_e_erro(self):
        with self.assertRaises(ValueError):
            deflacionar([Preco("Arroz", 2.0, 1)], 0.0)


class TestTradutorAusente(unittest.TestCase):

    def test_pasta_sem_tradutor_e_erro(self):
        with tempfile.TemporaryDirectory() as pasta:
            with self.assertRaises(FileNotFoundError):
                achar_tradutor(Path(pasta))


@unittest.skipUnless(ARQUIVO_CADERNETA.exists(), "microdados da POF ausentes")
class TestComDadosReais(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.precos = calcular()
        cls.tabela = {p.produto: p for p in cls.precos}

    def test_achou_centenas_de_produtos(self):
        self.assertGreater(len(self.precos), 200)

    def test_nenhum_preco_absurdo(self):
        for preco in self.precos:
            self.assertGreater(preco.reais_por_kg, 0.0, preco.produto)
            self.assertLess(preco.reais_por_kg, 500.0, preco.produto)

    def test_os_basicos_batem_com_o_mercado_de_2017(self):
        esperados = {
            "Arroz polido": (2.0, 3.5),
            "Açúcar cristal": (1.5, 3.0),
            "Óleo de soja": (3.0, 5.0),
            "Batata-inglesa": (1.5, 4.0),
        }
        for produto, (minimo, maximo) in esperados.items():
            with self.subTest(produto=produto):
                self.assertIn(produto, self.tabela)
                preco = self.tabela[produto].reais_por_kg
                self.assertTrue(minimo <= preco <= maximo, f"{produto}: {preco:.2f}")

    def test_queijo_custa_mais_que_arroz(self):
        caros = [p for p in self.precos if "Queijo" in p.produto]
        self.assertTrue(caros)
        self.assertGreater(max(p.reais_por_kg for p in caros),
                           self.tabela["Arroz polido"].reais_por_kg)


if __name__ == "__main__":
    unittest.main()
