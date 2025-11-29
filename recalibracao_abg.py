from rpy2.robjects import r as ro
from rpy2.robjects import globalenv
from rpy2.robjects import FloatVector
from rpy2.robjects.packages import importr
from rpy2.robjects import pandas2ri
import json
import numpy as np
import pandas as pd

# Ativar conversões
pandas2ri.activate()

# Carregar pacotes R
mirt = importr('mirt')
base = importr('base')


def preparar_dados_para_recalibracao(arquivo_respostas, arquivo_thetas, grupo, j):

    # Carregar respostas
    with open(arquivo_respostas, 'r', encoding='utf-8') as f:
        dados_respostas = json.load(f)

    # Carregar thetas
    with open(arquivo_thetas, 'r', encoding='utf-8') as f:
        dados_thetas = json.load(f)

    thetas = np.array([aluno['F1'] for aluno in dados_thetas['habilidades']])

    # Acessar respostas do grupo
    grupo_key = dados_respostas['grupos'][grupo]
    respostas_array = np.array(grupo_key['respostas_alunos'])

    # OBTER OS ÍNDICES DAS QUESTÕES DO GRUPO
    indices_questoes = grupo_key['indices_questoes']

    # VERIFICAR SE A QUESTÃO j PERTENCE AO GRUPO E OBTER ÍNDICE LOCAL
    if j not in indices_questoes:
        raise ValueError(
            f"Questao {j} não pertence ao {grupo}. Questoes disponiveis: {indices_questoes}")

    indice_local = indices_questoes.index(j)

    # Converter para DataFrame do R
    dados_r = pandas2ri.py2rpy(pd.DataFrame(respostas_array))

    return dados_r, thetas, indice_local


def estimar_parametros_glm_thetas_fixos_item_especifico(dados_r, thetas_fixos, item_index):

    # Converter para numpy para verificar shape
    dados_np = np.array(dados_r)

    # Obter dinamicamente o número de questões do grupo
    # Matriz transposta (questões × alunos)
    if dados_np.shape[0] < dados_np.shape[1]:
        # Número de linhas = número de questões no grupo
        n_questoes_grupo = dados_np.shape[0]
        dados_para_r = dados_np.T  # Transpor para (alunos × questões)
    else:  # Matriz normal (alunos × questões)
        # Número de colunas = número de questões no grupo
        n_questoes_grupo = dados_np.shape[1]
        dados_para_r = dados_np

    globalenv['dados_temp'] = ro.matrix(
        dados_para_r, nrow=dados_para_r.shape[0], ncol=dados_para_r.shape[1])
    globalenv['thetas_fixos'] = FloatVector(thetas_fixos.flatten())
    globalenv['item_index'] = item_index
    globalenv['n_questoes_grupo'] = n_questoes_grupo  # Passar para R

    ro('''
    # Configurar encoding para UTF-8
    Sys.setlocale("LC_ALL", "pt_BR.UTF-8")
    options(encoding = "UTF-8")

    # Funcao para estimar parametros 3PL via GLM com thetas fixos para UM item
    estimar_parametros_3pl_glm_item_especifico <- function(dados, thetas, item_idx, n_questoes_grupo) {
      
      # Verificaçao final no R - baseada no numero real de questoes do grupo
      if (item_idx > n_questoes_grupo) {
        stop(paste("ERRO: Indice do item", item_idx, "maior que numero de questoes do grupo", n_questoes_grupo))
      }
      if (item_idx > ncol(dados)) {
        stop(paste("ERRO: Indice do item", item_idx, "maior que numero de colunas", ncol(dados)))
      }
      
      # Inicializar matriz de parametros (a, d, g) - apenas para o item especifico
      parametros <- matrix(NA, nrow = 1, ncol = 3)
      colnames(parametros) <- c("a", "d", "g")
      
      respostas <- as.numeric(dados[, item_idx])
      
      # Funcao de verossimilhanca para modelo 3PL usando parametro d
      funcao_verossimilhanca <- function(params) {
        a <- params[1]
        d <- params[2]  # parametro d do mirt (intercepto)
        g <- params[3]
        
        # Evitar valores inválidos
        a <- max(a, 0.1)
        g <- max(min(g, 0.4), 0)
        
        # Probabilidade do modelo 3PL usando d
        z <- a * thetas + d
        p <- g + (1 - g) * plogis(z)
        
        # Estabilizar probabilidades
        p <- pmin(pmax(p, 1e-10), 1-1e-10)
        
        # Verossimilhanca logaritmica
        ll <- sum(respostas * log(p) + (1 - respostas) * log(1 - p))
        return(-ll)
      }
      
      # Valores iniciais
      inicio <- c(1.0, 0.0, 0.2)
      
      tryCatch({
        resultado <- optim(
          par = inicio, 
          fn = funcao_verossimilhanca,
          method = "L-BFGS-B",
          lower = c(0.1, -6, 0),
          upper = c(3, 6, 0.4),
          control = list(maxit = 1000)
        )
        
        if (resultado$convergence == 0) {
          parametros[1, ] <- resultado$par
        } else {
          warning(paste("Item", item_idx, "nao convergiu. Usando valores iniciais."))
          parametros[1, ] <- inicio
        }
      }, error = function(e) {
        warning(paste("Erro no item", item_idx, ":", e$message, "Usando valores iniciais."))
        parametros[1, ] <- inicio
      })
      
      return(parametros)
    }
    
    parametros_estimados <- estimar_parametros_3pl_glm_item_especifico(dados_temp, thetas_fixos, item_index, n_questoes_grupo)
    ''')

    # Obter a matriz de parâmetros do R
    parametros_r = ro('parametros_estimados')

    # Converter para numpy array
    parametros_array = np.array(parametros_r).flatten()

    return parametros_array


def calcular_log_verossimilhanca(dados_r, thetas, a, d, g, item_index):
    """
    Calcula a log-verossimilhança para questão j - matriz transposta
    """
    # Converter dados para numpy
    dados_np = np.array(dados_r)

    # A matriz está transposta: (45, 10000) em vez de (10000, 45)
    # Precisamos extrair a linha correta (questão) e usar como coluna
    respostas = dados_np[item_index, :]  # Extrai a linha da questão j

    # Thetas de todos os alunos (10000)
    thetas_flat = thetas.flatten()

    # Agora as dimensões devem ser compatíveis: 10000 respostas vs 10000 thetas
    if len(respostas) != len(thetas_flat):
        n = min(len(respostas), len(thetas_flat))
        respostas = respostas[:n]
        thetas_flat = thetas_flat[:n]

    # Calcular probabilidades
    z = a * thetas_flat + d
    p = g + (1 - g) / (1 + np.exp(-z))
    p = np.clip(p, 1e-10, 1 - 1e-10)

    # Calcular log-verossimilhança
    log_ver_questao_j = np.sum(
        respostas * np.log(p) +
        (1 - respostas) * np.log(1 - p)
    )

    return log_ver_questao_j


def recalibrar_item_mirt(caminho_arquivo_temp, caminho_thetas, grupo, j):
    """
    Recalibra apenas um item usando estimação GLM com thetas fixos
    """
    dados_r, thetas, indice_local = preparar_dados_para_recalibracao(
        caminho_arquivo_temp,
        caminho_thetas,
        grupo,
        j
    )

    item_index_r = indice_local + 1

    # Estimar parâmetros apenas para o item específico usando GLM
    parametros_item = estimar_parametros_glm_thetas_fixos_item_especifico(
        dados_r=dados_r,
        thetas_fixos=thetas,
        item_index=item_index_r
    )

    # Extrair os parâmetros estimados
    a_estimado = parametros_item[0]  # parâmetro a (discriminação)
    d_estimado = parametros_item[1]  # parâmetro d (intercepto)
    g_estimado = parametros_item[2]  # parâmetro g (acerto ao acaso)

    # Converter parâmetro d para b (dificuldade) usando a relação: b = -d/a
    if abs(a_estimado) > 1e-10:  # Evitar divisão por zero
        b_estimado = -d_estimado / a_estimado
    else:
        b_estimado = 0.0

    # Calcular a verossimilhança logarítmica
    log_ver = calcular_log_verossimilhanca(
        # Usar índice local aqui
        dados_r, thetas, a_estimado, d_estimado, g_estimado, indice_local
    )

    """log_ver = 0"""

    parametros = {
        'indice_questao': j,
        'parametro_a': float(a_estimado),
        'parametro_b': float(b_estimado),
        'parametro_c': float(g_estimado),
        'parametro_d': float(d_estimado),
        'log_verossimilhanca': float(log_ver)
    }

    return parametros
