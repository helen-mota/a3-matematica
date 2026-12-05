# Testes com exemplos pequenos para conferir os cálculos.
import pandas as pd
from fintech import auditar_sessoes, auditar_cadastro, estatisticas, estatisticas_por_canal, auditar_grafo, dispositivos_em_transacoes


def test_bits_e_dispositivos():
    sessoes = pd.DataFrame({'id_conta': ['1', '2', '1'], 'id_dispositivo': ['x', 'x', 'y'], 'flag_seguranca_hex': ['0xEA', '0x0A', '0xEB']})
    resultado, suspeitos = auditar_sessoes(sessoes)
    assert resultado['divergencia'].tolist() == [0, 0, 1]
    assert suspeitos.to_dict() == {'x': {'1', '2'}}


def test_joins_conjuntos_e_estatistica():
    contas = pd.DataFrame({'id_conta': ['1', '2'], 'titular': ['A', 'B'], 'tipo_conta': ['PF_Varejo', 'PJ_MEI'], 'regiao': ['Sul', 'Nordeste'], 'limite_diario': [100, 100]})
    tx = pd.DataFrame({'conta_origem': ['1', '1', '3'], 'conta_destino': ['2', '4', '1'], 'valor': [50, 150, 20], 'faixa_horaria': ['Comercial', 'Noturno', 'Noturno'], 'alerta_sistema': [0, 1, 1]})
    estrito, integral, irregulares, fantasmas, conjuntos = auditar_cadastro(contas, tx)
    assert (len(estrito), len(integral), len(irregulares)) == (2, 3, 2)
    assert fantasmas == {'3', '4'}
    assert conjuntos['KA - KB'] == {'2'} and conjuntos['KB - KA'] == {'3'}
    validas, freq, prob, regioes = estatisticas(estrito)
    assert validas['Acima_Limite'].tolist() == [False, True]
    assert len(freq) == 96 and (freq == 0).sum() == 94
    assert prob.loc[('Noturno', 'PF_Varejo'), 1] == 1
    assert regioes.loc['Sul', 'distorcao'] == 0


def test_grafo_ciclos_distintos_e_reciprocidade():
    tx = pd.DataFrame({'conta_origem': ['a', 'a', 'b', 'c', 'b'], 'conta_destino': ['a', 'b', 'c', 'a', 'a']})
    matriz, auto, pares, ciclos, assim, vertices_assim = auditar_grafo(tx, ['a', 'b', 'c', 'd'])
    assert matriz.shape == (4, 4) and auto == ['a']
    assert pares == [('a', 'b')]
    assert ciclos == [('a', 'b', 'c')]
    # O ciclo existe, mas a remoção de a↔b o oculta na matriz assimétrica.
    assert not vertices_assim and not (assim.loc['a', 'b'] or assim.loc['b', 'a'])


def test_vinculos_transacionais_contam_contas_distintas():
    tx = pd.DataFrame({'id_dispositivo': ['x', 'x', 'x', 'y'], 'conta_origem': ['a', 'a', 'b', 'c']})
    assert dispositivos_em_transacoes(tx).to_dict() == {'x': {'a', 'b'}}


def test_ciclo_assimetrico_por_produto_matricial():
    tx = pd.DataFrame({'conta_origem': ['a', 'b', 'c'], 'conta_destino': ['b', 'c', 'a']})
    _, _, _, ciclos, assim, vertices = auditar_grafo(tx, ['a', 'b', 'c'])
    assert ciclos == [('a', 'b', 'c')]
    assert set(vertices) == {'a', 'b', 'c'}
    assert ((assim.to_numpy() @ assim.to_numpy() @ assim.to_numpy()).diagonal() > 0).all()


def test_estatisticas_por_canal_e_mediana_zero():
    validas = pd.DataFrame({'canal': ['PIX', 'PIX', 'PIX', 'TED'], 'valor': [1, 2, 9, 0]})
    canais = estatisticas_por_canal(validas)
    assert canais.loc['PIX', 'distorcao'] == 2
    assert canais.loc['PIX', 'diferenca_percentual'] == 100
    assert pd.isna(canais.loc['TED', 'diferenca_percentual'])
