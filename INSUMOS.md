# Insumos que não vêm do RIDAB publicado

O RIDAB entra por `baixar_ridab.py`. Tudo o que está listado aqui vai junto no repositório.

| Arquivo | O que é | De onde vem | Quem usa |
|---|---|---|---|
| `data/legado/painel_datasets/base_nivel_obra.csv` | base por obra do projeto anterior (financiamento, renda, internacional) | projeto anterior do autor, auditado, sobre tabelas da Ancine/OCA | `scripts/10` |
| `data/legado/tabela_consolidada_obras.xlsx` | carteira consolidada de obras 1995–2024 | idem | `scripts/12`, `reparo_fsa.py`, `scripts/23`, `scripts/24` |
| `data/legado/festivais_consolidado.csv` | seleções em festivais internacionais por obra | idem | `scripts/10`, `edicao_vies.py` |
| `outputs/tabelas/abt_obra_fsa.parquet`, `base_bilheteria_obra.parquet`, `base_financiamento_obra.parquet`, `obra_chamadas_fsa.csv` | tabelas intermediárias por obra e por chamada do FSA | idem | `scripts/10`, `reparo_fsa.py` |
| `data/ridab_raw/filmes_lancados_captacao_1995_2022.csv` | planilha da Ancine de filmes lançados com captação | Ancine/OCA, arquivo bruto do RIDAB | `scripts/12` |
| `outputs/bases/curtas_indicadores.json` | indicadores do estudo de curtas (guardado, fora da edição) | estudo de curtas do autor | `scripts/24` |
| `referencia/fsa_retorno_relatorios_gestao.csv` | retorno do FSA declarado nos relatórios de gestão | relatórios de gestão do FSA | `scripts/23` |
| `insumos/ancine/valores-captados-...-2007-a-2019.xlsx` | captação de renúncia por projeto e investidor | Ancine, dados abertos | `edicao_fluxo.py` |
| `insumos/cinemateca_negra/*` | resultados agregados de RAIS, PNAD, editais com política afirmativa e sinopses | projeto Cinemateca Negra, calculado sobre o RIDAB | `edicao_raca.py` |
| `insumos/diversidade_direcao_grupos.csv` | raça e gênero da direção contratada, somados por grupo de editais | planilha de posição do BRDE/FSA de 24/03/2026; só as somas por grupo são publicadas | `edicao_sav.py`, `edicao_matriz.py` |
| `insumos/graficos_congelados.json` | 8 gráficos que não saem de script | ver `referencia/graficos_por_estudo.csv` | `graficos.py` |

## Os 8 gráficos congelados

Sem script, com números montados fora do RIDAB:
`p_heat_leitura` e `p_hist_leitura` (02, leitura de roteiro por chamada, lidos nos editais do BRDE),
`g_retorno` (03, retorno do FSA declarado nos relatórios de gestão) e `h_concentracao_eua` (05,
Box Office Mojo e The Numbers, 2019).

Editados à mão no texto publicado, em que o script gera uma versão diferente:
`h_addon` (02), `g1` (03), `h_origem` (04) e `h_lorenz` (05).
