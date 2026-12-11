"""06 · raça no audiovisual (10/12/2026, pedido do Cainan).

Texto escrito a partir da apresentação da Cinemateca Negra (Festival Nicho, 26/11/2026).
Os números NÃO são recalculados aqui: vêm dos resultados que os scripts daquele projeto
gravaram (aqui em `insumos/cinemateca_negra/`), todos sobre tabelas do RIDAB
(brde_diversidade_editais_pessoas, diversidade_audiovisual_fsa_raca_funcao, ancine-sad-projetos,
rais_audiovisual_raca, rais_economia_raca_uf_ano, pnadc_audiovisual_ocupados).
Mudou lá (rodar os scripts 10/15/20/30/51 da Cinemateca Negra), muda aqui no próximo 44.

figuras(root) devolve {chave: {titulo, legenda, fonte, spec, estudo}} para o edicao_figs.
"""
from pathlib import Path
import json
import pandas as pd

CN = Path(__file__).resolve().parents[1] / 'insumos/cinemateca_negra'  # saídas do projeto Cinemateca Negra, sobre o RIDAB
NEGRA, BRANCA, CINZA, AZUL = '#d97706', '#8a93a6', '#8a93a6', '#38bdf8'
COM, SEM, OCA = '#d97706', '#8a93a6', '#38bdf8'
F_BRDE = 'BRDE, planilha de raça e gênero por edital obtida por LAI (posição de 24/03/2026), no RIDAB'
F_RAIS = 'MTE, microdados RAIS, no RIDAB (rais_audiovisual_raca, rais_economia_raca_uf_ano)'


def _v(x, d=1):
    return f'{x:.{d}f}'.replace('.', ',')


def _ed():
    return json.loads((CN / 'editais_resultado.json').read_text(encoding='utf-8'))['principal']['diretor']


def fig_funil():
    """Direção negra de inscritos a contratados: ANCINE 2018–2022, sem e com política afirmativa."""
    d = _ed()
    grupos = [('FSA, 12 chamadas 2018–2022 (ANCINE)', 13.8, 11.4, OCA),
              ('8 editais sem política afirmativa', d['controle']['pct_negros_inscritos'], d['controle']['pct_negros_contratados'], SEM),
              ('6 editais com política afirmativa', d['tratamento']['pct_negros_inscritos'], d['tratamento']['pct_negros_contratados'], COM)]
    data = []
    for nm, a, b, cor in grupos:
        data.append({'type': 'scatter', 'mode': 'lines+markers+text', 'name': nm, 'x': ['inscritos', 'contratados'],
                     'y': [round(a, 1), round(b, 1)], 'line': {'color': cor, 'width': 3}, 'marker': {'size': 11, 'color': cor},
                     'text': [_v(a) + '%', _v(b) + '%'], 'textposition': ['middle left', 'middle right'],
                     'textfont': {'size': 12, 'color': cor}, 'cliponaxis': False,
                     'hovertemplate': nm + '<br>%{x}: %{y:.1f}%<extra></extra>'})
    spec = {'data': data, 'layout': {
        'height': 420, 'margin': {'l': 70, 'r': 70, 't': 10, 'b': 110},
        'xaxis': {'tickfont': {'size': 12}, 'range': [-0.35, 1.35]},
        'yaxis': {'title': {'text': '% de pessoas negras na direção', 'font': {'size': 11}}, 'range': [8, 29], 'ticksuffix': '%'},
        'legend': {'orientation': 'h', 'x': 0, 'y': -0.12, 'yanchor': 'top', 'font': {'size': 11}}, 'hovermode': 'closest'}}
    return {
        'titulo': 'Participação de pessoas negras na direção, de inscritos a contratados',
        'legenda': ('Percentual de pessoas negras (pretas e pardas) entre quem declarou raça na função de direção. A linha azul é o '
                    'dado oficial da ANCINE, as 12 chamadas do FSA de 2018 a 2022 somadas (3.799 projetos). As outras duas vêm da '
                    'planilha do BRDE: 8 editais de produção sem política afirmativa (1.775 inscritos, 193 contratados) e 6 com '
                    '(3.665 inscritos, 285 contratados). Sem política, a linha desce. Com política, sobe.'),
        'fonte': 'ANCINE/OCA, Gênero e Raça no Setor Audiovisual 2011–2021, Tabela 27; ' + F_BRDE,
        'spec': spec, 'estudo': '06'}


def fig_taxa():
    """De cada 100 inscritos de cada grupo, quantos foram contratados."""
    d = _ed()
    x = ['Sem política afirmativa', 'Com política afirmativa']
    neg = [d['controle']['taxa_selecao_negros'], d['tratamento']['taxa_selecao_negros']]
    bra = [d['controle']['taxa_selecao_brancos'], d['tratamento']['taxa_selecao_brancos']]
    data = [{'type': 'bar', 'name': nm, 'x': x, 'y': [round(v, 1) for v in ys], 'marker': {'color': cor},
             'text': [_v(v) for v in ys], 'textposition': 'outside', 'cliponaxis': False,
             'hovertemplate': nm + '<br>%{x}: %{y:.1f} de cada 100 inscritos contratados<extra></extra>'}
            for nm, ys, cor in (('pessoas negras', neg, NEGRA), ('pessoas brancas', bra, BRANCA))]
    spec = {'data': data, 'layout': {
        'barmode': 'group', 'height': 380, 'margin': {'l': 60, 'r': 20, 't': 20, 'b': 90},
        'yaxis': {'title': {'text': 'contratados a cada 100 inscritos', 'font': {'size': 11}}, 'range': [0, 13.5]},
        'xaxis': {'tickfont': {'size': 12}},
        'legend': {'orientation': 'h', 'x': 0, 'y': -0.14, 'yanchor': 'top'}, 'bargap': 0.35}}
    return {
        'titulo': 'De cada 100 inscritos na direção, quantos foram contratados',
        'legenda': ('Taxa de contratação de cada grupo, calculada em separado, por isso as barras não somam 100. Sem política afirmativa, '
                    f'a pessoa branca passa mais, e a razão de chances da negra é {_v(d["controle"]["OR"], 2)}. Com política, a taxa cai para '
                    f'todos, porque esses editais receberam mais inscrições por vaga ({_v(3665 / 285)} contra {_v(1775 / 193)}), mas cai menos '
                    f'para a pessoa negra, e a razão de chances passa a {_v(d["tratamento"]["OR"], 2)}.'),
        'fonte': F_BRDE, 'spec': spec, 'estudo': '06'}


def fig_sinopses():
    s = pd.read_csv(CN / 'sinopses_resumo.csv', encoding='utf-8-sig')
    s = s[s.grupo.isin(['controle', 'tratamento']) & (s.edital != 'TOTAL')].copy()
    s['rot'] = s.edital.str.replace(' (Mod. A e B)', '', regex=False)
    s = s.sort_values(['grupo', 'pct_A'])
    cor = [COM if g == 'tratamento' else SEM for g in s.grupo]
    tot = json.loads((CN / 'sinopses_resultado.json').read_text(encoding='utf-8'))['A']
    data = [{'type': 'bar', 'orientation': 'h', 'y': list(s.rot), 'x': list(s.pct_A), 'marker': {'color': cor},
             'text': [f'{_v(p)}% ({a} de {n})' for p, a, n in zip(s.pct_A, s.A, s.sinopse_real)], 'textposition': 'outside',
             'cliponaxis': False, 'showlegend': False, 'hovertemplate': '%{y}<br>%{text}<extra></extra>'}]
    for nm, c in (('com política afirmativa', COM), ('sem política afirmativa', SEM)):
        data.append({'type': 'bar', 'x': [None], 'y': [None], 'name': nm, 'marker': {'color': c}, 'orientation': 'h'})
    spec = {'data': data, 'layout': {
        'height': 440, 'margin': {'l': 230, 'r': 110, 't': 10, 'b': 80}, 'barmode': 'overlay',
        'xaxis': {'title': {'text': '% das sinopses que dizem que o protagonista é negro', 'font': {'size': 11}}, 'range': [0, 22], 'ticksuffix': '%'},
        'yaxis': {'tickfont': {'size': 11}, 'automargin': True},
        'legend': {'orientation': 'h', 'x': 0, 'y': -0.14, 'yanchor': 'top'}}}
    return {
        'titulo': 'Projetos contratados cuja sinopse diz que o protagonista é negro, por edital',
        'legenda': (f'Somados, {tot["tratamento"][0]} de {tot["tratamento"][1]} projetos nos editais com política afirmativa '
                    f'({_v(tot["tratamento"][2])}%) e {tot["controle"][0]} de {tot["controle"][1]} nos editais sem ({_v(tot["controle"][2])}%). '
                    f'Teste exato de Fisher, p = {_v(tot["p_fisher"], 3)}. A sinopse não tem campo de raça, então só conta o que o texto '
                    'diz com todas as letras, e o número é um piso. A leitura foi feita por uma pessoa.'),
        'fonte': 'ANCINE, Consulta de Projetos Audiovisuais (SAD), sinopse oficial por número Salic, no RIDAB (ancine-sad-projetos)',
        'spec': spec, 'estudo': '06'}


def fig_serie():
    s = pd.read_csv(CN / 'rais_serie_pct_negros.csv', encoding='utf-8-sig')
    eco = s[s.recorte.str.startswith('Economia')].set_index('ano').pct_negros
    av = s[s.recorte.str.startswith('Audiovisual')].set_index('ano').pct_negros
    g = pd.read_csv(CN / 'rais_segmento_ano.csv', encoding='utf-8-sig')
    prod = g[g.segmento == 'Producao de cinema, video e TV'].set_index('ano').pct_negros
    sal = g[g.segmento == 'Exibicao (salas de cinema)'].set_index('ano').pct_negros
    anos = list(eco.index)
    data = [{'type': 'scatter', 'mode': 'lines', 'name': 'economia formal', 'x': anos, 'y': [0] * len(anos),
             'line': {'color': '#555', 'dash': 'dash', 'width': 1.5}, 'hoverinfo': 'skip'}]
    for nm, ser, cor in (('salas de cinema', sal, AZUL), ('audiovisual inteiro', av, '#6c7bf7'), ('produção de cinema, vídeo e TV', prod, NEGRA)):
        dif = (ser - eco).reindex(anos)
        data.append({'type': 'scatter', 'mode': 'lines+markers', 'name': nm, 'x': anos, 'y': [round(v, 1) for v in dif],
                     'line': {'color': cor, 'width': 2.5}, 'marker': {'size': 5},
                     'customdata': [[round(ser[a], 1), round(eco[a], 1)] for a in anos],
                     'hovertemplate': nm + ' %{x}<br>%{customdata[0]}% de pessoas negras<br>economia formal %{customdata[1]}%<br>diferença %{y:+.1f} p.p.<extra></extra>'})
    spec = {'data': data, 'layout': {
        'height': 420, 'margin': {'l': 60, 'r': 20, 't': 10, 'b': 90},
        'yaxis': {'title': {'text': 'diferença para a economia formal (p.p.)', 'font': {'size': 11}}, 'zeroline': False},
        'xaxis': {'dtick': 2},
        'legend': {'orientation': 'h', 'x': 0, 'y': -0.12, 'yanchor': 'top'}, 'hovermode': 'x unified'}}
    return {
        'titulo': 'Pessoas negras no emprego com carteira, diferença para a economia formal (2010–2024)',
        'legenda': (f'Cada linha é o percentual de pessoas negras no segmento menos o da economia formal inteira no mesmo ano, em pontos '
                    f'percentuais. Comparar no mesmo ano tira o efeito da mudança na forma de declarar raça. Em 2024, o audiovisual tinha '
                    f'{_v(av[2024])}% de pessoas negras, a economia formal {_v(eco[2024])}% e a produção {_v(prod[2024])}%. Recorte de atividades '
                    'da ANCINE (produção, pós-produção, distribuição, exibição, TV aberta e paga), vínculos ativos em 31 de dezembro, raça informada pelo empregador.'),
        'fonte': F_RAIS, 'spec': spec, 'estudo': '06'}


def fig_geografia():
    p = pd.read_csv(CN / 'rais_padronizacao_uf.csv', encoding='utf-8-sig')
    data = [{'type': 'scatter', 'mode': 'lines', 'x': [2010, 2024], 'y': [1, 1], 'line': {'color': '#555', 'dash': 'dash', 'width': 1.5},
             'name': 'o que a geografia faria esperar', 'hoverinfo': 'skip'}]
    for rec, nm, cor in (('Exibicao (salas de cinema)', 'salas de cinema', AZUL), ('Producao de cinema, video e TV', 'produção de cinema, vídeo e TV', NEGRA)):
        q = p[p.recorte == rec]
        data.append({'type': 'scatter', 'mode': 'lines+markers', 'name': nm, 'x': list(q.ano), 'y': [round(v, 3) for v in q.razao_obs_esp],
                     'line': {'color': cor, 'width': 2.5}, 'marker': {'size': 5},
                     'customdata': [[round(a, 1), round(b, 1)] for a, b in zip(q.pct_observado, q.pct_esperado_pela_uf)],
                     'hovertemplate': nm + ' %{x}<br>de fato %{customdata[0]}%<br>esperado %{customdata[1]}%<br>razão %{y:.2f}<extra></extra>'})
    spec = {'data': data, 'layout': {
        'height': 400, 'margin': {'l': 60, 'r': 20, 't': 10, 'b': 90},
        'yaxis': {'title': {'text': 'de fato ÷ esperado pelos estados', 'font': {'size': 11}}, 'range': [0.55, 1.35]},
        'xaxis': {'dtick': 2},
        'legend': {'orientation': 'h', 'x': 0, 'y': -0.12, 'yanchor': 'top'}, 'hovermode': 'x unified'}}
    pr = p[p.recorte == 'Producao de cinema, video e TV']
    return {
        'titulo': 'Pessoas negras no emprego com carteira, de fato contra o esperado pelos estados onde o segmento emprega',
        'legenda': ('O esperado aplica, em cada UF, o percentual de pessoas negras da economia formal daquele estado ao emprego do segmento ali, '
                    'e soma. Abaixo de 1, o segmento emprega menos pessoas negras do que o lugar onde está. A produção ficou entre '
                    f'{_v(pr.razao_obs_esp.min(), 2)} e {_v(pr.razao_obs_esp.max(), 2)} em todos os anos. As salas ficaram acima de 1.'),
        'fonte': F_RAIS, 'spec': spec, 'estudo': '06'}


OCUP = {'Dirigentes e gerentes': 'Dirigentes e gerentes', 'Comunicacao e jornalismo': 'Comunicação e jornalismo',
        'Outros profissionais e tecnicos': 'Outros profissionais e técnicos',
        'Artistas (atores, musicos, roteiristas, cenografos)': 'Artistas e roteiristas',
        'Producao e direcao artistica (diretores, produtores)': 'Direção e produção artística', 'Administrativo': 'Administrativo',
        'Operacao, manutencao e producao industrial': 'Operação e manutenção',
        'Tecnicos de cinema, video, som e cenografia': 'Técnicos de cinema, vídeo e som',
        'Tecnicos de operacao de radio e TV': 'Técnicos de operação de TV', 'Servicos, vendas e atendimento': 'Atendimento e vendas'}


def fig_producao():
    o = pd.read_csv(CN / 'rais_producao_ocupacao.csv', encoding='utf-8-sig')
    o = o[o.grupo_ocupacional.isin(OCUP)].sort_values('pct_negros')
    y = [OCUP[g] for g in o.grupo_ocupacional]
    eco = 51.4
    data = [{'type': 'bar', 'orientation': 'h', 'y': y, 'x': [round(v, 1) for v in o.pct_negros], 'xaxis': 'x', 'yaxis': 'y',
             'marker': {'color': [AZUL if v < eco else NEGRA for v in o.pct_negros]}, 'showlegend': False,
             'text': [_v(v) + '%' for v in o.pct_negros], 'textposition': 'outside', 'cliponaxis': False,
             'customdata': list(o.vinculos_raca_declarada), 'hovertemplate': '%{y}<br>%{x:.1f}% de pessoas negras<br>%{customdata} vínculos com raça declarada<extra></extra>'},
            {'type': 'bar', 'orientation': 'h', 'y': y, 'x': [round(v, 2) for v in o.razao_negros_brancos], 'xaxis': 'x2', 'yaxis': 'y',
             'marker': {'color': '#6c7bf7'}, 'showlegend': False,
             'text': ['R$ ' + _v(v, 2) for v in o.razao_negros_brancos], 'textposition': 'outside', 'cliponaxis': False,
             'customdata': [[round(n), round(b)] for n, b in zip(o.negros, o.brancos)],
             'hovertemplate': '%{y}<br>R$ %{customdata[0]} contra R$ %{customdata[1]} por mês<extra></extra>'}]
    spec = {'data': data, 'layout': {
        'height': 460, 'margin': {'l': 200, 'r': 60, 't': 40, 'b': 50},
        'xaxis': {'domain': [0, 0.5], 'range': [0, 72], 'ticksuffix': '%', 'title': {'text': '% de pessoas negras', 'font': {'size': 11}}},
        'xaxis2': {'domain': [0.6, 1], 'range': [0, 1.25], 'tickvals': [0, 0.5, 1], 'ticktext': ['0', '0,50', '1,00'], 'title': {'text': 'quanto recebe a pessoa negra por real da branca', 'font': {'size': 11}}},
        'yaxis': {'tickfont': {'size': 11}, 'automargin': True},
        'shapes': [{'type': 'line', 'xref': 'x', 'yref': 'paper', 'x0': eco, 'x1': eco, 'y0': 0, 'y1': 1, 'line': {'color': '#555', 'dash': 'dash', 'width': 1}, 'layer': 'below'},
                   {'type': 'line', 'xref': 'x2', 'yref': 'paper', 'x0': 1, 'x1': 1, 'y0': 0, 'y1': 1, 'line': {'color': '#555', 'dash': 'dash', 'width': 1}, 'layer': 'below'}],
        'annotations': [{'xref': 'x', 'yref': 'paper', 'x': eco, 'y': 1.02, 'text': 'economia formal 51,4%', 'showarrow': False, 'font': {'size': 10}, 'yanchor': 'bottom'}]}}
    return {
        'titulo': 'Na produção de cinema, vídeo e TV, quem é negro e quanto recebe, por ocupação (2022–2024)',
        'legenda': ('Só as empresas de produção de cinema, vídeo e TV, que são o elo que os editais tocam. À esquerda, o percentual de pessoas '
                    'negras em cada grupo de ocupação (CBO agrupada), em azul quando fica abaixo da economia formal. À direita, a remuneração '
                    'média de dezembro da pessoa negra para cada R$ 1,00 da branca na mesma ocupação, em valores de cada ano. Três anos somados. '
                    'É média, não compara pessoas com a mesma experiência nem empresas do mesmo tamanho.'),
        'fonte': F_RAIS, 'spec': spec, 'estudo': '06'}


def fig_pnad():
    d = json.loads((CN / 'pnadc_resultado.json').read_text(encoding='utf-8'))['periodos'][-1]
    cats = ['com carteira', 'com CNPJ<br>(conta própria ou empregador)', 'sem CNPJ<br>(conta própria)']
    data = []
    for nm, suf, cor in (('pessoas negras', 'negros', NEGRA), ('pessoas brancas', 'brancos', BRANCA)):
        ys = [d['carteira_' + suf], d['conta_propria_com_cnpj_' + suf], d['conta_propria_sem_cnpj_' + suf]]
        data.append({'type': 'bar', 'name': nm, 'x': cats, 'y': [round(v, 1) for v in ys], 'marker': {'color': cor},
                     'text': [_v(v) + '%' for v in ys], 'textposition': 'outside', 'cliponaxis': False,
                     'hovertemplate': nm + '<br>%{x}: %{y:.1f}%<extra></extra>'})
    spec = {'data': data, 'layout': {
        'barmode': 'group', 'height': 380, 'margin': {'l': 60, 'r': 20, 't': 20, 'b': 110},
        'yaxis': {'title': {'text': '% de quem trabalha no setor', 'font': {'size': 11}}, 'range': [0, 80], 'ticksuffix': '%'},
        'legend': {'orientation': 'h', 'x': 0, 'y': -0.24, 'yanchor': 'top'}, 'bargap': 0.3}}
    return {
        'titulo': 'Como trabalham pessoas negras e brancas no cinema, vídeo, TV e música (PNAD Contínua, 2023–2025)',
        'legenda': (f'Ocupados na CNAE Domiciliar 59000 e 60002, média dos trimestres de 2023 a 2025 ({str(d["amostra"])[:-3]}.{str(d["amostra"])[-3:]} entrevistas). As barras não '
                    'somam 100 porque ficam de fora outras posições, como emprego sem carteira e servidor. Ter CNPJ, aqui, é sobretudo '
                    'a pejotização, a produtora contrata a pessoa como empresa. Rendimento médio da pessoa negra, R$ '
                    f'{_v(d["razao_renda_media"], 2)} para cada R$ 1,00 da branca (IC 95% de 0,41 a 0,58, bootstrap sobre as UPAs).'),
        'fonte': 'IBGE, microdados da PNAD Contínua, no RIDAB (pnadc_audiovisual_ocupados)',
        'spec': spec, 'estudo': '06'}


def figuras(root=None):
    return {'p_raca_funil': fig_funil(), 'p_raca_taxa': fig_taxa(), 'p_raca_sinopses': fig_sinopses(),
            'p_raca_serie': fig_serie(), 'p_raca_geografia': fig_geografia(), 'p_raca_producao': fig_producao(),
            'p_raca_pnad': fig_pnad()}


if __name__ == '__main__':
    for k, v in figuras().items():
        print(k, '|', v['titulo']); print('   ', v['legenda'])
