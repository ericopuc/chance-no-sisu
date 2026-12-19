"""
Carga do catálogo de ofertas do Sisu 2025 no SQLite.

O arquivo dados/ofertas_2025.csv é gerado pelo script dados/preparar_dados.py do
repositório, a partir das planilhas públicas do MEC (vagas ofertadas e notas de corte).
Na primeira execução da API a tabela `oferta` está vazia e o arquivo é copiado para o
banco; nas execuções seguintes nada é feito.

Uso: carrega_catalogo(session)
"""
import csv

from model import Oferta
from config import CATALOGO_CAMINHO
from logger import logger


# colunas numéricas do CSV e o tipo de cada uma
COLUNAS_INTEIRAS = ("vagas", "inscritos")
COLUNAS_DECIMAIS = ("peso_l", "peso_ch", "peso_cn", "peso_m", "peso_r",
                    "nota_minima_l", "nota_minima_ch", "nota_minima_cn", "nota_minima_m",
                    "nota_minima_r", "media_minima", "nota_corte")


def _converte(linha: dict) -> dict:
    """ Converte os campos numéricos de uma linha do CSV (vazio vira 0). """
    for coluna in COLUNAS_INTEIRAS:
        linha[coluna] = int(float(linha[coluna] or 0))
    for coluna in COLUNAS_DECIMAIS:
        linha[coluna] = float(linha[coluna] or 0)
    return linha


def carrega_catalogo(session, caminho: str = CATALOGO_CAMINHO) -> int:
    """ Copia o catálogo de ofertas para o banco, se a tabela ainda estiver vazia.
        Devolve o número de ofertas disponíveis.

    Arguments:
        session: sessão aberta com o banco.
        caminho: arquivo CSV do catálogo.
    """
    total = session.query(Oferta).count()
    if total:
        return total

    logger.info(f"Carregando catálogo de ofertas de '{caminho}'")
    with open(caminho, encoding="utf-8", newline="") as arquivo:
        linhas = [_converte(linha) for linha in csv.DictReader(arquivo)]

    session.bulk_insert_mappings(Oferta, linhas)
    session.commit()
    logger.info(f"Catálogo carregado: {len(linhas)} ofertas")
    return len(linhas)
