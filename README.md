# Chance no SISU — Modelo, API e Interface

O **Chance no SISU** estima a chance de um estudante ser aprovado na chamada regular do
[Sisu](https://acessounico.mec.gov.br/sisu) em cada curso e instituição, a partir das notas
do Enem. A pessoa informa as cinco notas, escolhe até dez cursos, a modalidade de
concorrência e o recorte de lugar (município, UF, região ou o Brasil inteiro). O sistema
devolve as ofertas da maior para a menor chance. Assim dá para descobrir, por exemplo, que a
Engenharia de Produção de uma boa federal a 100 km de casa está ao alcance, mesmo que a da
capital não esteja.

Este repositório é o MVP da disciplina **Qualidade de Software, Segurança e Sistemas
Inteligentes** (PUC-Rio) e reúne as três partes:

| Parte | Pasta | Conteúdo |
|-------|-------|----------|
| **Modelo de machine learning** | [`notebook/`](notebook/) | Notebook do Colab com todo o processo: carga, análise, pipelines, otimização, avaliação e exportação |
| **API** | [`api/`](api/) | Flask com Swagger, carrega o modelo embarcado e o catálogo do Sisu 2025, e tem o teste PyTest de desempenho do modelo |
| **Interface** | [`front/`](front/) | HTML, CSS e JavaScript |
| **Dados** | [`dados/`](dados/) | Amostra anonimizada usada no treino e o script que a gera a partir dos dados abertos do MEC |

## Notebook

[Abrir o notebook no Google Colab](https://colab.research.google.com/github/ericopuc/chance-no-sisu/blob/main/notebook/chance_no_sisu.ipynb)

Para rodar o notebook localmente, instale as bibliotecas dele (o Colab já tem todas) e abra-o
a partir da raiz do repositório:

```bash
pip install -r notebook/requirements.txt
jupyter notebook notebook/chance_no_sisu.ipynb
```

Sem acesso à URL do GitHub, o notebook lê a mesma amostra de `dados/sisu_inscricoes.csv`.

## Arquitetura

![Arquitetura da aplicação](docs/arquitetura.png)

- O usuário interage só com a **interface**, que chama a **API** por REST (JSON).
- A API é a única que acessa o **SQLite** (catálogo das ofertas do Sisu 2025) e o **modelo**
  (pipeline do scikit-learn exportado pelo notebook).
- O treinamento acontece **fora da execução**: o script de preparação gera a amostra
  anonimizada e o catálogo; o notebook treina e exporta o modelo; o teste PyTest só deixa
  implantar um modelo que atenda aos requisitos de desempenho.

## Funcionalidades

- **Simulação de chances**: para cada oferta dos cursos escolhidos, calcula a nota ponderada
  pelos pesos do curso e estima a probabilidade de aprovação com o modelo.
- **Recorte de lugar**: Brasil inteiro, região, UF ou município.
- **Modalidades**: ampla concorrência e as cotas da Lei nº 12.711/2012 (renda, escola
  pública, pretos ou pardos, indígenas, quilombolas e pessoas com deficiência).
- **Faixas de chance**: alta, média e baixa, com contagem por faixa e filtro na tela.
- **Notas mínimas**: ofertas cujas notas mínimas o candidato não atinge aparecem como
  inelegíveis, com o motivo.
- **Sem chance**: ofertas com corte mais de 150 pontos acima da nota do candidato aparecem
  como "Não há chance" (0%), sem consultar o modelo. Nos dados de treino, só 1 de 8.501
  inscrições nessa situação foi aprovada, e tão longe do corte o modelo extrapola.
- **Privacidade**: as notas informadas não são armazenadas.

---

## O modelo

### Dados

Os dados vêm dos [Dados Abertos do MEC](https://dadosabertos.mec.gov.br/sisu) (inscrições
das chamadas regulares 2019/2 e 2022/1, cerca de 2,9 milhões de linhas) e dos
[relatórios do Sisu](https://www.gov.br/mec/pt-br/sisu/documentos) (nota de corte, vagas e
inscritos por oferta, de 2019 a 2025).

O script [`dados/preparar_dados.py`](dados/preparar_dados.py) junta as bases, remove todos os
dados pessoais e sorteia uma amostra estratificada de **30.000 inscrições**
([`dados/sisu_inscricoes.csv`](dados/sisu_inscricoes.csv)), que o notebook lê pela URL do
GitHub. O mesmo script gera o catálogo de 34.102 ofertas do Sisu 2025 usado pela API.

| Atributo | Descrição |
|----------|-----------|
| `nota_candidato` | Nota do candidato na oferta (média ponderada pelos pesos do curso) |
| `nota_corte_anterior` | Nota de corte da mesma oferta na edição **anterior** |
| `concorrencia_anterior` | Inscritos por vaga na edição anterior |
| `vagas` | Vagas da modalidade |
| `tipo_modalidade` | Ampla concorrência ou Lei de Cotas |
| `grau`, `turno`, `regiao`, `categoria_adm` | Características gerais da oferta |
| `aprovado` | **Classe**: 1 se foi aprovado na chamada regular |

> **Atenção:** a nota de corte da própria edição é consequência do resultado e **não** entra
> no modelo (seria vazamento de alvo). O modelo usa sempre o corte da edição anterior, que é
> o que o candidato conhece na hora da inscrição.

### Segurança e anonimização

- **Minimização e supressão**: nome, CPF, inscrição do Enem, sexo, data de nascimento e
  município do candidato nunca são carregados; das cinco notas fica só a ponderada.
- **Generalização contra reidentificação**: a amostra não identifica curso, instituição nem
  campus. Assim ela não pode ser cruzada com as listas nominais de aprovados que o MEC
  publica.
- **Privacidade desde a concepção**: a API não armazena as notas digitadas.
- **Integridade do modelo**: abrir um arquivo `joblib` executa código, então a API confere o
  hash SHA-256 antes de carregar o modelo.
- **Validação de entrada**: notas de 0 a 1000, de 1 a 10 cursos, modalidades de uma lista
  fechada.

### Requisitos de desempenho

O teste [`api/tests/test_modelo.py`](api/tests/test_modelo.py) carrega o modelo como a API
carrega e mede o desempenho no conjunto de teste exportado pelo notebook. O teste também roda
no build da imagem Docker da API: **um modelo que não atende aos requisitos impede a geração
da imagem**.

| Requisito | Limite | Modelo atual |
|-----------|--------|--------------|
| ROC AUC | ≥ 0,95 | 0,9625 |
| Recall da classe "aprovado" | ≥ 0,70 | 0,7778 |
| Precisão da classe "aprovado" | ≥ 0,50 | 0,5655 |
| F1 da classe "aprovado" | ≥ 0,62 | 0,6549 |
| AUC e F1 acima da regra ingênua | obrigatório | 0,9625 × 0,9498 e 0,6549 × 0,6181 |
| Arquivo adulterado é recusado | obrigatório | hash SHA-256 conferido |

---

## Tecnologias

- **Python 3.12**, **scikit-learn**, **pandas**, **joblib**
- **Flask** + **flask-openapi3** (Swagger), **SQLAlchemy** + **SQLite**, **Pydantic**
- **PyTest**
- **HTML**, **CSS** e **JavaScript** puros
- **Docker** (`python:3.12-slim` e `nginx:1.27-alpine`)
- **Google Colab** (notebook)

## Pré-requisitos

- [Python 3.12](https://www.python.org/downloads/) **ou** [Docker](https://docs.docker.com/get-docker/)
- Um navegador

## Instalação e execução local

**1. Clone o repositório**

```bash
git clone https://github.com/ericopuc/chance-no-sisu.git
cd chance-no-sisu
```

**2. Crie o ambiente virtual da API e instale as dependências**

Windows (PowerShell):

```powershell
cd api
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Linux/macOS:

```bash
cd api
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**3. Rode os testes (modelo, regras e rotas)**

```bash
pytest
```

**4. Suba a API**

```bash
flask run --host 127.0.0.1 --port 5000
```

Na primeira execução o catálogo é copiado para o SQLite. A documentação fica em
`http://127.0.0.1:5000/openapi`.

**5. Abra a interface**

Abra diretamente o [`front/index.html`](front/index.html) ou em outro terminal, na raiz do repositório:

```bash
python -m http.server 5500 -d front
```

Acesse `http://127.0.0.1:5500`.

## Execução com Docker

Tudo de uma vez, com `docker compose up -d --build`. A interface fica em
`http://localhost:8080` e a API em `http://localhost:5000`.

Ou separamente:

```bash
# API: os testes do modelo rodam no build; o volume guarda o banco
docker build -t chance-no-sisu-api ./api
docker run -d --name chance-no-sisu-api -p 5000:5000 -v chance-no-sisu-db:/app/database chance-no-sisu-api

# Interface servida pelo nginx
docker build -t chance-no-sisu-front ./front
docker run -d --name chance-no-sisu-front -p 8080:80 chance-no-sisu-front
```

## Rotas

| Método | Rota | Descrição |
|--------|------|-----------|
| `GET` | `/` | Redireciona para a documentação (`/openapi`) |
| `GET` | `/cursos` | Cursos do catálogo com a quantidade de ofertas |
| `GET` | `/locais` | Regiões, UFs e municípios com ofertas |
| `GET` | `/modalidades` | Modalidades de concorrência atendidas |
| `POST` | `/simulacao` | Chance do candidato nas ofertas dos cursos, modalidade e local informados |

Erros de regra devolvem `{"mensagem": "..."}` (`404` sem ofertas, `503` com o modelo
indisponível). Erros de validação devolvem `422` com `{"mensagem": "Erro de validação dos
dados de entrada", "detalhes": [...]}`.

## Configuração

Variáveis lidas em [`api/config.py`](api/config.py) (exemplo em
[`api/.env.example`](api/.env.example)):

| Variável | Padrão | Descrição |
|----------|--------|-----------|
| `DATABASE_DIR` | `database` | Pasta do banco SQLite |
| `CATALOGO_CAMINHO` | `dados/ofertas_2025.csv` | Catálogo de ofertas carregado no banco |
| `MODELO_CAMINHO` | `ml/modelo_sisu.joblib` | Modelo exportado pelo notebook |
| `MODELO_SHA256` | hash do modelo atual | Hash que o arquivo do modelo precisa ter |
| `CHANCE_ALTA` | `0.7` | Probabilidade mínima da faixa "chance alta" |
| `CHANCE_MEDIA` | `0.25` | Probabilidade mínima da faixa "chance média" (limiar de decisão do modelo) |
| `DIFERENCA_SEM_CHANCE` | `150` | Pontos abaixo do corte a partir dos quais a oferta fica "sem chance" |
| `MAX_OFERTAS` | `300` | Máximo de ofertas devolvidas por simulação |

### Como trocar o modelo

1. Rode o notebook e baixe `modelo_sisu.joblib` e `sisu_teste.csv`.
2. Copie o modelo para `api/ml/` e o conjunto de teste para `api/tests/dados/`.
3. Atualize `MODELO_SHA256` com o hash impresso pelo notebook.
4. Rode `pytest`. Se algum requisito falhar, o modelo não pode ser implantado (e o build da
   imagem Docker falha).

> **Atenção:** o modelo publicado foi treinado com o `scikit-learn` fixado em
> `api/requirements.txt`. Um modelo exportado com outra versão pode não carregar na API;
> nesse caso, rode o notebook com a mesma versão.

### Como regenerar os dados

Baixe os arquivos listados no cabeçalho de [`dados/preparar_dados.py`](dados/preparar_dados.py)
para uma pasta e rode:

```bash
python dados/preparar_dados.py <pasta_com_os_arquivos_do_mec>
```

## Estrutura

```
chance-no-sisu/
├── api/
│   ├── app.py                  # rotas da API
│   ├── catalogo.py             # carga do catálogo de ofertas no SQLite
│   ├── config.py               # variáveis de ambiente
│   ├── logger.py               # configuração dos logs
│   ├── preditor.py             # carga do modelo (com hash) e cálculo das probabilidades
│   ├── simulacao.py            # nota ponderada, notas mínimas, modalidades e faixas
│   ├── dados/ofertas_2025.csv  # catálogo do Sisu 2025
│   ├── ml/modelo_sisu.joblib   # modelo exportado pelo notebook
│   ├── model/                  # modelo de dados (SQLAlchemy)
│   ├── schemas/                # schemas de entrada e saída (Pydantic)
│   ├── tests/                  # teste de desempenho do modelo, regras e rotas
│   ├── Dockerfile
│   ├── .env.example
│   └── requirements.txt
├── front/
│   ├── index.html              # formulário e resultado
│   ├── styles.css              # tema e layout
│   ├── scripts.js              # chamadas à API e renderização
│   └── Dockerfile
├── notebook/
│   ├── chance_no_sisu.ipynb    # relatório do modelo (Colab)
│   └── requirements.txt        # bibliotecas para rodar fora do Colab
├── dados/
│   ├── preparar_dados.py       # junção, anonimização e amostragem dos dados do MEC
│   └── sisu_inscricoes.csv     # amostra anonimizada usada no treino
├── docs/
│   ├── arquitetura.png         # fluxograma da arquitetura
│   └── arquitetura.svg         # fonte editável do fluxograma
└── docker-compose.yml          # sobe API e interface juntas
```

## Créditos dos dados

Dados públicos do **Ministério da Educação**: microdados do Sisu (Portal de Dados Abertos do
MEC) e relatórios de inscrições, notas de corte e vagas ofertadas. As estimativas são do
modelo deste projeto e não têm relação oficial com o MEC.
