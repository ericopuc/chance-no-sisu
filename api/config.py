import os

# pasta da API; os caminhos padrão partem dela, para a aplicação e os testes funcionarem
# de qualquer pasta (por exemplo, rodando o pytest na raiz do repositório)
PASTA_API = os.path.dirname(os.path.abspath(__file__))

# pasta onde o SQLite é criado (os testes usam uma pasta temporária)
DATABASE_DIR = os.getenv("DATABASE_DIR", os.path.join(PASTA_API, "database"))

# arquivo CSV com o catálogo de ofertas do Sisu 2025, carregado no banco na primeira execução
CATALOGO_CAMINHO = os.getenv(
    "CATALOGO_CAMINHO", os.path.join(PASTA_API, "dados", "ofertas_2025.csv"))

# arquivo do modelo de machine learning exportado pelo notebook (pipeline do scikit-learn)
MODELO_CAMINHO = os.getenv(
    "MODELO_CAMINHO", os.path.join(PASTA_API, "ml", "modelo_sisu.joblib"))
# hash SHA-256 esperado do arquivo do modelo; a API recusa carregar um arquivo diferente,
# porque abrir um joblib/pickle executa código
MODELO_SHA256 = os.getenv(
    "MODELO_SHA256", "150c83ba907957da12922da2838530fc618f0d0757ce9c7e40d30c1c8a88327e")

# probabilidade mínima (0 a 1) para uma oferta entrar na faixa "chance alta"
CHANCE_ALTA = float(os.getenv("CHANCE_ALTA", "0.7"))
# probabilidade mínima (0 a 1) para a faixa "chance média"; abaixo dela a chance é baixa.
# É o limiar de decisão escolhido no notebook (maior F1 na validação cruzada do treino) e o
# mesmo usado pelo teste de desempenho do modelo
CHANCE_MEDIA = float(os.getenv("CHANCE_MEDIA", "0.25"))

# distância (em pontos) abaixo da nota de corte de referência a partir da qual a oferta é
# marcada como "sem chance", sem consultar o modelo. Nos dados de treino, de 8.501 inscrições
# mais de 150 pontos abaixo do corte anterior, só 1 foi aprovada; além disso o modelo sai da
# região que conhece e passa a devolver probabilidades sem sentido
DIFERENCA_SEM_CHANCE = float(os.getenv("DIFERENCA_SEM_CHANCE", "150"))

# máximo de ofertas devolvidas em uma simulação (as de maior chance primeiro)
MAX_OFERTAS = int(os.getenv("MAX_OFERTAS", "300"))
