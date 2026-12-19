"""
Regras de domínio da simulação de chances no Sisu.

- A nota do candidato em uma oferta é a média das cinco notas do Enem ponderada pelos pesos
  definidos pelo curso (mesma conta do Sisu, sem bônus regionais).
- Uma oferta só é elegível se o candidato atingir as notas mínimas por prova e a média
  mínima exigidas pelo curso; caso contrário a chance é zero, sem consultar o modelo.
- Uma oferta cujo corte de referência fica mais de DIFERENCA_SEM_CHANCE pontos acima da
  nota do candidato é marcada como "sem chance", também sem consultar o modelo: quase
  ninguém é aprovado tão abaixo do corte, e nessa região o modelo extrapola.
- A probabilidade estimada pelo modelo vira uma faixa: alta, média ou baixa
  (limites em CHANCE_ALTA e CHANCE_MEDIA, no config.py).
"""
from config import CHANCE_ALTA, CHANCE_MEDIA, DIFERENCA_SEM_CHANCE


# provas do Enem: sufixo usado nas colunas da oferta e nome exibido
PROVAS = {
    "l": "Linguagens",
    "ch": "Ciências Humanas",
    "cn": "Ciências da Natureza",
    "m": "Matemática",
    "r": "Redação",
}

# modalidades que o usuário pode escolher: descrição e códigos de cota do Sisu que
# correspondem a ela. A maioria das instituições reúne pretos, pardos e indígenas em uma
# única cota (PPI); algumas separam pretos e pardos (PP) de indígenas (I)
MODALIDADES = {
    "AC": ("Ampla concorrência", ("AC",)),
    "LB_PP": ("Escola pública, renda até 1 salário mínimo, pretos ou pardos",
              ("LB_PPI", "LB_PP")),
    "LB_I": ("Escola pública, renda até 1 salário mínimo, indígenas", ("LB_PPI", "LB_I")),
    "LB_Q": ("Escola pública, renda até 1 salário mínimo, quilombolas", ("LB_Q",)),
    "LB_PCD": ("Escola pública, renda até 1 salário mínimo, pessoas com deficiência",
               ("LB_PCD",)),
    "LB_EP": ("Escola pública, renda até 1 salário mínimo", ("LB_EP",)),
    "LI_PP": ("Escola pública, qualquer renda, pretos ou pardos", ("LI_PPI", "LI_PP")),
    "LI_I": ("Escola pública, qualquer renda, indígenas", ("LI_PPI", "LI_I")),
    "LI_Q": ("Escola pública, qualquer renda, quilombolas", ("LI_Q",)),
    "LI_PCD": ("Escola pública, qualquer renda, pessoas com deficiência", ("LI_PCD",)),
    "LI_EP": ("Escola pública, qualquer renda", ("LI_EP",)),
}

# faixas de chance devolvidas pela API
FAIXA_ALTA = "alta"
FAIXA_MEDIA = "media"
FAIXA_BAIXA = "baixa"
FAIXA_SEM_CHANCE = "sem_chance"
FAIXA_INELEGIVEL = "inelegivel"


def calcula_nota_ponderada(notas: dict, oferta) -> float:
    """ Média das notas do Enem ponderada pelos pesos da oferta.

    Arguments:
        notas: notas do candidato por prova, com as chaves de PROVAS (l, ch, cn, m, r).
        oferta: oferta do catálogo, com os atributos peso_<prova>.
    """
    pesos = {prova: getattr(oferta, f"peso_{prova}") for prova in PROVAS}
    soma_pesos = sum(pesos.values())
    soma = sum(notas[prova] * pesos[prova] for prova in PROVAS)
    return round(soma / soma_pesos, 2)


def verifica_minimas(notas: dict, oferta, nota_ponderada: float) -> str:
    """ Devolve o motivo de inelegibilidade (texto vazio quando o candidato atinge todas
        as notas mínimas e a média mínima da oferta).

    Arguments:
        notas: notas do candidato por prova.
        oferta: oferta do catálogo, com os atributos nota_minima_<prova> e media_minima.
        nota_ponderada: nota do candidato na oferta.
    """
    for prova, nome in PROVAS.items():
        minima = getattr(oferta, f"nota_minima_{prova}")
        if notas[prova] < minima:
            return f"Nota mínima em {nome}: {minima:.0f}"
    if nota_ponderada < oferta.media_minima:
        return f"Média mínima exigida: {oferta.media_minima:.0f}"
    return ""


def verifica_sem_chance(oferta, nota_ponderada: float) -> str:
    """ Devolve o motivo quando a nota do candidato está tão abaixo do corte de referência
        que não há chance real de aprovação (texto vazio caso contrário).

    Arguments:
        oferta: oferta do catálogo, com o atributo nota_corte.
        nota_ponderada: nota do candidato na oferta.
    """
    diferenca = oferta.nota_corte - nota_ponderada
    if diferenca > DIFERENCA_SEM_CHANCE:
        return f"Sua nota está {diferenca:.0f} pontos abaixo do corte de 2025"
    return ""


def classifica_chance(probabilidade: float) -> str:
    """ Converte a probabilidade de aprovação em uma faixa de chance. """
    if probabilidade >= CHANCE_ALTA:
        return FAIXA_ALTA
    if probabilidade >= CHANCE_MEDIA:
        return FAIXA_MEDIA
    return FAIXA_BAIXA
