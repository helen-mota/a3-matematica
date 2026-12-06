# Projeto A3 — FinTech Analytics | Equipe 07

Este trabalho foi desenvolvido para a disciplina de Matemática Computacional Aplicada. A proposta é usar Python para analisar dados de uma empresa financeira fictícia e encontrar situações que merecem investigação, como contas fora do cadastro, aparelhos ligados a várias contas e transferências em ciclo.

Os dados foram criados com o gerador disponibilizado pelo professor. Cada equipe tem uma semente própria, por isso os resultados deste projeto são os da **EQ07**.

**Integrantes:** Helen Mota Magalhães, Heverton Nunes Alves, Hiago Silva Matos e Icaro Carlos Silva Santos.

- **Semente da equipe:** `4050472170`
- **Configuração de referência:** `0xEA` (byte completo) e `0x0A` (quatro bits finais)
- **Tecnologias:** Python, Pandas, NumPy, NetworkX, Matplotlib e Jupyter Notebook

## Arquivos do projeto

| Arquivo ou pasta | Para que serve |
| --- | --- |
| `projeto_a3_fintech.ipynb` | Notebook com as explicações, os cálculos, as tabelas e o grafo. É o melhor lugar para começar. |
| `fintech.py` | Funções usadas pelo notebook, com comentários sobre as operações. |
| `dados/` | Os três arquivos CSV gerados para a equipe. |
| `gerador_fintech.ipynb` | Gerador original fornecido pelo professor. |
| `gerador_fintech.py` | Código do gerador extraído do notebook para facilitar a execução pelo terminal. |
| `testes/` | Exemplos pequenos usados para conferir partes importantes do código. |
| `requirements.txt` | Lista das bibliotecas necessárias. |

Os CSVs são `contas_clientes.csv`, com as contas cadastradas; `dispositivos_autenticados.csv`, com os aparelhos e seus dados de segurança; e `transacoes_financeiras.csv`, com as transferências.

## Como executar

Os dados da equipe já estão na pasta `dados/`. Para executar o trabalho no próprio computador, abra um terminal na pasta do projeto e siga os passos abaixo.

**1. Crie e ative um ambiente virtual**

No macOS ou Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

No Windows, usando PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

**2. Instale as bibliotecas e abra o Jupyter**

```bash
python -m pip install -r requirements.txt
jupyter lab
```

**3. Execute o notebook**

No Jupyter, abra `projeto_a3_fintech.ipynb` e execute as células em ordem, de cima para baixo. Os resultados aparecem abaixo de cada célula. O notebook já tem as contas investigadas configuradas de acordo com o gerador.

**4. Execute os testes, se quiser conferir o código**

Com o ambiente virtual ativado e no diretório do projeto:

```bash
python -m pytest -q
```

Os testes usam exemplos pequenos, criados para verificar os cálculos. Os resultados do trabalho vêm dos CSVs oficiais da equipe.

### Como gerar os CSVs novamente

Não é necessário gerar os arquivos para executar o projeto, pois eles já estão em `dados/`. Se precisar recriá-los, com o ambiente virtual ativado, entre nessa pasta e execute o gerador usando `EQ07`:

```bash
cd dados
python ../gerador_fintech.py EQ07
```

O gerador grava os CSVs na pasta em que o comando é executado e pode substituir arquivos com os mesmos nomes. Ao terminar, confira se a semente exibida é `4050472170` e se a configuração de quatro bits é `0x0A`. Para voltar à pasta do projeto, use `cd ..`.

## Como o trabalho foi dividido

### Etapa 1: Auditoria de Baixo Nível e Conjuntos (Álgebra Booleana)

Cada registro de segurança tem um valor hexadecimal. Usamos a máscara `0x0F` para ficar com os quatro bits finais e comparamos esse resultado com `0x0A` usando XOR. Quando o resultado é zero, os quatro bits coincidem com o padrão; quando é maior que zero, existe alguma diferença.

Também verificamos se um aparelho está ligado a mais de uma conta. O professor orientou a fazer essa verificação de duas formas:

- **No cadastro de dispositivos:** observar as contas associadas a cada aparelho no arquivo de dispositivos.
- **Nas transações:** agrupar as contas de origem que aparecem usando cada aparelho nas transferências.

A segunda análise mostra uma associação nas transações. Ela não é um registro de login e não prova fraude. Como o próprio gerador distribui os aparelhos aleatoriamente entre as transações, esse resultado precisa ser interpretado com cuidado.

### Etapa 2: Integridade Cadastral e Álgebra Relacional (Joins)

Comparamos as transações com o cadastro das contas de origem:

- O **inner join** mantém apenas as transações cujas contas de origem aparecem no cadastro.
- O **left join** mantém todas as transações e deixa os dados cadastrais vazios quando a origem não é encontrada.

Depois, verificamos se a origem **ou o destino** está fora do cadastro e calculamos a quantidade e o valor total das transações irregulares. Na base da EQ07, nenhum destino está fora do cadastro; as contas não cadastradas aparecem na origem.

Usamos conjuntos para comparar as contas cadastradas (`KA`) com as contas que enviaram transações (`KB`). Assim, conseguimos identificar contas cadastradas que não enviaram transferências e contas que enviaram sem estar no cadastro. Também conferimos a igualdade da diferença simétrica pedida no guia.

### Etapa 3: Espaço Combinatório, Probabilidade Condicional e Estatística

Usamos as transações que têm origem cadastrada, conforme confirmado pelo professor. Para cada uma delas, verificamos se o valor ultrapassa o limite da conta de origem.

Combinamos tipo de conta, região, faixa horária e condição de estar ou não acima do limite. O professor confirmou que devemos usar as categorias do gerador: **4 × 4 × 3 × 2 = 96 perfis possíveis**. Alguns desses perfis podem não aparecer nos dados; chamamos esses casos de lacunas.

Em seguida, calculamos a chance de alerta para cada combinação de faixa horária e tipo de conta. Também comparamos média, mediana, desvio padrão e maior valor por região. A diferença absoluta entre média e mediana ajuda a observar a influência de valores muito diferentes do restante, mas deve ser analisada junto com os outros números.

Como complemento, repetimos a análise por canal, como PIX, TED e Boleto. Nessa tabela, incluímos a diferença percentual `(média / mediana − 1) × 100`. Quando a mediana é zero, essa porcentagem não pode ser calculada e fica sem valor.

O professor informou que podemos desconsiderar o nome `codd_retro_idx` e focar nas estatísticas e na diferença absoluta entre média e mediana.

### Etapa 4: Relações Binárias e Rastreamento em Grafos Direcionados

O gerador define dez contas para investigação, de `CTA_1000` até `CTA_1009`. Montamos uma matriz em que as linhas representam as contas de origem e as colunas representam os destinos. O valor `1` indica que houve ao menos uma transferência entre as duas contas.

Com essa matriz, procuramos:

- Transferências de uma conta para ela mesma, olhando a diagonal.
- Pares de contas que transferiram nos dois sentidos.
- Ciclos de três contas, como `A → B → C → A`.

Para encontrar os ciclos, seguimos a orientação do professor: retiramos os laços e os pares com transferências nos dois sentidos e calculamos `M_assim @ M_assim @ M_assim`. Um valor maior que zero na diagonal aponta uma conta que participa de um ciclo de três passos.

Também verificamos a matriz sem laços **antes** de retirar os pares com transferências nos dois sentidos. Essa conferência é útil porque retirar essas arestas poderia esconder um ciclo em outros dados. O grafo do notebook destaca os pares e os ciclos com cores diferentes.

## Principais resultados da EQ07

| Análise | Resultado |
| --- | --- |
| Registros de segurança | 12 íntegros e 83 com alguma diferença em relação à configuração |
| Dispositivos no cadastro | Nenhum aparelho associado a mais de uma conta |
| Dispositivos nas transações | 95 aparelhos associados a mais de uma conta de origem |
| Transações com origem cadastrada | 1.456 de um total de 1.500 |
| Transações irregulares | 44, somando R$ 288.208,96 |
| Destinos fora do cadastro | Nenhum |
| Perfis possíveis | 96, dos quais 20 não aparecem na base |
| Maior diferença entre média e mediana por região | Sul |
| Maior diferença por canal | PIX: média de R$ 9.462,77, mediana de R$ 366,23 e diferença de R$ 9.096,54 |
| Autotransferência no grafo | `CTA_1004` |
| Transferências nos dois sentidos | `CTA_1000` e `CTA_1001`; `CTA_1002` e `CTA_1003` |
| Ciclo de três contas | `CTA_1005 → CTA_1006 → CTA_1007 → CTA_1005` |

As tabelas completas e os detalhes dos cálculos estão no notebook. Esses resultados indicam situações para investigação dentro dos dados fictícios; eles não comprovam que uma fraude aconteceu.

## Diferenças entre o guia e o gerador

Alguns nomes de arquivos e colunas do gerador são diferentes dos nomes apresentados no guia. Por exemplo, o gerador usa `dispositivos_autenticados.csv`, `id_device`, `limite_operacional` e `alerta_fraude`. Na leitura, o projeto adapta os nomes necessários para as funções, sem alterar os arquivos CSV originais.

O gerador não informa nome de titular nem identificador de sessão. Por isso, tratamos os registros de dispositivos como cadastro e usamos as transações como uma fonte separada para a análise dos aparelhos, seguindo a orientação do professor.

## Materiais usados

- CHAVES, Ciro. *Guia do Projeto A3 - FinTech Analytics*. Centro Universitário FG (UNIFG), Matemática Computacional Aplicada, 2026.2. Material disponibilizado pelo professor.
- Gerador de dados disponibilizado pelo professor, em `gerador_fintech.ipynb`. Os CSVs deste projeto foram gerados para a EQ07 com a semente informada acima.
- Esclarecimentos do professor sobre os 96 perfis, a análise de dispositivos, o uso do cadastro de origem e a dispensa das nomenclaturas `codd_retro_idx` e `fechamento_tc`. As decisões adotadas estão descritas nas respectivas etapas.
