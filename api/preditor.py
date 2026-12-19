"""
Carga e uso do modelo de machine learning embarcado.

O modelo é o pipeline do scikit-learn exportado pelo notebook (pré-processamento + algoritmo
de classificação). Antes de carregar o arquivo, o hash SHA-256 é comparado com o valor
configurado: abrir um arquivo joblib/pickle executa código, então um arquivo adulterado
nunca chega a ser aberto.

O atributo derivado `diferenca_corte` é calculado aqui da mesma forma que no notebook,
para que o modelo receba os dados no formato em que foi treinado.

Uso:
    modelo = carrega_modelo(MODELO_CAMINHO, MODELO_SHA256)
    probabilidades = calcula_probabilidades(modelo, linhas)
"""
import hashlib

import joblib
import pandas as pd


# atributos de entrada do modelo, na ordem usada no treino
NUMERICOS = ["nota_candidato", "nota_corte_anterior", "diferenca_corte",
             "concorrencia_anterior", "vagas"]
CATEGORICOS = ["tipo_modalidade", "grau", "turno", "regiao", "categoria_adm"]
ATRIBUTOS = NUMERICOS + CATEGORICOS


class ModeloInvalidoError(Exception):
    """ O arquivo do modelo não existe ou não confere com o hash esperado. """

    def __init__(self, mensagem: str):
        super().__init__(mensagem)
        self.mensagem = mensagem


def calcula_hash(caminho: str) -> str:
    """ Hash SHA-256 (hexadecimal) de um arquivo. """
    with open(caminho, "rb") as arquivo:
        return hashlib.sha256(arquivo.read()).hexdigest()


def carrega_modelo(caminho: str, sha256_esperado: str):
    """ Carrega o pipeline do modelo depois de conferir a integridade do arquivo.

    Arguments:
        caminho: arquivo .joblib exportado pelo notebook.
        sha256_esperado: hash SHA-256 que o arquivo precisa ter.
    """
    try:
        hash_arquivo = calcula_hash(caminho)
    except FileNotFoundError:
        raise ModeloInvalidoError(f"Arquivo do modelo não encontrado: {caminho}")

    if hash_arquivo != sha256_esperado.strip().lower():
        raise ModeloInvalidoError(f"O hash do modelo ({hash_arquivo}) não confere com "
                                  f"MODELO_SHA256; o arquivo não será carregado")
    return joblib.load(caminho)


def monta_atributos(dados: pd.DataFrame) -> pd.DataFrame:
    """ Acrescenta o atributo derivado e devolve as colunas na ordem do treino.

    Arguments:
        dados: tabela com os atributos de entrada (sem diferenca_corte).
    """
    dados = dados.copy()
    dados["diferenca_corte"] = dados["nota_candidato"] - dados["nota_corte_anterior"]
    return dados[ATRIBUTOS]


def calcula_probabilidades(modelo, linhas: list) -> list:
    """ Probabilidade de aprovação (classe 1) para cada linha.

    Arguments:
        modelo: pipeline carregado com carrega_modelo.
        linhas: lista de dicionários com os atributos de entrada (sem diferenca_corte).
    """
    if not linhas:
        return []
    atributos = monta_atributos(pd.DataFrame(linhas))
    return modelo.predict_proba(atributos)[:, 1].tolist()
