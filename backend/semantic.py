"""Análise semântica didática para o subconjunto Python do LexiPy.

Escopo: resolução de nomes (uso antes de atribuição), inicialização simples,
operadores unários/binários incompatíveis, atribuição composta a nome ausente e
comandos break/continue/return fora de contexto. Python é dinamicamente tipado:
reatribuição com tipo diferente é permitida e não é tratada como erro.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any


BUILTINS = {
    "print": "função", "len": "função", "range": "função",
    "input": "função", "int": "função", "float": "função",
    "str": "função", "bool": "função", "abs": "função",
    "min": "função", "max": "função", "sum": "função",
    "round": "função", "type": "função",
}
NUMERIC = {"int", "float", "bool"}


@dataclass
class Symbol:
    nome: str
    tipo: str
    escopo: str
    linha: int
    coluna: int
    inicializado: bool = True
    usado: bool = False


class AnalisadorSemantico:
    def __init__(self) -> None:
        self.simbolos: dict[str, Symbol] = {}
        self.erros: list[dict[str, Any]] = []
        self.loop_depth = 0

    def erro(self, node: dict[str, Any], regra: str, mensagem: str) -> None:
        self.erros.append({
            "tipo": "ERRO_SEMANTICO",
            "linha": node.get("linha", 1),
            "coluna": node.get("coluna", 1),
            "regra": regra,
            "mensagem": mensagem,
        })

    def resolver(self, nome: str, node: dict[str, Any], *, uso: bool = True) -> Symbol | None:
        symbol = self.simbolos.get(nome)
        if symbol is None and nome not in BUILTINS:
            if uso:
                self.erro(
                    node, "IDENTIFICADOR_NAO_DECLARADO",
                    f"O identificador '{nome}' foi usado antes de receber uma atribuição. "
                    "Atribua um valor à variável antes de utilizá-la."
                )
            return None
        if symbol and uso:
            symbol.usado = True
        return symbol

    def expressao(self, node: dict[str, Any] | None) -> str:
        if node is None:
            return "None"
        tipo = node.get("tipo")
        if tipo == "Numero":
            valor = node.get("valor", "")
            return "float" if any(c in str(valor) for c in ".eE") else "int"
        if tipo == "Texto":
            return "str"
        if tipo == "Literal":
            return {"True": "bool", "False": "bool", "None": "None"}.get(node.get("valor"), "unknown")
        if tipo == "Identificador":
            symbol = self.resolver(node.get("nome", ""), node)
            return symbol.tipo if symbol else ("função" if node.get("nome") in BUILTINS else "unknown")
        if tipo == "Lista":
            for item in node.get("itens", []):
                self.expressao(item)
            return "list"
        if tipo == "Unaria":
            operand = self.expressao(node.get("operando"))
            op = node.get("operador")
            if op == "not":
                return "bool"
            if operand not in NUMERIC and operand != "unknown":
                self.erro(
                    node, "OPERANDO_UNARIO_INCOMPATIVEL",
                    f"O operador '{op}' exige um valor numérico, mas recebeu '{operand}'."
                )
            return operand
        if tipo == "Binaria":
            left = self.expressao(node.get("esquerda"))
            right = self.expressao(node.get("direita"))
            op = node.get("operador")
            numeric = left in NUMERIC and right in NUMERIC
            if op in {"SOMA", "SUBTRACAO", "MULTIPLICACAO", "DIVISAO",
                      "DIVISAO_INTEIRA", "RESTO", "POTENCIA"}:
                if op == "SOMA" and left == right and left in {"str", "list"}:
                    return left
                if not numeric and "unknown" not in (left, right):
                    self.erro(
                        node, "OPERANDOS_INCOMPATIVEIS",
                        f"O operador '{op}' não pode ser aplicado aos tipos '{left}' e '{right}'. "
                        "Use operandos compatíveis."
                    )
                    return "unknown"
                return "float" if "float" in (left, right) or op == "DIVISAO" else "int"
            if op in {"MENOR", "MENOR_IGUAL", "MAIOR", "MAIOR_IGUAL"}:
                comparable = numeric or (left == right and left in {"str", "unknown"})
                if not comparable and "unknown" not in (left, right):
                    self.erro(
                        node, "COMPARACAO_INCOMPATIVEL",
                        f"Não é possível comparar os tipos '{left}' e '{right}' com '{op}'."
                    )
                return "bool"
            if op in {"IGUAL", "DIFERENTE", "EM", "IDENTIDADE"}:
                return "bool"
            if op in {"OU", "E"}:
                return left if left == right else "unknown"
            return "unknown"
        if tipo == "Chamada":
            func = node.get("funcao", {})
            if func.get("tipo") == "Identificador":
                nome = func.get("nome", "")
                # Chamadas externas não são resolvidas pelo subconjunto; built-ins conhecidos
                # recebem inferência didática de retorno.
                if nome not in BUILTINS:
                    pass
                retorno = {
                    "print": "None", "len": "int", "range": "list",
                    "input": "str", "int": "int", "float": "float",
                    "str": "str", "bool": "bool", "abs": "unknown",
                    "min": "unknown", "max": "unknown", "sum": "unknown",
                    "round": "unknown", "type": "str",
                }.get(nome, "unknown")
            else:
                self.expressao(func)
                retorno = "unknown"
            for arg in node.get("argumentos", []):
                self.expressao(arg)
            return retorno
        if tipo == "Indice":
            objeto = self.expressao(node.get("objeto"))
            indice = self.expressao(node.get("indice"))
            if indice not in {"int", "unknown"}:
                self.erro(
                    node, "INDICE_INCOMPATIVEL",
                    f"O índice deve ser inteiro, mas foi encontrado '{indice}'."
                )
            return "str" if objeto == "str" else "unknown"
        if tipo == "Atributo":
            self.expressao(node.get("objeto"))
            return "unknown"
        return "unknown"

    def bloco(self, nodes: list[dict[str, Any]]) -> None:
        for node in nodes:
            tipo = node.get("tipo")
            if tipo == "Atribuicao":
                nome = node.get("alvo", "")
                operador = node.get("operador", "=")
                if operador != "=":
                    symbol = self.resolver(nome, node)
                    if symbol is None:
                        continue
                tipo_valor = self.expressao(node.get("valor"))
                if operador == "=":
                    atual = self.simbolos.get(nome)
                    if atual is None:
                        self.simbolos[nome] = Symbol(
                            nome=nome, tipo=tipo_valor, escopo="global",
                            linha=node.get("linha", 1), coluna=node.get("coluna", 1)
                        )
                    else:
                        # Em Python, reatribuir com outro tipo é permitido.
                        atual.tipo = tipo_valor
                        atual.inicializado = True
                elif nome in self.simbolos:
                    tipo_atual = self.simbolos[nome].tipo
                    if operador == "+=" and tipo_atual != tipo_valor and "unknown" not in (tipo_atual, tipo_valor):
                        self.erro(
                            node, "ATRIBUICAO_COMPOSTA_INCOMPATIVEL",
                            f"O operador '+=' não é compatível com os tipos '{tipo_atual}' e '{tipo_valor}'."
                        )
                    elif operador in {"-=", "*=", "/=", "//=", "%=", "**="} and (
                        tipo_atual not in NUMERIC or tipo_valor not in NUMERIC
                    ):
                        self.erro(
                            node, "ATRIBUICAO_COMPOSTA_INCOMPATIVEL",
                            f"O operador '{operador}' exige operandos numéricos; foram encontrados '{tipo_atual}' e '{tipo_valor}'."
                        )
            elif tipo == "Expressao":
                self.expressao(node.get("expressao"))
            elif tipo == "Condicional":
                self.expressao(node.get("condicao"))
                self.bloco(node.get("corpo", []))
                self.bloco(node.get("alternativa", []))
            elif tipo == "Enquanto":
                self.expressao(node.get("condicao"))
                self.loop_depth += 1
                self.bloco(node.get("corpo", []))
                self.loop_depth -= 1
            elif tipo == "ParaCada":
                self.expressao(node.get("iteravel"))
                alvo = node.get("alvo", "")
                self.simbolos[alvo] = Symbol(
                    nome=alvo, tipo="unknown", escopo="global",
                    linha=node.get("alvo_linha", node.get("linha", 1)),
                    coluna=node.get("alvo_coluna", node.get("coluna", 1))
                )
                self.loop_depth += 1
                self.bloco(node.get("corpo", []))
                self.loop_depth -= 1
            elif tipo in {"Break", "Continue"}:
                if self.loop_depth == 0:
                    self.erro(
                        node, "CONTROLE_DE_LACO_FORA_DE_LACO",
                        f"O comando '{tipo.lower()}' só pode ser usado dentro de um laço."
                    )
            elif tipo == "Retorno":
                self.erro(
                    node, "RETORNO_FORA_DE_FUNCAO",
                    "O comando 'return' não pode ser usado fora de uma função. "
                    "Declarações de função ainda não fazem parte do subconjunto suportado."
                )
                self.expressao(node.get("valor"))
            # Pass não exige verificação semântica.

    def analisar(self, ast: dict[str, Any]) -> dict[str, Any]:
        self.bloco(ast.get("corpo", []))
        tabela = [asdict(symbol) for symbol in self.simbolos.values()]
        return {
            "sucesso": len(self.erros) == 0,
            "tabela_simbolos": tabela,
            "erros": self.erros,
        }


def analisar_semantica(ast: dict[str, Any]) -> dict[str, Any]:
    """Executa a análise semântica sobre uma AST válida."""
    return AnalisadorSemantico().analisar(ast)
