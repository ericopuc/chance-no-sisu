import os
import tempfile

import pytest

# banco em uma pasta temporária, para os testes não usarem o banco de desenvolvimento;
# precisa ser definido antes de importar a aplicação (o config.py lê na importação)
os.environ["DATABASE_DIR"] = tempfile.mkdtemp(prefix="chance-no-sisu-")


@pytest.fixture(scope="session")
def client():
    """ Cliente de teste da API, com o catálogo carregado em um banco temporário. """
    from app import app
    app.config["TESTING"] = True
    with app.test_client() as cliente:
        yield cliente
