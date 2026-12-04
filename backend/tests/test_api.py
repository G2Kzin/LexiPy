from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_valid_code_returns_tokens_and_ast():
    response = client.post("/api/analisar", json={"codigo": "x = 10\nprint(x)"})
    assert response.status_code == 200
    data = response.json()
    assert data["sucesso"] is True
    assert data["sintaxe_sucesso"] is True
    assert data["ast"]["tipo"] == "Programa"
    assert data["codigo_intermediario"] is not None
    assert "t1 = call print(x)" in data["codigo_intermediario"]
    assert data["status"] == "success"


def test_syntax_error_is_distinguished_from_lexical_error():
    response = client.post("/api/analisar", json={"codigo": "x = 1 +"})
    assert response.status_code == 200
    data = response.json()
    assert data["sucesso"] is True
    assert data["sintaxe_sucesso"] is False
    assert data["erros_sintaticos"][0]["tipo"] == "ERRO_SINTATICO"
    assert data["status"] == "syntax_errors"


def test_lexical_error_prevents_syntax_analysis():
    response = client.post("/api/analisar", json={"codigo": "x = @"})
    data = response.json()
    assert data["sucesso"] is False
    assert data["sintaxe_sucesso"] is None
    assert data["status"] == "lexical_errors"

def test_empty_code_is_rejected():
    response = client.post("/api/analisar", json={"codigo": "   \n "})
    assert response.status_code == 422


def test_missing_field_is_rejected():
    response = client.post("/api/analisar", json={})
    assert response.status_code == 422


def test_token_positions_are_present():
    response = client.post("/api/analisar", json={"codigo": "\n  valor = 3"})
    token = next(t for t in response.json()["tokens"] if t["lexema"] == "valor")
    assert token["linha"] == 2
    assert token["coluna"] == 3


def test_valid_program_returns_symbol_table():
    response = client.post("/api/analisar", json={"codigo": "valor = 10\\nprint(valor)"})
    data = response.json()
    assert response.status_code == 200
    assert data["semantica_sucesso"] is True
    assert data["tabela_simbolos"][0]["nome"] == "valor"
    assert data["erros_semanticos"] == []


def test_semantic_error_is_distinguished():
    response = client.post("/api/analisar", json={"codigo": "total = ausente + 5"})
    data = response.json()
    assert response.status_code == 200
    assert data["sintaxe_sucesso"] is True
    assert data["semantica_sucesso"] is False
    assert data["erros_semanticos"][0]["regra"] == "IDENTIFICADOR_NAO_DECLARADO"
    assert data["status"] == "semantic_errors"


def test_lexical_error_skips_semantic_analysis():
    response = client.post("/api/analisar", json={"codigo": "valor = @"})
    data = response.json()
    assert data["semantica_sucesso"] is None
    assert data["tabela_simbolos"] == []
    assert data["erros_semanticos"] == []


def test_syntax_error_skips_semantic_analysis():
    response = client.post("/api/analisar", json={"codigo": "valor = 1 +"})
    data = response.json()
    assert data["sintaxe_sucesso"] is False
    assert data["semantica_sucesso"] is None
    assert data["tabela_simbolos"] == []
