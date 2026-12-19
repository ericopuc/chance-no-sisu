"""
Prepara os dados do Chance no SISU a partir dos arquivos públicos do MEC.

Gera dois arquivos:

- dados/sisu_inscricoes.csv: amostra anonimizada de inscrições das chamadas regulares
  2019/2 e 2022/1, usada no notebook para treinar o modelo de classificação.
- api/dados/ofertas_2025.csv: catálogo das ofertas do Sisu 2025 (pesos, notas mínimas,
  vagas e nota de corte), usado pela API para montar as sugestões.

Anonimização aplicada na amostra:

- supressão de identificadores diretos: nome, CPF parcial e inscrição do Enem;
- supressão de quase-identificadores: sexo, data de nascimento, município e UF do
  candidato, curso, instituição e campus;
- generalização: a oferta é descrita só por categorias amplas (região, grau, turno,
  tipo de modalidade e categoria administrativa);
- minimização: das notas por área fica só a nota final ponderada, arredondada.

O atributo de corte usado no modelo é sempre o da edição ANTERIOR à inscrição. A nota de
corte da própria edição é o resultado do processo e não entra (vazamento de alvo).

Uso:
    python dados/preparar_dados.py <pasta_com_os_arquivos_do_mec>

A pasta precisa conter os arquivos baixados de https://dadosabertos.mec.gov.br/sisu
(chamadas regulares 2019/2 e 2022/1) e de https://www.gov.br/mec/pt-br/sisu/documentos
(planilhas de inscrições e notas de corte e de vagas ofertadas).
"""
import sys
from pathlib import Path

import pandas as pd


# raiz do repositório (este arquivo fica em dados/)
RAIZ = Path(__file__).resolve().parent.parent

# tamanho da amostra publicada para o notebook (estratificada pelo resultado)
TAMANHO_AMOSTRA = 30000

# semente usada em todos os sorteios, para a amostra ser reprodutível
SEMENTE = 42

# edições usadas no treino: arquivo de inscrições, planilha de corte da edição anterior
# e planilha da própria edição (de onde vem só o número de vagas, conhecido de antemão)
EDICOES = {
    "2019/2": {
        "inscricoes": "brutos/ListagemChamadaRegular_2019-2.csv",
        "corte_anterior": "cortes/portal-sisu-inscricoes-e-notas-de-corte-sisu-2019-1.xlsx",
        "edicao_atual": "cortes/portal-sisu-inscricoes-e-notas-de-corte-sisu-2019-2.xlsx",
    },
    "2022/1": {
        "inscricoes": "brutos/chamada_regular_sisu_2022_1.csv",
        "corte_anterior": "cortes/portal-sisu-sisu-2021-1-inscricoes-e-nota-de-corte.xlsx",
        "edicao_atual": "cortes/portal-sisu-inscricoes-e-notas-de-corte-sisu-2022-1.xlsx",
    },
}

# planilhas do Sisu 2025 que formam o catálogo de ofertas da API
VAGAS_2025 = "cortes/portal-sisu-2025-vagas-ofertadas.xlsx"
CORTE_2025 = "cortes/portal-sisu-sisu-2025-inscricoes-e-notas-de-corte.xlsx"

# os arquivos de inscrição mudam o nome das colunas entre as edições; este mapa
# padroniza para os nomes usados aqui
COLUNAS_INSCRICAO = {
    "NU_ANO": "ANO", "CO_IES_CURSO": "CODIGO_CURSO", "DS_GRAU": "GRAU",
    "DS_TURNO": "TURNO", "SG_UF_CAMPUS": "UF_CAMPUS", "CO_IES": "CODIGO_IES",
    "TP_MOD_CONCORRENCIA": "TIPO_MOD_CONCORRENCIA", "DS_MOD_CONCORRENCIA": "MOD_CONCORRENCIA",
    "NU_NOTA_CANDIDATO": "NOTA_CANDIDATO", "ST_APROVADO": "APROVADO",
}

# tipos de modalidade atendidos pelo simulador: ampla concorrência e Lei de Cotas.
# Ações afirmativas próprias (V) e bônus regional (B) variam de instituição para
# instituição e ficam de fora
TIPOS_MODALIDADE = {"A": "ampla", "L": "lei_cotas"}

# região de cada unidade da federação
REGIOES = {
    "AC": "Norte", "AM": "Norte", "AP": "Norte", "PA": "Norte", "RO": "Norte",
    "RR": "Norte", "TO": "Norte",
    "AL": "Nordeste", "BA": "Nordeste", "CE": "Nordeste", "MA": "Nordeste",
    "PB": "Nordeste", "PE": "Nordeste", "PI": "Nordeste", "RN": "Nordeste",
    "SE": "Nordeste",
    "DF": "Centro-Oeste", "GO": "Centro-Oeste", "MS": "Centro-Oeste", "MT": "Centro-Oeste",
    "ES": "Sudeste", "MG": "Sudeste", "RJ": "Sudeste", "SP": "Sudeste",
    "PR": "Sul", "RS": "Sul", "SC": "Sul",
}


def chave_oferta(codigo_curso: pd.Series, modalidade: pd.Series) -> pd.Series:
    """ Monta a chave que identifica uma oferta entre edições: código do curso no e-MEC
        mais a descrição da modalidade só com letras e números (a pontuação e os espaços
        variam entre as planilhas).
    """
    texto = modalidade.fillna("").str.upper().str.replace(r"[^A-Z0-9]", "", regex=True)
    return codigo_curso.astype(str).str.strip() + "|" + texto


def numero(serie: pd.Series) -> pd.Series:
    """ Converte texto com vírgula decimal em número (valores inválidos viram NaN). """
    return pd.to_numeric(serie.astype(str).str.replace(",", ".", regex=False), errors="coerce")


def le_planilha_corte(caminho: Path) -> pd.DataFrame:
    """ Lê a aba de dados de uma planilha "inscrições e notas de corte" do MEC.

    Arguments:
        caminho: arquivo .xlsx baixado da página de documentos do Sisu.
    """
    planilha = pd.read_excel(caminho, sheet_name=1, dtype=str)
    vagas = "QT_VAGAS_CONCORRENCIA" if "QT_VAGAS_CONCORRENCIA" in planilha else "QT_VAGAS_OFERTADAS"
    return pd.DataFrame({
        "chave": chave_oferta(planilha["CO_IES_CURSO"], planilha["DS_MOD_CONCORRENCIA"]),
        "codigo_ies": planilha["CO_IES"].str.strip(),
        "categoria_adm": planilha["DS_CATEGORIA_ADM"].str.strip(),
        "vagas": numero(planilha[vagas]),
        "nota_corte": numero(planilha["NU_NOTACORTE"]),
        "inscritos": numero(planilha["QT_INSCRICAO"]),
    }).drop_duplicates("chave")


def le_inscricoes(caminho: Path) -> pd.DataFrame:
    """ Lê um arquivo de inscrições da chamada regular, só com as colunas necessárias.
        Nome, CPF, inscrição do Enem, sexo, nascimento e município nem chegam a ser lidos.

    Arguments:
        caminho: arquivo .csv baixado do portal de dados abertos do MEC.
    """
    # os arquivos do MEC variam de separador (";" ou "|") e de codificação
    with open(caminho, "rb") as arquivo:
        inicio = arquivo.read(4096)
    separador = "|" if inicio.count(b"|") > inicio.count(b";") else ";"
    codificacao = "utf-8-sig" if inicio.startswith(b"\xef\xbb\xbf") else "latin1"

    necessarias = set(COLUNAS_INSCRICAO.values())
    usar = lambda coluna: COLUNAS_INSCRICAO.get(coluna, coluna) in necessarias
    tabela = pd.read_csv(caminho, sep=separador, encoding=codificacao, dtype=str, usecols=usar)
    return tabela.rename(columns=COLUNAS_INSCRICAO)


def monta_edicao(nome: str, arquivos: dict, origem: Path) -> pd.DataFrame:
    """ Junta as inscrições de uma edição com o corte da edição anterior e as vagas da
        edição atual, devolvendo uma linha por inscrição já sem dados pessoais.

    Arguments:
        nome: rótulo da edição (ex.: 2022/1).
        arquivos: caminhos dos arquivos da edição (ver EDICOES).
        origem: pasta onde estão os arquivos do MEC.
    """
    inscricoes = le_inscricoes(origem / arquivos["inscricoes"])
    inscricoes = inscricoes[inscricoes["TIPO_MOD_CONCORRENCIA"].isin(TIPOS_MODALIDADE)]
    inscricoes["chave"] = chave_oferta(inscricoes["CODIGO_CURSO"], inscricoes["MOD_CONCORRENCIA"])

    anterior = le_planilha_corte(origem / arquivos["corte_anterior"])
    atual = le_planilha_corte(origem / arquivos["edicao_atual"])

    dados = inscricoes.merge(
        anterior[["chave", "nota_corte", "inscritos", "vagas"]]
        .rename(columns={"nota_corte": "nota_corte_anterior",
                         "inscritos": "inscritos_anterior", "vagas": "vagas_anterior"}),
        on="chave", how="inner")
    dados = dados.merge(atual[["chave", "vagas", "codigo_ies", "categoria_adm"]],
                        on="chave", how="inner")

    resultado = pd.DataFrame({
        "edicao": nome,
        "nota_candidato": numero(dados["NOTA_CANDIDATO"]).round(1),
        "nota_corte_anterior": dados["nota_corte_anterior"].round(1),
        # candidatos por vaga na edição anterior (indicador de disputa)
        "concorrencia_anterior": (dados["inscritos_anterior"] / dados["vagas_anterior"]).round(2),
        "vagas": dados["vagas"],
        "tipo_modalidade": dados["TIPO_MOD_CONCORRENCIA"].map(TIPOS_MODALIDADE),
        "grau": dados["GRAU"].str.strip(),
        "turno": dados["TURNO"].str.strip(),
        "regiao": dados["UF_CAMPUS"].str.strip().map(REGIOES),
        "categoria_adm": dados["categoria_adm"],
        "aprovado": (dados["APROVADO"].str.strip() == "S").astype(int),
    })

    # descarta notas zeradas/ausentes e ofertas sem corte na edição anterior
    # (corte 0 significa que não houve candidato suficiente para formar o corte)
    validas = (resultado["nota_candidato"] > 0) & (resultado["nota_corte_anterior"] > 0) & \
              (resultado["vagas"] > 0) & resultado["concorrencia_anterior"].notna()
    resultado = resultado[validas].dropna()
    print(f"{nome}: {len(inscricoes)} inscrições, {len(resultado)} com corte anterior")
    return resultado


def gera_amostra(origem: Path) -> None:
    """ Gera dados/sisu_inscricoes.csv com a amostra anonimizada e estratificada. """
    edicoes = [monta_edicao(nome, arquivos, origem) for nome, arquivos in EDICOES.items()]
    completa = pd.concat(edicoes, ignore_index=True)

    # amostra estratificada pelo resultado, mantendo a proporção de aprovados
    fracao = TAMANHO_AMOSTRA / len(completa)
    amostra = completa.groupby("aprovado", group_keys=False) \
                      .sample(frac=fracao, random_state=SEMENTE) \
                      .sample(frac=1, random_state=SEMENTE)

    destino = RAIZ / "dados" / "sisu_inscricoes.csv"
    amostra.to_csv(destino, index=False)
    print(f"Amostra: {len(amostra)} linhas, {amostra['aprovado'].mean():.1%} aprovados -> {destino}")


def gera_catalogo(origem: Path) -> None:
    """ Gera api/dados/ofertas_2025.csv: uma linha por oferta (curso + campus + turno +
        modalidade) do Sisu 2025, com o corte e a concorrência dessa edição, que servem de
        "edição anterior" para a simulação.
    """
    vagas = pd.read_excel(origem / VAGAS_2025, sheet_name=1, dtype=str)
    vagas = vagas[vagas["TP_MOD_CONCORRENCIA"].isin(TIPOS_MODALIDADE)].copy()
    vagas["chave"] = chave_oferta(vagas["CO_IES_CURSO"], vagas["DS_MOD_CONCORRENCIA"])
    corte = le_planilha_corte(origem / CORTE_2025)
    catalogo = vagas.merge(corte[["chave", "nota_corte", "inscritos"]], on="chave", how="left")

    texto = lambda coluna: catalogo[coluna].fillna("").str.strip()
    saida = pd.DataFrame({
        "codigo_curso": texto("CO_IES_CURSO"),
        "curso": texto("NO_CURSO"),
        "grau": texto("DS_GRAU"),
        "turno": texto("DS_TURNO"),
        "sigla_ies": texto("SG_IES"),
        "instituicao": texto("NO_IES"),
        "campus": texto("NO_CAMPUS"),
        "municipio": texto("NO_MUNICIPIO_CAMPUS"),
        "uf": texto("SG_UF_CAMPUS"),
        "regiao": texto("SG_UF_CAMPUS").map(REGIOES),
        "categoria_adm": texto("DS_CATEGORIA_ADM"),
        "tipo_modalidade": catalogo["TP_MOD_CONCORRENCIA"].map(TIPOS_MODALIDADE),
        "cota": texto("TP_COTA"),
        "vagas": numero(catalogo["QT_VAGAS_OFERTADAS"]),
        "peso_l": numero(catalogo["PESO_LINGUAGENS"]),
        "peso_ch": numero(catalogo["PESO_CIENCIAS_HUMANAS"]),
        "peso_cn": numero(catalogo["PESO_CIENCIAS_NATUREZA"]),
        "peso_m": numero(catalogo["PESO_MATEMATICA"]),
        "peso_r": numero(catalogo["PESO_REDACAO"]),
        "nota_minima_l": numero(catalogo["NOTA_MINIMA_LINGUAGENS"]),
        "nota_minima_ch": numero(catalogo["NOTA_MINIMA_CIENCIAS_HUMANAS"]),
        "nota_minima_cn": numero(catalogo["NOTA_MINIMA_CIENCIAS_NATUREZA"]),
        "nota_minima_m": numero(catalogo["NOTA_MINIMA_MATEMATICA"]),
        "nota_minima_r": numero(catalogo["NOTA_MINIMA_REDACAO"]),
        "media_minima": numero(catalogo["NU_MEDIA_MINIMA_ENEM"]),
        "nota_corte": catalogo["nota_corte"],
        "inscritos": catalogo["inscritos"],
    })

    # sem corte em 2025 (nenhum inscrito) não há referência para estimar a chance
    saida = saida[(saida["nota_corte"] > 0) & (saida["vagas"] > 0)]
    destino = RAIZ / "api" / "dados" / "ofertas_2025.csv"
    destino.parent.mkdir(parents=True, exist_ok=True)
    saida.to_csv(destino, index=False)
    print(f"Catálogo: {len(saida)} ofertas, {saida['curso'].nunique()} cursos -> {destino}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Uso: python dados/preparar_dados.py <pasta_com_os_arquivos_do_mec>")
    pasta_origem = Path(sys.argv[1])
    gera_amostra(pasta_origem)
    gera_catalogo(pasta_origem)
