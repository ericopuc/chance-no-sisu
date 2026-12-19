from pydantic import BaseModel
from typing import List


class CursoSchema(BaseModel):
    """ Define como um curso do catálogo é representado na listagem.
    """
    nome: str = "ENGENHARIA DE PRODUÇÃO"
    ofertas: int = 312


class ListagemCursosSchema(BaseModel):
    """ Define como a listagem de cursos será retornada.
    """
    cursos: List[CursoSchema]


class UfSchema(BaseModel):
    """ Define como uma unidade da federação é representada, com os municípios que
        têm ofertas no catálogo.
    """
    sigla: str = "RJ"
    regiao: str = "Sudeste"
    municipios: List[str] = ["Niterói", "Rio de Janeiro"]


class ListagemLocaisSchema(BaseModel):
    """ Define como os locais disponíveis para o recorte da simulação serão retornados.
    """
    regioes: List[str] = ["Centro-Oeste", "Nordeste", "Norte", "Sudeste", "Sul"]
    ufs: List[UfSchema]


class ModalidadeSchema(BaseModel):
    """ Define como uma modalidade de concorrência é representada.
    """
    codigo: str = "AC"
    descricao: str = "Ampla concorrência"


class ListagemModalidadesSchema(BaseModel):
    """ Define como a listagem de modalidades será retornada.
    """
    modalidades: List[ModalidadeSchema]


def apresenta_cursos(cursos: list) -> dict:
    """ Retorna uma representação dos cursos seguindo o schema definido em
        ListagemCursosSchema.

    Arguments:
        cursos: lista de tuplas (nome do curso, quantidade de ofertas).
    """
    return {"cursos": [{"nome": nome, "ofertas": ofertas} for nome, ofertas in cursos]}


def apresenta_locais(locais: list) -> dict:
    """ Retorna uma representação dos locais seguindo o schema definido em
        ListagemLocaisSchema.

    Arguments:
        locais: lista de tuplas (região, UF, município), sem repetição.
    """
    ufs = {}
    for regiao, uf, municipio in locais:
        item = ufs.setdefault(uf, {"sigla": uf, "regiao": regiao, "municipios": []})
        item["municipios"].append(municipio)

    for item in ufs.values():
        item["municipios"].sort()

    return {
        "regioes": sorted({regiao for regiao, _, _ in locais}),
        "ufs": [ufs[sigla] for sigla in sorted(ufs)],
    }


def apresenta_modalidades(modalidades: dict) -> dict:
    """ Retorna uma representação das modalidades seguindo o schema definido em
        ListagemModalidadesSchema.

    Arguments:
        modalidades: dicionário código -> (descrição, cotas correspondentes).
    """
    return {"modalidades": [{"codigo": codigo, "descricao": descricao}
                            for codigo, (descricao, _) in modalidades.items()]}
