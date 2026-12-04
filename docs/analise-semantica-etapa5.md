# Etapa 5 — Análise semântica do LexiPy

## 1. Objetivo e integração

A análise semântica é executada depois das análises léxica e sintática. O backend só chama o analisador semântico quando o scanner não encontra erros e o parser constrói uma AST válida. A AST é percorrida sem executar o programa-fonte.

Fluxo: código-fonte → scanner → parser/AST → analisador semântico/tabela de símbolos → código intermediário.

## 2. Escopo implementado

O LexiPy trabalha com um subconjunto didático de Python. Como Python é dinamicamente tipado, o sistema não proíbe reatribuições com tipos diferentes: isso é comportamento válido da linguagem.

Regras implementadas:
- identificação de variável usada antes de receber atribuição;
- registro de variáveis atribuídas em uma tabela de símbolos;
- inferência didática de tipos básicos a partir de literais e expressões (int, float, str, bool, list, None e unknown);
- detecção de combinações incompatíveis em operações aritméticas, atribuições compostas e alguns operadores unários;
- verificação de índice inteiro em expressões de indexação;
- verificação de break e continue fora de laços;
- diagnóstico de return fora de função, pois declarações de função não pertencem à gramática implementada;
- identificação do alvo de for como variável disponível no corpo do laço.

Não implementado:
- declaração explícita de variáveis e redeclaração, porque a atribuição cria nomes e Python permite reatribuição;
- verificação estática completa de tipos, conversões e sobrecarga;
- validação de atributos de objetos e resolução geral de chamadas de funções externas;
- análise de fluxo de controle para variáveis possivelmente não inicializadas em todos os caminhos;
- escopos de funções/classes, closures, módulos e regras avançadas de Python;
- inferência precisa de tipo de retorno de funções e bibliotecas externas.

A lista acima delimita o que os diagnósticos significam. Um resultado sem erros não certifica que o programa seja válido em todo Python.

## 3. Estratégia e tabela de símbolos

A estratégia é percorrimento da AST (tree walk), em uma passada. A implementação usa um dicionário indexado pelo nome do identificador, adequado ao escopo global simplificado. Cada símbolo armazena:
- nome: identificador;
- tipo: tipo inferido didaticamente;
- escopo: global no subconjunto atual;
- linha e coluna: posição da declaração/atribuição ou do alvo do laço;
- inicializado: se recebeu valor;
- usado: se foi referenciado.

Em Python, a mesma variável pode receber valores de tipos diferentes. Por isso, uma atribuição posterior atualiza o tipo inferido e não é classificada como redeclaração.

## 4. Diagnósticos

Cada erro semântico contém tipo, linha, coluna, regra e mensagem. Exemplos de regras:
- IDENTIFICADOR_NAO_DECLARADO;
- OPERANDOS_INCOMPATIVEIS;
- ATRIBUICAO_COMPOSTA_INCOMPATIVEL;
- OPERANDO_UNARIO_INCOMPATIVEL;
- INDICE_INCOMPATIVEL;
- CONTROLE_DE_LACO_FORA_DE_LACO;
- RETORNO_FORA_DE_FUNCAO.

Os diagnósticos são apresentados separadamente dos erros léxicos e sintáticos. Erros léxicos ou sintáticos impedem a análise semântica, pois não há AST confiável para percorrer.

## 5. Contrato da API

O endpoint continua sendo POST /api/analisar, recebendo {"codigo":"..."}. Os campos das etapas anteriores são preservados e foram acrescentados:
- semantica_sucesso: booleano quando a análise semântica foi executada; null quando foi ignorada por erro léxico/sintático;
- tabela_simbolos: lista de símbolos;
- erros_semanticos: lista de diagnósticos.

O status pode ser success, lexical_errors, syntax_errors ou semantic_errors. A análise semântica não executa código.

## 6. Testes

Os testes unitários cobrem identificador declarado/não declarado, reatribuição dinâmica, operandos aritméticos incompatíveis, variável de iteração e comandos de controle de laço dentro/fora de laços. Os testes de API verificam tabela de símbolos, erros semânticos e a decisão de não executar a etapa semântica após erros léxicos ou sintáticos.

Comandos de validação local:
~~~powershell
docker compose up -d --build
docker compose exec backend python -m pytest -v
~~~

O resultado deve ser registrado após execução no ambiente local. A criação dos testes no repositório não substitui a execução e a captura do resultado.

## 7. Limitações e trabalho futuro

O analisador é educacional e intencionalmente limitado. Em especial, a análise de fluxo não acompanha caminhos alternativos de condicionais e laços; assim, uma atribuição feita em um ramo pode aparecer na tabela após o percurso desse ramo. Também não se resolve o ambiente de nomes de bibliotecas nem a semântica completa de Python. A próxima evolução pode incluir escopos aninhados, análise de fluxo e anotações visuais entre nós da AST e símbolos.
