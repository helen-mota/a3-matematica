"""Funções usadas nas quatro etapas do projeto A3 da equipe 07."""
from pathlib import Path
from itertools import combinations
import numpy as np
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt

SEMENTE = 4050472170
CONFIG_COMPLIANCE = 0x0A
ARQUIVOS = {
    'contas': 'contas_clientes.csv',
    'sessoes': 'dispositivos_autenticados.csv',
    'transacoes': 'transacoes_financeiras.csv',
}
COLUNAS = {
    'contas': {'id_conta', 'tipo_conta', 'regiao', 'limite_diario'},
    'sessoes': {'id_conta', 'id_dispositivo', 'flag_seguranca_hex'},
    'transacoes': {'id_tx', 'conta_origem', 'conta_destino', 'id_dispositivo', 'valor', 'faixa_horaria', 'alerta_sistema'},
}


def carregar_dados(pasta='dados'):
    # Os CSVs precisam vir do gerador oficial para que a semente seja reproduzível.
    pasta = Path(pasta)
    faltantes = [nome for nome in ARQUIVOS.values() if not (pasta / nome).is_file()]
    if faltantes:
        raise FileNotFoundError(f"Arquivos oficiais ausentes em {pasta}: {', '.join(faltantes)}. Execute o gerador oficial com a semente {SEMENTE}.")
    # IDs são textos, preservando zeros à esquerda e evitando comparação numérica.
    dados = {chave: pd.read_csv(pasta / nome, dtype={col: 'string' for col in ('id_conta', 'id_conta_origem', 'id_conta_destino', 'id_device', 'flag_seguranca_hex')}) for chave, nome in ARQUIVOS.items()}
    # Confira se os arquivos têm as colunas necessárias antes de analisar.
    # Adaptamos os nomes oficiais do gerador aos nomes usados nas análises.
    dados['contas'] = dados['contas'].rename(columns={'limite_operacional': 'limite_diario'})
    dados['sessoes'] = dados['sessoes'].rename(columns={'id_device': 'id_dispositivo'})
    dados['transacoes'] = dados['transacoes'].rename(columns={'id_transacao': 'id_tx', 'id_conta_origem': 'conta_origem', 'id_conta_destino': 'conta_destino', 'id_device': 'id_dispositivo', 'alerta_fraude': 'alerta_sistema'})
    for chave, df in dados.items():
        faltam = COLUNAS[chave] - set(df.columns)
        if faltam:
            raise ValueError(f'{ARQUIVOS[chave]}: colunas ausentes: {sorted(faltam)}')
    if dados['contas']['id_conta'].isna().any() or dados['contas']['id_conta'].duplicated().any():
        raise ValueError('O cadastro deve ter um identificador não nulo e único por conta.')
    for chave, coluna in [('sessoes', 'id_conta'), ('sessoes', 'id_dispositivo'), ('sessoes', 'flag_seguranca_hex'), ('transacoes', 'conta_origem'), ('transacoes', 'conta_destino')]:
        if dados[chave][coluna].isna().any():
            raise ValueError(f'{chave}.{coluna} contém identificadores ou flags ausentes.')
    for chave, coluna in [('contas', 'limite_diario'), ('transacoes', 'valor'), ('transacoes', 'alerta_sistema')]:
        dados[chave][coluna] = pd.to_numeric(dados[chave][coluna], errors='raise')
        if dados[chave][coluna].isna().any():
            raise ValueError(f'{chave}.{coluna} contém valores ausentes.')
    if not dados['transacoes']['alerta_sistema'].isin([0, 1]).all():
        raise ValueError('alerta_sistema deve conter apenas 0 ou 1.')
    return dados['contas'], dados['sessoes'], dados['transacoes']


def auditar_sessoes(sessoes, config=CONFIG_COMPLIANCE):
    # Copiamos a tabela para acrescentar diagnósticos sem alterar a entrada.
    resultado = sessoes.copy()
    flags = resultado['flag_seguranca_hex'].map(lambda valor: int(str(valor), 16))
    if not flags.between(0, 255).all() or not 0 <= config <= 255:
        raise ValueError('As flags e a configuração devem caber em um byte.')
    # AND com 00001111 elimina o roteamento; XOR revela cada bit diferente.
    resultado['nibble'] = np.bitwise_and(flags.to_numpy(dtype=int), 0x0F)
    resultado['divergencia'] = np.bitwise_xor(resultado['nibble'].to_numpy(), config & 0x0F)
    resultado['classificacao'] = np.where(resultado['divergencia'].eq(0), 'Íntegro', 'Violado')
    # Um conjunto elimina contas repetidas acessadas pelo mesmo dispositivo.
    contas_por_aparelho = resultado.groupby('id_dispositivo')['id_conta'].agg(lambda s: set(s.dropna()))
    suspeitos = contas_por_aparelho[contas_por_aparelho.map(len).gt(1)]
    return resultado, suspeitos


def dispositivos_em_transacoes(transacoes):
    # Cada conjunto reúne origens distintas associadas ao aparelho em transferências.
    # A tabela não registra logins: esta associação é um indício operacional.
    vinculos = transacoes.groupby('id_dispositivo')['conta_origem'].agg(lambda contas: set(contas.dropna()))
    return vinculos[vinculos.map(len).gt(1)].sort_index()


def auditar_cadastro(contas, transacoes):
    if contas['id_conta'].isna().any() or contas['id_conta'].duplicated().any():
        raise ValueError('id_conta precisa ser único e não nulo no cadastro.')
    # O left join preserva todo o log; seu subconjunto correspondente equivale ao inner join.
    integral = transacoes.merge(contas, left_on='conta_origem', right_on='id_conta', how='left', validate='many_to_one', indicator=True)
    estrito = integral.loc[integral['_merge'].eq('both')].copy()
    # KA representa o cadastro; KB representa contas que enviaram transações.
    ka = set(contas['id_conta'].dropna())
    kb = set(transacoes['conta_origem'].dropna())
    # Marque as transações cuja origem ou destino não está no cadastro.
    origem_irregular = ~transacoes['conta_origem'].isin(ka)
    destino_irregular = ~transacoes['conta_destino'].isin(ka)
    irregulares = transacoes.loc[origem_irregular | destino_irregular].copy()
    fantasmas = (set(transacoes.loc[origem_irregular, 'conta_origem']) | set(transacoes.loc[destino_irregular, 'conta_destino'])) - ka
    # Diferenças, união, interseção e diferença simétrica operam sobre IDs únicos.
    conjuntos = {'KA': ka, 'KB': kb, 'KA - KB': ka - kb, 'KB - KA': kb - ka, 'interseção': ka & kb, 'união': ka | kb, 'diferença simétrica': ka ^ kb}
    assert len(ka ^ kb) == len(ka | kb) - len(ka & kb)
    return estrito, integral, irregulares, fantasmas, conjuntos


def estatisticas(estrito):
    if estrito.empty:
        raise ValueError('Não há transações com remetente cadastrado para análise estatística.')
    # Comparamos o valor da transação com o limite da conta de origem.
    df = estrito.copy()
    df['Acima_Limite'] = df['valor'] > df['limite_diario']
    # Domínios declarados pelo gerador oficial, diferentes dos exemplos no guia.
    dominios = [['PF_Varejo', 'PF_Prime', 'PJ_MEI', 'PJ_Corporate'], ['Nordeste', 'Sudeste', 'Sul', 'Centro-Oeste'], ['Comercial', 'Noturno', 'Madrugada'], [False, True]]
    nomes = ['tipo_conta', 'regiao', 'faixa_horaria', 'Acima_Limite']
    for coluna, dominio in zip(nomes, dominios):
        if df[coluna].isna().any() or not df[coluna].isin(dominio).all():
            raise ValueError(f'{coluna} contém valores ausentes ou fora do domínio oficial.')
    # Monte todas as combinações possíveis, inclusive as que não apareceram.
    perfis = pd.MultiIndex.from_product(dominios, names=nomes)
    frequencias = df.groupby(nomes, observed=True).size().reindex(perfis, fill_value=0).rename('frequencia')
    # Normalização por linha estima P(alerta | faixa horária e tipo de conta).
    probabilidades = pd.crosstab([df['faixa_horaria'], df['tipo_conta']], df['alerta_sistema'], normalize='index').reindex(columns=[0, 1], fill_value=0)
    # A média pode ser afetada por valores extremos; a mediana é mais resistente.
    regioes = df.groupby('regiao')['valor'].agg(contagem='count', media='mean', mediana='median', desvio_padrao='std', maximo='max')
    regioes['distorcao'] = (regioes['media'] - regioes['mediana']).abs()
    return df, frequencias, probabilidades, regioes


def estatisticas_por_canal(validas):
    """Complementa a análise regional com distribuição e distorção por canal."""
    # Agrupamos somente transações com origem cadastrada, como na etapa 3.
    canais = validas.groupby('canal')['valor'].agg(
        contagem='count', media='mean', mediana='median',
        desvio_padrao='std', maximo='max')
    canais['distorcao'] = (canais['media'] - canais['mediana']).abs()
    # Uma mediana zero impossibilita a razão: nesse caso o resultado fica ausente.
    canais['diferenca_percentual'] = (
        canais['media'].div(canais['mediana'].replace(0, np.nan)) - 1
    ) * 100
    return canais


def auditar_grafo(transacoes, contas_investigadas):
    # Mantemos a ordem informada e removemos identificadores repetidos.
    vertices = list(dict.fromkeys(str(v) for v in contas_investigadas))
    if not vertices:
        raise ValueError('Informe os identificadores das contas investigadas pelo gerador.')
    # Somente transferências entre vértices investigados compõem o subgrafo.
    sub = transacoes.loc[transacoes['conta_origem'].isin(vertices) & transacoes['conta_destino'].isin(vertices)]
    matriz = pd.crosstab(sub['conta_origem'], sub['conta_destino']).reindex(index=vertices, columns=vertices, fill_value=0).gt(0).astype(int)
    m = matriz.to_numpy(dtype=int)
    # A diagonal detecta laços; combinações evitam contar pares recíprocos duas vezes.
    auto = [vertices[i] for i in np.flatnonzero(np.diag(m))]
    reciprocos = [(vertices[i], vertices[j]) for i, j in combinations(range(len(vertices)), 2) if m[i, j] and m[j, i]]
    # M sem diagonal evita que autotransferências sejam confundidas com ciclos.
    sem_lacos = m.copy()
    np.fill_diagonal(sem_lacos, 0)
    # Remova as duas direções de pares recíprocos, como sugerido pelo professor.
    assim = sem_lacos * (1 - sem_lacos.T)
    # A diagonal de M³ conta caminhos fechados de três arestas por vértice.
    diagonal_assim = np.diag(assim @ assim @ assim)
    vertices_assim = [vertices[i] for i in np.flatnonzero(diagonal_assim > 0)]
    # Também verificamos M sem laços antes de excluir pares recíprocos: a exclusão
    # pode ocultar um ciclo válido que compartilhe uma aresta com um par recíproco.
    diagonal_completa = np.diag(sem_lacos @ sem_lacos @ sem_lacos)
    # A multiplicação de matrizes encontra as contas que participam de ciclos.
    # Agora combinamos as três transferências para descobrir a ordem das contas,
    # usando recursos do NumPy em vez de três laços um dentro do outro.
    caminhos_fechados = (sem_lacos[:, :, None] * sem_lacos[None, :, :]
                        * sem_lacos.T[:, None, :])
    # A diagonal foi zerada: cada caminho fechado de 3 saltos usa 3 contas distintas.
    trincas = np.argwhere(caminhos_fechados > 0)
    # A → B → C → A e B → C → A → B são o mesmo ciclo: conte apenas uma vez.
    ciclos_indices = {min((i, j, k), (j, k, i), (k, i, j)) for i, j, k in trincas}
    ciclos = [tuple(vertices[i] for i in ciclo) for ciclo in sorted(ciclos_indices)]
    assert bool(ciclos) == bool((diagonal_completa > 0).any())
    matriz_assim = pd.DataFrame(assim, index=vertices, columns=vertices)
    return matriz, auto, reciprocos, ciclos, matriz_assim, vertices_assim


def plotar_grafo(matriz, reciprocos, ciclos):
    # Use cores diferentes para destacar contas que aparecem nos padrões encontrados.
    grafo = nx.from_pandas_adjacency(matriz, create_using=nx.DiGraph)
    em_ciclo = {v for ciclo in ciclos for v in ciclo}
    em_par = {v for par in reciprocos for v in par}
    cores = ['#8b5cf6' if v in em_ciclo and v in em_par else '#ef4444' if v in em_ciclo else '#f59e0b' if v in em_par else '#60a5fa' for v in grafo]
    fig, ax = plt.subplots(figsize=(11, 8))
    nx.draw_networkx(grafo, pos=nx.spring_layout(grafo, seed=7), node_color=cores, node_size=1000, font_size=8, arrows=True, arrowsize=18, connectionstyle='arc3,rad=0.12', ax=ax)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color='#ef4444', label='Triangulação'), Patch(color='#f59e0b', label='Troca recíproca'), Patch(color='#8b5cf6', label='Ambos'), Patch(color='#60a5fa', label='Outros')], loc='best')
    ax.set_title('Rede de contas investigadas'); ax.axis('off'); fig.tight_layout()
    return fig
