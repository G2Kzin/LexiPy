# LexiPy — Etapa 5 (análise léxica, sintática e semântica)

Projeto educacional para demonstrar etapas iniciais de um compilador usando um subconjunto didático de Python.

## Funcionalidades

- Interface web para inserir ou selecionar código de exemplo.
- API FastAPI com análise léxica pelo scanner da Etapa 3.
- Análise sintática por parser recursivo descendente.
- Análise semântica didática sobre a AST, com tabela de símbolos e diagnósticos localizados.
- Detecção de identificadores usados antes da atribuição, combinações aritméticas incompatíveis e comandos break/continue/return fora de contexto.
- Construção de AST em estrutura JSON e visualização gráfica em árvore.
- Geração didática de código intermediário de três endereços a partir da AST.
- Diagnósticos léxicos e sintáticos com linha, coluna e indicação visual do trecho.
- Botão para explicar cada linha da tabela de tokens com modelo Llama via Ollama.
- Diagnósticos sintáticos com linha e coluna.
- Separação entre erros léxicos e sintáticos.
- Execução local com Docker Compose e testes automatizados com pytest.

## Escopo sintático

A gramática é parcial e está documentada em `docs/gramatica-sintatica.md`. Inclui atribuições simples e compostas, expressões com precedência de operadores, chamadas de função, listas, indexação, acesso a atributo, comandos `if/else`, `while`, `for/in`, `return`, `pass`, `break` e `continue`. Não é um parser completo de Python. Funções/classes, importações, exceções, compreensão de listas, tuplas e outras construções permanecem fora do escopo.

O scanner da Etapa 3 continua responsável pelos tokens apresentados ao usuário. Como ele não emite tokens estruturais de quebra de linha e indentação, o parser recebe o texto-fonte e usa internamente o `tokenize` da biblioteca padrão para obter esses limites. O parser só é executado quando não há erros léxicos. A AST é serializável em JSON e também exibida como árvore gráfica. Após uma análise sintática válida, o sistema gera uma representação didática de código intermediário de três endereços. Essa representação não é código de máquina e não é executada. A análise semântica é limitada e está documentada em `docs/analise-semantica-etapa5.md`; ela não equivale a uma implementação completa da semântica de Python.

## Estrutura

- `backend/scanner.py`: análise léxica da Etapa 3.
- `backend/parser.py`: parser e construção da AST.
- `backend/main.py`: endpoints e integração das fases, incluindo explicação de linhas por IA.
- `backend/intermediate.py`: gerador didático de código intermediário.
- `backend/semantic.py`: analisador semântico e tabela de símbolos.
- `backend/tests/test_semantic.py`: testes unitários da análise semântica.
- `docs/analise-semantica-etapa5.md`: escopo, estratégia, contrato e limitações da análise semântica.
- `frontend/index.html`: interface responsiva, AST gráfica/JSON, diagnósticos e explicações por linha.
- `backend/tests/test_parser.py`: testes unitários do parser.
- `backend/tests/test_api.py`: testes de integração da API.
- `frontend/index.html`: interface para tokens, erros sintáticos e AST.
- `docker-compose.yml`: orquestração da aplicação.
- `docs/gramatica-sintatica.md`: gramática, precedência e limitações.
- `docs/materiais-metodos-etapa4.md`: procedimento, fluxo e critérios de avaliação.
- `docs/escopo-lexico.md`: escopo do scanner.

## Executar

Na raiz do repositório:

```bash
docker compose up --build -d
docker compose exec backend pytest -v
docker compose ps
```

Interface: http://localhost:8080  
Documentação da API: http://localhost:8000/docs

### Assistente Llama (opcional)

A explicação de linhas utiliza Ollama executado no computador host. Instale o Ollama, inicie o serviço e baixe um modelo compatível:

```bash
ollama pull llama3.2
```

O Docker Compose configura o backend para acessar `host.docker.internal:11434` e usa `llama3.2` por padrão. Para trocar o modelo, ajuste `OLLAMA_MODEL` no `docker-compose.yml`. Se o Ollama ou o modelo não estiver disponível, a análise léxica/sintática continua funcionando; apenas a explicação por IA ficará indisponível.

Na tabela de tokens, clique em **Explicar linha** para consultar a IA. O endpoint `POST /api/explicar-linha` recebe `codigo` e `linha`.

## Contrato da API

`POST /api/analisar` recebe, por exemplo, `{"codigo":"x = 10\\nprint(x)"}`. A resposta mantém os campos da análise léxica (`sucesso`, `tokens`, `erros`) e acrescenta:

- `sintaxe_sucesso`: `true`, `false` ou `null` quando a análise sintática não é executada por erro léxico.
- `ast`: árvore sintática quando a análise é válida; caso contrário, `null`.
- `erros_sintaticos`: lista de diagnósticos com tipo, mensagem, linha e coluna.
- `semantica_sucesso`: `true`/`false` quando executada ou `null` quando ignorada.
- `tabela_simbolos`: símbolos registrados (nome, tipo inferido, escopo, posição, inicialização e uso).
- `erros_semanticos`: diagnósticos com tipo, linha, coluna, regra e mensagem.
- `status`: `success`, `lexical_errors`, `syntax_errors` ou `semantic_errors`.

Código vazio é rejeitado com HTTP 422. Erros sintáticos são retornados como resultado da análise (HTTP 200), separados dos erros léxicos.

## Testes e validação

A integração contínua do GitHub Actions executa os testes Python e uma validação Docker Compose. Na execução de validação registrada para a Etapa 4, os dois jobs concluíram com sucesso: testes Python e validação Docker. O job Docker validou a configuração, construiu e iniciou os serviços, aguardou o healthcheck, testou a página e o endpoint integrado por HTTP e executou novamente os testes dentro do container.

Execução validada: [GitHub Actions — Testes do LexiPy](https://github.com/G2Kzin/LexiPy/actions/runs/43974916553).

Para repetir localmente, execute os comandos da seção anterior. A verificação automatizada da interface foi feita por requisições HTTP; não se afirma que houve teste manual em navegador.
