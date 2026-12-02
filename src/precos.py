from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

PASTA = Path("data/raw")
ARQUIVO_CADERNETA = PASTA / "CADERNETA_COLETIVA.txt"
PADRAO_TRADUTOR = "Tradutor*Aquisi*Alimentar*.xls"

CAMPOS = {
    "produto": (25, 7),
    "forma": (32, 2),
    "valor": (34, 10),
    "peso": (83, 14),
    "quantidade": (125, 9),
}

FORMAS_MONETARIAS = frozenset(range(1, 7))
VALOR_SENTINELA = 9_999_999.0
TAMANHO_DO_CODIGO = 5
MINIMO_DE_REGISTROS = 50

COLUNA_CODIGO = "Codigo"
COLUNA_PRODUTO = "Descricao_3"


@dataclass(frozen=True)
class Preco:
    produto: str
    reais_por_kg: float
    registros: int

    def deflacionado(self, fator: float) -> "Preco":
        if fator <= 0:
            raise ValueError("o fator de deflação tem de ser positivo")
        return Preco(self.produto, self.reais_por_kg * fator, self.registros)


def _campo(linha: str, inicio: int, tamanho: int) -> str:
    return linha[inicio - 1 : inicio - 1 + tamanho]


def _numero(texto: str) -> float | None:
    texto = texto.strip()
    if not texto:
        return None
    try:
        return float(texto)
    except ValueError:
        return None


def achar_tradutor(pasta: Path = PASTA) -> Path:
    candidatos = sorted(Path(pasta).glob(PADRAO_TRADUTOR))
    if not candidatos:
        raise FileNotFoundError(f"{pasta}/{PADRAO_TRADUTOR}")
    return candidatos[0]


def ler_tradutor(caminho: Path | None = None) -> dict[str, str]:
    try:
        import xlrd
    except ImportError as erro:
        raise ImportError(
            "a leitura do tradutor precisa do xlrd: pip install -r requirements.txt"
        ) from erro

    caminho = Path(caminho) if caminho is not None else achar_tradutor()
    if not caminho.exists():
        raise FileNotFoundError(caminho)

    aba = xlrd.open_workbook(str(caminho)).sheet_by_index(0)
    cabecalho = [str(aba.cell_value(0, c)).strip() for c in range(aba.ncols)]
    if COLUNA_CODIGO not in cabecalho or COLUNA_PRODUTO not in cabecalho:
        raise ValueError(f"{caminho} não tem as colunas esperadas")
    indice_codigo = cabecalho.index(COLUNA_CODIGO)
    indice_produto = cabecalho.index(COLUNA_PRODUTO)

    tabela: dict[str, str] = {}
    for numero_da_linha in range(1, aba.nrows):
        codigo = aba.cell_value(numero_da_linha, indice_codigo)
        produto = aba.cell_value(numero_da_linha, indice_produto)
        if codigo == "" or produto == "":
            continue
        if isinstance(codigo, float):
            codigo = int(codigo)
        tabela[str(codigo).strip().zfill(TAMANHO_DO_CODIGO)] = str(produto).strip()
    return tabela


def _linha_util(linha: str) -> tuple[str, float, float, float] | None:
    forma = _numero(_campo(linha, *CAMPOS["forma"]))
    if forma is None or int(forma) not in FORMAS_MONETARIAS:
        return None
    valor = _numero(_campo(linha, *CAMPOS["valor"]))
    if valor is None or valor <= 0 or valor >= VALOR_SENTINELA:
        return None
    quantidade = _numero(_campo(linha, *CAMPOS["quantidade"]))
    if quantidade is None or quantidade <= 0:
        return None
    peso = _numero(_campo(linha, *CAMPOS["peso"]))
    if peso is None or peso <= 0:
        return None
    codigo = _campo(linha, *CAMPOS["produto"]).strip()[:TAMANHO_DO_CODIGO]
    if not codigo:
        return None
    return codigo, valor, quantidade, peso


def calcular(
    caminho_caderneta: Path = ARQUIVO_CADERNETA,
    caminho_tradutor: Path | None = None,
    minimo_de_registros: int = MINIMO_DE_REGISTROS,
) -> list[Preco]:
    caminho_caderneta = Path(caminho_caderneta)
    if not caminho_caderneta.exists():
        raise FileNotFoundError(caminho_caderneta)

    nomes = ler_tradutor(caminho_tradutor)
    reais: dict[str, float] = {}
    quilos: dict[str, float] = {}
    registros: dict[str, int] = {}

    with open(caminho_caderneta, encoding="latin-1") as arquivo:
        for linha in arquivo:
            util = _linha_util(linha)
            if util is None:
                continue
            codigo, valor, quantidade, peso = util
            produto = nomes.get(codigo)
            if produto is None:
                continue
            reais[produto] = reais.get(produto, 0.0) + valor * peso
            quilos[produto] = quilos.get(produto, 0.0) + quantidade * peso
            registros[produto] = registros.get(produto, 0) + 1

    precos = [
        Preco(produto, reais[produto] / quilos[produto], registros[produto])
        for produto in quilos
        if quilos[produto] > 0 and registros[produto] >= minimo_de_registros
    ]
    return sorted(precos, key=lambda p: p.produto)


def deflacionar(precos: list[Preco], fator: float) -> list[Preco]:
    return [preco.deflacionado(fator) for preco in precos]


def _decimal(valor: float, casas: int = 2) -> str:
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _main() -> int:
    try:
        precos = calcular()
    except FileNotFoundError as erro:
        print(f"não encontrei {erro} — veja o README")
        return 1

    print(f"{len(precos)} produtos com preço estimado\n")
    ordenados = sorted(precos, key=lambda p: p.reais_por_kg)
    print("mais baratos:")
    for preco in ordenados[:8]:
        print(f"  R$ {_decimal(preco.reais_por_kg):>9} /kg   {preco.produto}")
    print("\nmais caros:")
    for preco in ordenados[-8:]:
        print(f"  R$ {_decimal(preco.reais_por_kg):>9} /kg   {preco.produto}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
