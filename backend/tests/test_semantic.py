from parser import parse
from semantic import analisar_semantica


def analyze(code):
    ast = parse(code)["ast"]
    return analisar_semantica(ast)


def test_declared_variable_and_builtin_call_are_valid():
    result = analyze('valor = 10\nprint(valor)')
    assert result["sucesso"] is True
    assert result["erros"] == []
    assert result["tabela_simbolos"][0]["nome"] == "valor"


def test_undeclared_identifier_is_reported_with_location():
    result = analyze("total = x + 5")
    error = result["erros"][0]
    assert result["sucesso"] is False
    assert error["regra"] == "IDENTIFICADOR_NAO_DECLARADO"
    assert error["linha"] == 1
    assert error["coluna"] > 0


def test_reassignment_with_another_type_is_allowed_in_python_subset():
    result = analyze('valor = 10\nvalor = "dez"\nprint(valor)')
    assert result["sucesso"] is True
    assert result["tabela_simbolos"][0]["tipo"] == "str"


def test_incompatible_arithmetic_operands_are_reported():
    result = analyze('resultado = 10 + "texto"')
    assert result["sucesso"] is False
    assert any(e["regra"] == "OPERANDOS_INCOMPATIVEIS" for e in result["erros"])


def test_for_target_is_available_inside_loop():
    result = analyze("for item in range(3):\n    print(item)")
    assert result["sucesso"] is True
    assert any(s["nome"] == "item" for s in result["tabela_simbolos"])


def test_break_outside_loop_is_reported():
    result = analyze("break")
    assert result["sucesso"] is False
    assert result["erros"][0]["regra"] == "CONTROLE_DE_LACO_FORA_DE_LACO"


def test_break_inside_loop_is_valid():
    result = analyze("while True:\n    break")
    assert result["sucesso"] is True


def test_incompatible_compound_assignment_is_reported():
    result = analyze('valor = 10\nvalor += "texto"')
    assert result["sucesso"] is False
    assert any(e["regra"] == "ATRIBUICAO_COMPOSTA_INCOMPATIVEL" for e in result["erros"])


def test_return_outside_function_is_reported():
    result = analyze("return 10")
    assert result["sucesso"] is False
    assert result["erros"][0]["regra"] == "RETORNO_FORA_DE_FUNCAO"
