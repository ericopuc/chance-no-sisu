"""
Testes das regras de domínio da simulação e das rotas da API.
"""
from types import SimpleNamespace

from simulacao import calcula_nota_ponderada, verifica_minimas, verifica_sem_chance, \
    classifica_chance


# notas de um candidato usadas nos testes
NOTAS = {"l": 650.0, "ch": 640.0, "cn": 620.0, "m": 720.0, "r": 860.0}

# corpo válido de uma simulação
SIMULACAO = {
    "nota_linguagens": 650, "nota_humanas": 640, "nota_natureza": 620,
    "nota_matematica": 720, "nota_redacao": 860,
    "cursos": ["ENGENHARIA DE PRODUÇÃO", "ENGENHARIA ELÉTRICA"],
    "modalidade": "AC", "uf": "RJ",
}


def oferta_exemplo(**campos):
    """ Oferta mínima com pesos e notas mínimas, para testar as regras sem o banco. """
    padrao = {"peso_l": 1, "peso_ch": 1, "peso_cn": 2, "peso_m": 3, "peso_r": 1,
              "nota_minima_l": 0, "nota_minima_ch": 0, "nota_minima_cn": 0,
              "nota_minima_m": 0, "nota_minima_r": 0, "media_minima": 0}
    return SimpleNamespace(**{**padrao, **campos})


# ---------------------------------------------------------------------------
# Regras de domínio
# ---------------------------------------------------------------------------

def test_nota_ponderada():
    """ A nota na oferta é a média das notas ponderada pelos pesos do curso. """
    esperado = (650 + 640 + 2 * 620 + 3 * 720 + 860) / 8
    assert calcula_nota_ponderada(NOTAS, oferta_exemplo()) == round(esperado, 2)


def test_minima_por_prova():
    """ Abaixo da nota mínima de uma prova, a oferta fica inelegível. """
    motivo = verifica_minimas(NOTAS, oferta_exemplo(nota_minima_m=750), 700)
    assert "Matemática" in motivo


def test_media_minima():
    """ Abaixo da média mínima exigida, a oferta fica inelegível. """
    motivo = verifica_minimas(NOTAS, oferta_exemplo(media_minima=720), 700)
    assert "Média mínima" in motivo


def test_sem_restricao():
    """ Atingindo todas as mínimas, não há motivo de inelegibilidade. """
    assert verifica_minimas(NOTAS, oferta_exemplo(nota_minima_r=500), 700) == ""


def test_sem_chance_muito_abaixo_do_corte():
    """ Mais de 150 pontos abaixo do corte de referência não há chance. """
    assert "abaixo do corte" in verifica_sem_chance(oferta_exemplo(nota_corte=788.5), 10)
    assert verifica_sem_chance(oferta_exemplo(nota_corte=788.5), 700) == ""


def test_faixas_de_chance():
    """ A probabilidade vira as faixas alta, média e baixa. """
    assert classifica_chance(0.9) == "alta"
    assert classifica_chance(0.5) == "media"
    assert classifica_chance(0.1) == "baixa"


# ---------------------------------------------------------------------------
# Rotas
# ---------------------------------------------------------------------------

def test_lista_cursos(client):
    """ A listagem traz os cursos do catálogo com a quantidade de ofertas. """
    resposta = client.get("/cursos")
    assert resposta.status_code == 200
    nomes = [curso["nome"] for curso in resposta.json["cursos"]]
    assert "ENGENHARIA DE PRODUÇÃO" in nomes


def test_lista_locais(client):
    """ Os locais trazem as 5 regiões e as UFs com seus municípios. """
    resposta = client.get("/locais")
    assert resposta.status_code == 200
    assert len(resposta.json["regioes"]) == 5
    rj = next(uf for uf in resposta.json["ufs"] if uf["sigla"] == "RJ")
    assert "Rio de Janeiro" in rj["municipios"]


def test_lista_modalidades(client):
    """ As modalidades incluem a ampla concorrência. """
    resposta = client.get("/modalidades")
    assert resposta.status_code == 200
    assert resposta.json["modalidades"][0]["codigo"] == "AC"


def test_simulacao_ordenada(client):
    """ A simulação devolve as ofertas do recorte, da maior para a menor chance. """
    resposta = client.post("/simulacao", json=SIMULACAO)
    assert resposta.status_code == 200
    ofertas = resposta.json["ofertas"]
    assert ofertas
    assert all(oferta["uf"] == "RJ" for oferta in ofertas)
    chances = [oferta["chance"] for oferta in ofertas]
    assert chances == sorted(chances, reverse=True)
    assert sum(resposta.json["resumo"].values()) == resposta.json["total"]


def test_simulacao_nota_muito_baixa(client):
    """ Com notas muito abaixo dos cortes, todas as ofertas ficam sem chance (0%). """
    notas_baixas = {chave: 10 for chave in SIMULACAO if chave.startswith("nota_")}
    resposta = client.post("/simulacao", json={**SIMULACAO, **notas_baixas})
    assert resposta.status_code == 200
    faixas = {oferta["faixa"] for oferta in resposta.json["ofertas"]}
    assert faixas <= {"sem_chance", "inelegivel"}
    assert all(oferta["chance"] == 0 for oferta in resposta.json["ofertas"])


def test_simulacao_nota_invalida(client):
    """ Nota fora de 0 a 1000 é recusada com o erro de validação padrão. """
    resposta = client.post("/simulacao", json={**SIMULACAO, "nota_redacao": 1200})
    assert resposta.status_code == 422
    assert resposta.json["mensagem"] == "Erro de validação dos dados de entrada"


def test_simulacao_limite_de_cursos(client):
    """ Mais de 10 cursos é recusado com o erro de validação padrão. """
    cursos = [f"CURSO {numero}" for numero in range(11)]
    resposta = client.post("/simulacao", json={**SIMULACAO, "cursos": cursos})
    assert resposta.status_code == 422


def test_simulacao_sem_ofertas(client):
    """ Curso inexistente no recorte devolve 404 com a mensagem padrão. """
    resposta = client.post("/simulacao", json={**SIMULACAO, "cursos": ["CURSO INEXISTENTE"]})
    assert resposta.status_code == 404
    assert resposta.json["mensagem"].endswith(":/")
