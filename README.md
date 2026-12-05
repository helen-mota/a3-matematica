# FinTech Analytics — EQ07

Projeto de Matemática Computacional Aplicada (A3), com análise das quatro etapas em Python e Pandas. A equipe usa a semente **4050472170**, a constante de auditoria **0x0A** e o byte de referência **0xEA** (ambos têm nibble inferior `0xA`). Integrantes: Helen Mota Magalhães, Heverton Nunes Alves, Hiago Silva Matos e Icaro Carlos Silva Santos.

## Como executar

1. O gerador oficial fornecido pelo professor está em `gerador_fintech.ipynb` e também foi extraído sem alterações para `gerador_fintech.py`. Os dados da EQ07 já foram gerados com a semente `4050472170`. Para regenerá-los, dentro de `dados/`, execute `../.venv/bin/python ../gerador_fintech.py EQ07`.
2. Os três arquivos gerados estão em `dados/`: `contas_clientes.csv`, `dispositivos_autenticados.csv` e `transacoes_financeiras.csv`. A constante exibida pelo gerador foi `0x0A`.
3. Crie o ambiente e instale as dependências:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   jupyter lab
   ```

4. Abra `projeto_a3_fintech.ipynb`, execute as células em ordem; as contas investigadas `CTA_1000` a `CTA_1009` já estão configuradas conforme o gerador. Salve o notebook com as saídas após a execução.
5. Rode `pytest -q` para verificar os exemplos sintéticos. Eles não são os dados oficiais.

O guia exige que código, CSVs oficiais e notebook executável sejam comitados no GitHub até a apresentação. O gerador, os dados oficiais e o notebook executado estão disponíveis neste diretório.

## Decisões e orientações confirmadas pelo professor

- O cadastro não tem coluna de status no esquema do guia; todas as contas presentes são consideradas homologadas e ativas. IDs são tratados como texto para preservar zeros à esquerda.
- O join estrito usa a origem; a busca por transações irregulares verifica origem **ou** destino. Portanto, suas contagens podem divergir.
- A etapa estatística usa transações com origem cadastrada, pois os atributos necessários pertencem ao remetente. Os 96 perfis teóricos usam os domínios definidos pelo gerador: quatro tipos, quatro regiões, três faixas e duas condições de limite, inclusive combinações ausentes na amostra. Embora o guia descreva outros domínios, o professor confirmou o uso das categorias dos dados gerados.
- O professor dispensou `codd_retro_idx`; calculamos a distorção absoluta entre média e mediana e as estatísticas solicitadas.
- O professor dispensou a nomenclatura `fechamento_tc` e recomendou identificar ciclos pela diagonal de `M_assim³`, após remover laços e pares recíprocos. Como remover pares pode ocultar ciclos que usem uma aresta recíproca, também analisamos a matriz completa sem laços. A detecção usa multiplicação matricial; os ciclos são listados com operações vetorizadas, sem três laços aninhados.
- A verificação separada de destinos encontrou zero transações com destino fora do cadastro.
- A região com maior diferença absoluta entre média e mediana é um indício de assimetria, não prova de que outliers inflacionaram a média: compare também a direção da diferença e os valores máximos. A análise por canal complementa a análise obrigatória por região; sua diferença percentual é `(média / mediana − 1) × 100` e fica indefinida quando a mediana é zero.

## Roteiro de estudo para a apresentação

1. **Semente e dados:** explique que a soma dos RAs define uma entrada reproduzível do gerador. Mostre os CSVs e a constante impressa; os números encontrados são específicos da EQ07.
2. **Bits:** `0x0F` equivale a `00001111`; AND zera o nibble superior. XOR retorna `0` quando os bits de segurança coincidem e marca com `1` cada diferença. A base de referência `0x0A` é `1010` em quatro bits; a conformidade é relativa a esse padrão, conforme o guia.
3. **Conjuntos e joins:** diferencie os aparelhos com mais de uma conta no cadastro dos vínculos entre dispositivo e contas de origem em transações; estes últimos não são logs de autenticação. No cadastro, o inner join retém remetentes presentes; o left join mantém também os ausentes. A diferença simétrica reúne clientes que não enviaram e remetentes não cadastrados, sem duplicar eventos.
4. **Probabilidade e estatística:** mostre como os domínios do gerador geram 96 combinações e que uma lacuna tem frequência zero. Cada linha da tabela condicional divide os alertas pelo total do perfil observado. Compare média e mediana, direção da diferença e máximo antes de falar em inflação por valores extremos.
5. **Grafos:** mostre como linhas e colunas da matriz representam origem e destino. A diagonal identifica autotransferências, posições espelhadas identificam reciprocidade e três arestas dirigidas fechadas identificam triangulação. Explique as cores e apresente os vértices encontrados.

O código principal está em `fintech.py`, com comentários junto às operações; o notebook organiza a execução e explica cada etapa. Para a defesa, execute-o com os dados reais e estude os resultados produzidos para a equipe.

## Divergências entre guia e gerador

O gerador oficial usa `dispositivos_autenticados.csv`, `id_device`, `limite_operacional`, `alerta_fraude` e outros nomes diferentes do guia; a função de carregamento traduz esses nomes internamente sem modificar os CSVs. Ele não fornece nome de titular ou identificador de sessão. Sua tabela de dispositivos tem uma linha por dispositivo, cada qual com uma única conta associada: a busca exigida pelo item 1.2 retorna zero aparelhos compartilhados nessa tabela. A análise das transações associa cada aparelho às contas que originaram transferências com ele. Os 95 aparelhos aparecem associados a múltiplas origens, um indício operacional que não comprova logins nem fraude. Como o gerador atribui dispositivos aleatoriamente às transações, o resultado também reflete essa forma de geração e deve ser interpretado com cautela.

Resultados obtidos com o gerador fornecido: 12 registros íntegros e 83 violados; nenhum aparelho compartilhado no cadastro e 95 com múltiplas origens em transações; 1.456 transações com origem cadastrada e 44 sem cadastro; 44 transações irregulares somando R$ 288.208,96; 20 lacunas nos 96 perfis definidos pelo gerador. A região Sul tem a maior diferença absoluta entre média e mediana. Por canal, PIX apresenta a maior distorção absoluta (R$ 9.096,54; média R$ 9.462,77 e mediana R$ 366,23), com diferença relativa de 2.483,83%. No grafo: autotransferência em CTA_1004; pares recíprocos CTA_1000/CTA_1001 e CTA_1002/CTA_1003; ciclo CTA_1005 → CTA_1006 → CTA_1007 → CTA_1005. Confira as tabelas completas no notebook.
