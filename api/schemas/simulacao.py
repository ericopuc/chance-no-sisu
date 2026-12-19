from pydantic import BaseModel, Field
from typing import List, Literal, Optional

from model import Oferta


# códigos de modalidade aceitos na simulação (ver MODALIDADES em simulacao.py)
CodigoModalidade = Literal["AC", "LB_PP", "LB_I", "LB_Q", "LB_PCD", "LB_EP",
                           "LI_PP", "LI_I", "LI_Q", "LI_PCD", "LI_EP"]


class SimulacaoSchema(BaseModel):
    """ Define os dados que o candidato informa para simular suas chances: as cinco notas
        do Enem (0 a 1000), de 1 a 10 cursos de interesse, a modalidade de concorrência e,
        opcionalmente, o recorte de lugar. O recorte mais específico informado vale
        (município > UF > região); sem recorte, a busca é no Brasil inteiro.
    """
    nota_linguagens: float = Field(650.0, ge=0, le=1000)
    nota_humanas: float = Field(640.0, ge=0, le=1000)
    nota_natureza: float = Field(620.0, ge=0, le=1000)
    nota_matematica: float = Field(720.0, ge=0, le=1000)
    nota_redacao: float = Field(860.0, ge=0, le=1000)
    cursos: List[str] = Field(["ENGENHARIA DE PRODUÇÃO", "ENGENHARIA ELÉTRICA"],
                              min_length=1, max_length=10)
    modalidade: CodigoModalidade = "AC"
    regiao: Optional[str] = Field(None, max_length=20)
    uf: Optional[str] = Field(None, min_length=2, max_length=2, examples=["RJ"])
    municipio: Optional[str] = Field(None, max_length=100)


class OfertaSimuladaSchema(BaseModel):
    """ Define como uma oferta é representada no resultado da simulação. A chance é a
        probabilidade de aprovação estimada pelo modelo (0 a 1); notas em pontos do Enem.
    """
    id: int = 1
    curso: str = "ENGENHARIA DE PRODUÇÃO"
    grau: str = "Bacharelado"
    turno: str = "Integral"
    sigla_ies: str = "UFF"
    instituicao: str = "UNIVERSIDADE FEDERAL FLUMINENSE"
    campus: str = "Escola de Engenharia"
    municipio: str = "Niterói"
    uf: str = "RJ"
    vagas: int = 20
    concorrencia: float = 12.4
    nota_ponderada: float = 712.3
    nota_corte: float = 698.5
    chance: float = 0.74
    faixa: Literal["alta", "media", "baixa", "sem_chance", "inelegivel"] = "alta"
    motivo: str = ""


class ResumoSimulacaoSchema(BaseModel):
    """ Define a contagem de ofertas encontradas em cada faixa de chance.
    """
    alta: int = 4
    media: int = 6
    baixa: int = 15
    sem_chance: int = 3
    inelegivel: int = 1


class SimulacaoViewSchema(BaseModel):
    """ Define como o resultado da simulação será retornado: as ofertas ordenadas da maior
        para a menor chance, o resumo por faixa e o total encontrado (antes do limite).
    """
    total: int = 26
    resumo: ResumoSimulacaoSchema
    ofertas: List[OfertaSimuladaSchema]


def apresenta_oferta_simulada(oferta: Oferta, nota_ponderada: float, chance: float,
                              faixa: str, motivo: str = "") -> dict:
    """ Retorna uma representação da oferta simulada seguindo o schema definido em
        OfertaSimuladaSchema.

    Arguments:
        oferta: oferta do catálogo.
        nota_ponderada: nota do candidato na oferta.
        chance: probabilidade de aprovação (0 a 1).
        faixa: faixa de chance (alta, media, baixa, sem_chance ou inelegivel).
        motivo: motivo da inelegibilidade, quando houver.
    """
    return {
        "id": oferta.id,
        "curso": oferta.curso,
        "grau": oferta.grau,
        "turno": oferta.turno,
        "sigla_ies": oferta.sigla_ies,
        "instituicao": oferta.instituicao,
        "campus": oferta.campus,
        "municipio": oferta.municipio,
        "uf": oferta.uf,
        "vagas": oferta.vagas,
        "concorrencia": oferta.concorrencia(),
        "nota_ponderada": nota_ponderada,
        "nota_corte": oferta.nota_corte,
        "chance": round(chance, 3),
        "faixa": faixa,
        "motivo": motivo,
    }


def apresenta_simulacao(ofertas: list, limite: int) -> dict:
    """ Retorna uma representação da simulação seguindo o schema definido em
        SimulacaoViewSchema, com as ofertas já ordenadas pela chance.

    Arguments:
        ofertas: ofertas simuladas (dicionários de apresenta_oferta_simulada).
        limite: quantidade máxima de ofertas devolvidas.
    """
    resumo = {"alta": 0, "media": 0, "baixa": 0, "sem_chance": 0, "inelegivel": 0}
    for oferta in ofertas:
        resumo[oferta["faixa"]] += 1

    ordenadas = sorted(ofertas, key=lambda oferta: (-oferta["chance"], oferta["nota_corte"]))
    return {"total": len(ofertas), "resumo": resumo, "ofertas": ordenadas[:limite]}
