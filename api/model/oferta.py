from sqlalchemy import Column, String, Integer, Float

from model import Base


# tipos de modalidade atendidos pelo simulador (mesmos rótulos usados no treino do modelo)
TIPO_AMPLA = "ampla"
TIPO_LEI_COTAS = "lei_cotas"


class Oferta(Base):
    """ Uma vaga do Sisu: curso em um campus e turno, numa modalidade de concorrência.
        Os dados vêm do catálogo público do Sisu 2025 (vagas ofertadas e notas de corte).
    """
    __tablename__ = 'oferta'

    id = Column("pk_oferta", Integer, primary_key=True)
    codigo_curso = Column(String(20), nullable=False)
    curso = Column(String(200), nullable=False, index=True)
    grau = Column(String(60), nullable=False)
    turno = Column(String(20), nullable=False)
    sigla_ies = Column(String(40), nullable=False)
    instituicao = Column(String(200), nullable=False)
    campus = Column(String(200), nullable=False)
    municipio = Column(String(100), nullable=False, index=True)
    uf = Column(String(2), nullable=False, index=True)
    regiao = Column(String(20), nullable=False, index=True)
    categoria_adm = Column(String(40), nullable=False)

    # "ampla" ou "lei_cotas" e o código da cota no Sisu (AC, LB_PPI, LI_EP...)
    tipo_modalidade = Column(String(20), nullable=False)
    cota = Column(String(20), nullable=False, index=True)

    vagas = Column(Integer, nullable=False)

    # pesos das provas do Enem na nota ponderada do curso
    peso_l = Column(Float, nullable=False)
    peso_ch = Column(Float, nullable=False)
    peso_cn = Column(Float, nullable=False)
    peso_m = Column(Float, nullable=False)
    peso_r = Column(Float, nullable=False)

    # notas mínimas exigidas por prova e média mínima (0 quando o curso não exige)
    nota_minima_l = Column(Float, nullable=False, default=0)
    nota_minima_ch = Column(Float, nullable=False, default=0)
    nota_minima_cn = Column(Float, nullable=False, default=0)
    nota_minima_m = Column(Float, nullable=False, default=0)
    nota_minima_r = Column(Float, nullable=False, default=0)
    media_minima = Column(Float, nullable=False, default=0)

    # nota de corte e inscritos no Sisu 2025: a "edição anterior" de quem simula hoje
    nota_corte = Column(Float, nullable=False)
    inscritos = Column(Integer, nullable=False)

    def concorrencia(self) -> float:
        """ Candidatos por vaga na edição de referência. """
        return round(self.inscritos / self.vagas, 2)
