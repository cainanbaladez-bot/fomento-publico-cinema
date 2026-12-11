"""Quebra da barra amarela do g1 (estudo 03, "O que volta para o FSA"), pedido do Cainan 08/12/2026.

Renda dos filmes brasileiros nas salas, por ano de exibição (2015–2023), dividida pelo grupo de
financiamento dos 864 filmes do universo de retorno: renúncia pura, misto e FSA puro. O resto
(filmes sem dinheiro público ou lançados antes de 2014) = total OCA do ano − soma dos três.

Método: bilheteria_obs da base_obras (deflacionada pelo ano de LANÇAMENTO) → nominal → repartida
entre os anos de exibição pelo público de cada ano (bilheteria_por_filme_ano) → re-deflacionada
pelo ano de EXIBIÇÃO (deflator_ipca, dez/2024). 11 filmes sem público por ano (R$ 1,9 mi) ficam
no ano de lançamento. Total OCA = série que já estava no artifact (OCA, renda de filmes
brasileiros, deflacionada).

Aplicado no artifact vivo por edit_version (v 1796870313-f477 e 1796870376-3463), não pelo 44.
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OCA = pd.Series([439.1, 539.46, 347.77, 396.66, 442.31, 167.81, 18.21, 78.09, 70.34],
                index=range(2015, 2024))


def tabela():
    B = pd.read_parquet(ROOT / 'outputs/bases/base_obras.parquet')
    R = B[B.universo_retorno == True].copy()  # noqa: E712
    F = pd.read_parquet(ROOT / 'data/ridab_cleaned/deflator_ipca.parquet').set_index('ano').fator_real_2024.astype(float)
    P = pd.read_parquet(ROOT / 'data/ridab_cleaned/bilheteria_por_filme_ano.parquet')
    P['cpb'] = P.cpb_roe.str.strip()
    R['cpb'] = R.cpb.astype(str).str.strip()
    R['nom'] = R.bilheteria_obs / R.ano.astype(int).map(F)
    M = R[['cpb', 'ano', 'instrumento', 'nom']].rename(columns={'ano': 'al'}).merge(
        P[['cpb', 'ano', 'publico']], on='cpb', how='left')
    M.loc[M.ano.isna(), 'ano'] = M.al
    M.loc[M.publico.isna(), 'publico'] = 1
    M['r'] = M.nom * M.publico / M.groupby('cpb').publico.transform('sum') * M.ano.astype(int).map(F) / 1e6
    T = M.pivot_table(index='ano', columns='instrumento', values='r', aggfunc='sum').loc[2015:2023]
    T['resto'] = OCA - T.sum(axis=1)
    return T


if __name__ == '__main__':
    print(tabela().round(1).to_string())
