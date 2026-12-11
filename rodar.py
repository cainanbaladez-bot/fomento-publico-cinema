"""Roda a cadeia inteira, do RIDAB aos dados dos gráficos.

    python baixar_ridab.py   # uma vez: baixa as tabelas do RIDAB publicado
    python rodar.py          # bases, indicadores, gráficos

Ordem: 10 → 11 → 12 → 13 (bases e indicadores) → 23 → 24 → 25 (gráficos das bases) → graficos.py.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PASSOS = ['scripts/10_base_obras.py', 'scripts/11_base_chamadas.py', 'scripts/12_base_produtoras.py',
          'scripts/13_indicadores.py', 'scripts/23_hover_trechos.py', 'scripts/24_hover_trechos2.py',
          'scripts/25_painel_figs.py', 'graficos.py']

for p in PASSOS:
    print(f'\n=== {p}', flush=True)
    r = subprocess.run([sys.executable, str(ROOT / p)], cwd=ROOT)
    if r.returncode:
        sys.exit(f'falhou em {p}')
print('\nPronto: dados/graficos/<estudo>/<chave>.csv')
