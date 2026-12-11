"""Leitura das tabelas do RIDAB baixadas por `baixar_ridab.py` para data/ridab_cleaned/."""
from pathlib import Path
import pandas as pd

RIDAB = Path(__file__).resolve().parents[1] / 'data' / 'ridab_cleaned'


def cl_local(tabela: str) -> pd.DataFrame:
    nome = tabela if tabela.endswith('.parquet') else f'{tabela}.parquet'
    return pd.read_parquet(RIDAB / nome)
