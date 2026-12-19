"""
Teste de desempenho do modelo de machine learning.

Carrega o modelo exatamente como a API (mesmo arquivo, mesma verificação de hash) e mede
o desempenho no conjunto de teste exportado pelo notebook, que não foi usado no treino nem
na escolha de hiperparâmetros. Um modelo substituto que não atenda a todos os requisitos
reprova o teste e, como o teste roda no build da imagem Docker, não é implantado.

Os requisitos e a justificativa de cada um estão na seção 8.3 do notebook.
"""
import os

import pandas as pd
import pytest
from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score

from preditor import carrega_modelo, monta_atributos, ModeloInvalidoError
from config import MODELO_CAMINHO, MODELO_SHA256, CHANCE_MEDIA


# conjunto de teste exportado pelo notebook (holdout de 20%)
ARQUIVO_TESTE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados",
                             "sisu_teste.csv")

# requisitos mínimos de desempenho, medidos com o limiar de decisão da aplicação
AUC_MINIMA = 0.95
RECALL_MINIMO = 0.70
PRECISAO_MINIMA = 0.50
F1_MINIMO = 0.62


@pytest.fixture(scope="module")
def avaliacao():
    """ Probabilidades do modelo e da regra ingênua para o conjunto de teste. """
    modelo = carrega_modelo(MODELO_CAMINHO, MODELO_SHA256)
    dados = pd.read_csv(ARQUIVO_TESTE)
    atributos = monta_atributos(dados)
    return {
        "y": dados["aprovado"],
        "probabilidade": modelo.predict_proba(atributos)[:, 1],
        "regra": atributos["diferenca_corte"],
    }


def test_auc_minima(avaliacao):
    """ O modelo ordena bem os candidatos pela chance de aprovação. """
    auc = roc_auc_score(avaliacao["y"], avaliacao["probabilidade"])
    assert auc >= AUC_MINIMA, f"ROC AUC {auc:.4f} abaixo de {AUC_MINIMA}"


def test_recall_minimo(avaliacao):
    """ O modelo não esconde ofertas onde o candidato seria aprovado. """
    previsao = avaliacao["probabilidade"] >= CHANCE_MEDIA
    recall = recall_score(avaliacao["y"], previsao)
    assert recall >= RECALL_MINIMO, f"Recall {recall:.4f} abaixo de {RECALL_MINIMO}"


def test_precisao_minima(avaliacao):
    """ Ao menos metade das ofertas indicadas como prováveis se confirma. """
    previsao = avaliacao["probabilidade"] >= CHANCE_MEDIA
    precisao = precision_score(avaliacao["y"], previsao)
    assert precisao >= PRECISAO_MINIMA, f"Precisão {precisao:.4f} abaixo de {PRECISAO_MINIMA}"


def test_f1_minimo(avaliacao):
    """ Equilíbrio entre recall e precisão da classe aprovado. """
    previsao = avaliacao["probabilidade"] >= CHANCE_MEDIA
    f1 = f1_score(avaliacao["y"], previsao)
    assert f1 >= F1_MINIMO, f"F1 {f1:.4f} abaixo de {F1_MINIMO}"


def test_supera_regra_ingenua(avaliacao):
    """ O modelo é melhor que a regra "nota >= corte anterior" em AUC e F1. """
    y = avaliacao["y"]
    auc_modelo = roc_auc_score(y, avaliacao["probabilidade"])
    auc_regra = roc_auc_score(y, avaliacao["regra"])
    f1_modelo = f1_score(y, avaliacao["probabilidade"] >= CHANCE_MEDIA)
    f1_regra = f1_score(y, avaliacao["regra"] >= 0)
    assert auc_modelo > auc_regra, f"AUC {auc_modelo:.4f} não supera a regra ({auc_regra:.4f})"
    assert f1_modelo > f1_regra, f"F1 {f1_modelo:.4f} não supera a regra ({f1_regra:.4f})"


def test_modelo_adulterado_nao_carrega(tmp_path):
    """ Um arquivo de modelo diferente do esperado é recusado antes de ser aberto. """
    adulterado = tmp_path / "modelo.joblib"
    with open(MODELO_CAMINHO, "rb") as original:
        adulterado.write_bytes(original.read() + b"\x00")

    with pytest.raises(ModeloInvalidoError):
        carrega_modelo(str(adulterado), MODELO_SHA256)
