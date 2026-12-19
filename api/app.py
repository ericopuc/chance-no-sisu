import json

from flask_openapi3 import OpenAPI, Info, Tag
from flask import redirect, make_response, jsonify
from flask_cors import CORS
from pydantic import ValidationError
from sqlalchemy import func

from model import Session, Oferta
from schemas import *
from catalogo import carrega_catalogo
from preditor import carrega_modelo, calcula_probabilidades, ModeloInvalidoError
from simulacao import MODALIDADES, FAIXA_INELEGIVEL, FAIXA_SEM_CHANCE, \
    calcula_nota_ponderada, verifica_minimas, verifica_sem_chance, classifica_chance
from config import MODELO_CAMINHO, MODELO_SHA256, MAX_OFERTAS
from logger import logger


def callback_validacao(e: ValidationError):
    """ Padroniza a resposta de erro de validação (422) como um objeto único,
        no formato do ValidacaoErrorSchema, em vez da lista padrão do framework.
    """
    corpo = {
        "mensagem": "Erro de validação dos dados de entrada",
        "detalhes": json.loads(e.json()),
    }
    response = make_response(jsonify(corpo))
    response.status_code = 422
    return response


info = Info(title="Chance no SISU API", version="1.0.0",
            description="Estimativa da chance de aprovação no Sisu por curso e instituição, "
                        "com um modelo de machine learning embarcado.")
app = OpenAPI(__name__, info=info,
              validation_error_model=ValidacaoErrorSchema,
              validation_error_callback=callback_validacao)
CORS(app)

# definindo tags
home_tag = Tag(name="Documentação", description="Seleção de documentação: Swagger")
catalogo_tag = Tag(name="Catálogo", description="Cursos, locais e modalidades disponíveis no Sisu 2025")
simulacao_tag = Tag(name="Simulação", description="Chance de aprovação do candidato nas ofertas escolhidas")

# resposta de erro de validação (422); declarada em todas as rotas para que o
# framework documente o objeto único em vez de injetar a lista padrão
VALIDACAO_RESPONSE = {"422": ValidacaoErrorSchema}


def erro(mensagem: str, codigo: int, contexto: str = ""):
    """ Registra o aviso de erro e devolve a resposta padrão (ErrorSchema).

    Arguments:
        mensagem: mensagem devolvida ao cliente.
        codigo: código HTTP da resposta.
        contexto: prefixo opcional usado apenas no log para identificar a origem.
    """
    logger.warning(f"{contexto} {mensagem}".strip())
    return {"mensagem": mensagem}, codigo


# carga do catálogo e do modelo na inicialização; sem o modelo a simulação responde 503,
# mas o catálogo e a documentação continuam disponíveis
carrega_catalogo(Session())
try:
    modelo = carrega_modelo(MODELO_CAMINHO, MODELO_SHA256)
    logger.info(f"Modelo carregado de '{MODELO_CAMINHO}'")
except ModeloInvalidoError as e:
    modelo = None
    logger.error(e.mensagem)


@app.get('/', doc_ui=False)
def home():
    """Redireciona para a documentação Swagger."""
    return redirect('/openapi/swagger')


# ---------------------------------------------------------------------------
# Catálogo
# ---------------------------------------------------------------------------

@app.get('/cursos', tags=[catalogo_tag],
         responses={"200": ListagemCursosSchema, **VALIDACAO_RESPONSE})
def get_cursos():
    """Lista os cursos do catálogo com a quantidade de ofertas de cada um

    Os nomes seguem o cadastro do MEC (em maiúsculas) e vêm em ordem alfabética.
    """
    logger.debug("Coletando cursos")
    session = Session()
    cursos = session.query(Oferta.curso, func.count(Oferta.id)) \
        .group_by(Oferta.curso).order_by(Oferta.curso).all()
    return apresenta_cursos(cursos), 200


@app.get('/locais', tags=[catalogo_tag],
         responses={"200": ListagemLocaisSchema, **VALIDACAO_RESPONSE})
def get_locais():
    """Lista as regiões, as UFs e os municípios que têm ofertas no catálogo

    Usado para montar o recorte de lugar da simulação.
    """
    logger.debug("Coletando locais")
    session = Session()
    locais = session.query(Oferta.regiao, Oferta.uf, Oferta.municipio).distinct().all()
    return apresenta_locais(locais), 200


@app.get('/modalidades', tags=[catalogo_tag],
         responses={"200": ListagemModalidadesSchema, **VALIDACAO_RESPONSE})
def get_modalidades():
    """Lista as modalidades de concorrência atendidas pela simulação

    Ampla concorrência e as cotas da Lei nº 12.711/2012. Ações afirmativas próprias
    das instituições e bônus regionais não são simulados.
    """
    return apresenta_modalidades(MODALIDADES), 200


# ---------------------------------------------------------------------------
# Simulação
# ---------------------------------------------------------------------------

@app.post('/simulacao', tags=[simulacao_tag],
          responses={"200": SimulacaoViewSchema, "404": ErrorSchema, "503": ErrorSchema,
                     **VALIDACAO_RESPONSE})
def add_simulacao(body: SimulacaoSchema):
    """Simula a chance de aprovação do candidato nas ofertas dos cursos escolhidos

    Para cada oferta dos cursos, na modalidade e no recorte de lugar informados, calcula
    a nota ponderada pelos pesos do curso, confere as notas mínimas e estima a
    probabilidade de aprovação com o modelo, usando a nota de corte e a concorrência do
    Sisu 2025 como referência. Devolve as ofertas da maior para a menor chance.
    As notas informadas não são armazenadas.
    """
    if modelo is None:
        return erro("Modelo de previsão indisponível no momento :/", 503, "[simulacao]")

    notas = {"l": body.nota_linguagens, "ch": body.nota_humanas, "cn": body.nota_natureza,
             "m": body.nota_matematica, "r": body.nota_redacao}
    _, cotas = MODALIDADES[body.modalidade]

    session = Session()
    consulta = session.query(Oferta).filter(Oferta.curso.in_(body.cursos),
                                            Oferta.cota.in_(cotas))
    # o recorte mais específico informado vale
    if body.municipio:
        consulta = consulta.filter(Oferta.municipio == body.municipio)
    elif body.uf:
        consulta = consulta.filter(Oferta.uf == body.uf.upper())
    elif body.regiao:
        consulta = consulta.filter(Oferta.regiao == body.regiao)
    ofertas = consulta.all()

    if not ofertas:
        return erro("Nenhuma oferta encontrada para esses cursos, modalidade e local :/",
                    404, "[simulacao]")

    # só as ofertas elegíveis e ao alcance vão para o modelo; as demais têm chance zero
    elegiveis, resultado = [], []
    for oferta in ofertas:
        nota_ponderada = calcula_nota_ponderada(notas, oferta)
        motivo = verifica_minimas(notas, oferta, nota_ponderada)
        if motivo:
            resultado.append(apresenta_oferta_simulada(oferta, nota_ponderada, 0.0,
                                                       FAIXA_INELEGIVEL, motivo))
            continue

        motivo = verifica_sem_chance(oferta, nota_ponderada)
        if motivo:
            resultado.append(apresenta_oferta_simulada(oferta, nota_ponderada, 0.0,
                                                       FAIXA_SEM_CHANCE, motivo))
        else:
            elegiveis.append((oferta, nota_ponderada))

    linhas = [{
        "nota_candidato": nota_ponderada,
        "nota_corte_anterior": oferta.nota_corte,
        "concorrencia_anterior": oferta.concorrencia(),
        "vagas": oferta.vagas,
        "tipo_modalidade": oferta.tipo_modalidade,
        "grau": oferta.grau,
        "turno": oferta.turno,
        "regiao": oferta.regiao,
        "categoria_adm": oferta.categoria_adm,
    } for oferta, nota_ponderada in elegiveis]

    for (oferta, nota_ponderada), chance in zip(elegiveis, calcula_probabilidades(modelo, linhas)):
        resultado.append(apresenta_oferta_simulada(oferta, nota_ponderada, chance,
                                                   classifica_chance(chance)))

    logger.info(f"Simulação: {len(body.cursos)} curso(s), modalidade {body.modalidade}, "
                f"{len(ofertas)} oferta(s)")
    return apresenta_simulacao(resultado, MAX_OFERTAS), 200
