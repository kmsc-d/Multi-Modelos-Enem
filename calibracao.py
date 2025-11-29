from rpy2.robjects import r as ro
from rpy2.robjects import globalenv
from rpy2.robjects.packages import importr
from rpy2.robjects import pandas2ri
import json
import numpy as np
import os
from pathlib import Path

# Ativar conversões
pandas2ri.activate()

# Carregar pacotes R
mirt = importr('mirt')
base = importr('base')


def calibrar_modelo(caminho_arquivo, saida_param, saida_thetas, n_ciclos=1000, metodo_fscores="EAP"):

    # Criar diretórios de saída
    Path(saida_param).mkdir(parents=True, exist_ok=True)
    Path(saida_thetas).mkdir(parents=True, exist_ok=True)

    # Carregar dados do JSON
    with open(caminho_arquivo, 'r', encoding='utf-8') as f:
        dados_json = json.load(f)

    # Verificar estrutura
    if 'grupos' not in dados_json:
        raise ValueError("JSON não contém a chave 'grupos'")

    grupos = dados_json['grupos']
    resultados = {}

    print(f"Iniciando calibração para {len(grupos)} grupos")

    for nome_grupo, dados_grupo in grupos.items():

        try:
            # Extrair número do grupo (ex: "grupo_1" -> 1)
            numero_grupo = nome_grupo.split('_')[1]

            # Processar este grupo
            resultado_grupo = processar_grupo_individual(
                dados_grupo, numero_grupo, saida_param, saida_thetas,
                n_ciclos, metodo_fscores
            )

            resultados[nome_grupo] = resultado_grupo

        except Exception as e:
            print(f"Erro em {nome_grupo}: {str(e)}")
            resultados[nome_grupo] = {'status': 'erro', 'erro': str(e)}

    return resultados


def processar_grupo_individual(dados_grupo, numero_grupo, saida_param, saida_thetas, n_ciclos, metodo_fscores):

    pandas2ri.activate()

    indices_questoes = dados_grupo['indices_questoes']
    respostas_alunos = np.array(dados_grupo['respostas_alunos'])

    # Converter dados para R
    converter_para_r(respostas_alunos.tolist(), numero_grupo)

    # 1. Treinar modelo mirt
    ro(f'''
    modelo_{numero_grupo} <- mirt(
      data = dados_{numero_grupo},
      model = 1,
      itemtype = "3PL",
      quadpts = 20,
      SE = TRUE,
      method = "EM",
      optimizer = "BFGS",
      technical = list(
        NCYCLES = {n_ciclos},
        message = TRUE
      ),
      theta_lim = c(-4, 4)
    )
    ''')

    # 2. Extrair parâmetros a, b, c
    parametros = ro(f'''
    parametros_{numero_grupo} <- coef(modelo_{numero_grupo}, IRTpars = TRUE, simplify = TRUE)
    parametros_{numero_grupo}$items
    ''')

    # 3. Estimar habilidades
    ro(f'''
    theta_eap_{numero_grupo} <- fscores(modelo_{numero_grupo}, method = "{metodo_fscores}", full.scores.SE = TRUE)
    theta_df_{numero_grupo} <- as.data.frame(theta_eap_{numero_grupo})
    colnames(theta_df_{numero_grupo}) <- c("F1", "SE.F1")
    
    theta_df_{numero_grupo}$IC_lower <- theta_df_{numero_grupo}$F1 - 1.96 * theta_df_{numero_grupo}$SE.F1
    theta_df_{numero_grupo}$IC_upper <- theta_df_{numero_grupo}$F1 + 1.96 * theta_df_{numero_grupo}$SE.F1
    ''')

    # 4. Converter habilidades para Python
    theta_df_r = globalenv[f'theta_df_{numero_grupo}']
    theta_df_python = pandas2ri.rpy2py(theta_df_r)
    thetas = np.array(theta_df_python['F1'])

    # 5. Calcular log-verossimilhança por item manualmente
    loglik_por_item = []
    for i in range(len(indices_questoes)):
        a = float(parametros[i, 0])
        b = float(parametros[i, 1])
        c = float(parametros[i, 2]) if parametros.shape[1] > 2 else 0.0
        respostas = respostas_alunos[:, i]

        p = c + (1 - c) / (1 + np.exp(-1.7 * a * (thetas - b)))
        p = np.clip(p, 1e-6, 1 - 1e-6)  # evitar log(0)

        ll = np.sum(respostas * np.log(p) + (1 - respostas) * np.log(1 - p))
        loglik_por_item.append(ll)

    # 6. Salvar parâmetros + log-verossimilhança em TXT
    caminho_param_txt = f"{saida_param}/grupo_{numero_grupo}_parametros.txt"
    with open(caminho_param_txt, 'w', encoding='utf-8') as f:
        f.write(
            "indice_questao\tparametro_a\tparametro_b\tparametro_c\tlog_verossimilhanca\n")
        for i, indice in enumerate(indices_questoes):
            a = float(parametros[i, 0])
            b = float(parametros[i, 1])
            c = float(parametros[i, 2]) if parametros.shape[1] > 2 else 0.0
            loglik = loglik_por_item[i]
            f.write(f"{indice}\t{a:.6f}\t{b:.6f}\t{c:.6f}\t{loglik:.6f}\n")

    # 7. Salvar parâmetros em JSON
    caminho_param_json = f"{saida_param}/grupo_{numero_grupo}_parametros.json"
    parametros_por_questao = []
    for i, indice in enumerate(indices_questoes):
        questao_dict = {
            'i': indice,
            'a': float(parametros[i, 0]),
            'b': float(parametros[i, 1]),
            'c': float(parametros[i, 2]) if parametros.shape[1] > 2 else 0.0,
            'log_ver': loglik_por_item[i]
        }
        parametros_por_questao.append(questao_dict)

    parametros_dict = {
        'indices_questoes': indices_questoes,
        'parametros_por_questao': parametros_por_questao,
        'estatisticas_modelo': {
            'numero_itens': len(indices_questoes),
            'numero_alunos': len(respostas_alunos)
        }
    }

    with open(caminho_param_json, 'w', encoding='utf-8') as f:
        json.dump(parametros_dict, f, indent=2, ensure_ascii=False)

    # 8. Salvar habilidades em TXT
    caminho_theta_txt = f"{saida_thetas}/grupo_{numero_grupo}_habilidades.txt"
    ro(f'''
    write.table(theta_df_{numero_grupo}, "{caminho_theta_txt}", 
                sep = "\t", quote = FALSE, row.names = TRUE)
    ''')

    # 9. Salvar habilidades em JSON
    caminho_theta_json = f"{saida_thetas}/grupo_{numero_grupo}_habilidades.json"
    habilidades_dict = {
        'estatisticas': {
            'media': float(theta_df_python['F1'].mean()),
            'desvio_padrao': float(theta_df_python['F1'].std()),
            'minimo': float(theta_df_python['F1'].min()),
            'maximo': float(theta_df_python['F1'].max()),
            'erro_medio': float(theta_df_python['SE.F1'].mean())
        },
        'habilidades': theta_df_python.to_dict('records')
    }

    with open(caminho_theta_json, 'w', encoding='utf-8') as f:
        json.dump(habilidades_dict, f, indent=2, ensure_ascii=False)

    # 10. Retornar resultados
    return {
        'status': 'sucesso',
        'parametros_txt': caminho_param_txt,
        'parametros_json': caminho_param_json,
        'habilidades_txt': caminho_theta_txt,
        'habilidades_json': caminho_theta_json,
        'n_itens': len(indices_questoes),
        'n_alunos': len(respostas_alunos),
        'estatisticas_habilidades': habilidades_dict['estatisticas'],
        'parametros_por_questao': parametros_por_questao
    }


def converter_para_r(respostas_alunos, numero_grupo):

    # Criar arquivo temporário
    temp_file = f"temp_grupo_{numero_grupo}.txt"

    with open(temp_file, 'w', encoding='utf-8') as f:
        for respostas in respostas_alunos:
            linha = ' '.join(str(resposta) for resposta in respostas)
            f.write(linha + '\n')

    # Ler no R
    ro(f'''
    dados_{numero_grupo} <- read.table("{temp_file}", header = FALSE)
    dados_{numero_grupo} <- as.data.frame(dados_{numero_grupo})
    ''')

    # Remover arquivo temporário
    os.unlink(temp_file)

    return globalenv[f'dados_{numero_grupo}']
