import json
import numpy as np
from scipy.optimize import minimize


def carregar_parametros_questoes(caminho_parametros, grupo):

    with open(caminho_parametros, 'r', encoding='utf-8') as f:
        dados_parametros = json.load(f)

    # Verificar se o grupo corresponde
    if dados_parametros['grupo'] != grupo:
        print(
            f"AVISO: Grupo no arquivo ({dados_parametros['grupo']}) diferente do grupo solicitado ({grupo})")

    return dados_parametros['parametros_por_questao']


def preparar_dados_aluno_individual(arquivo_respostas, grupo, aluno_id):

    # Carregar respostas
    with open(arquivo_respostas, 'r', encoding='utf-8') as f:
        dados_respostas = json.load(f)

    # Acessar grupo específico
    grupo_key = dados_respostas['grupos'][grupo]

    # Verificar se o aluno_id pertence ao grupo
    if aluno_id not in grupo_key['alunos_ids']:
        raise ValueError(
            f"Aluno {aluno_id} não pertence ao {grupo}. Alunos disponíveis: {grupo_key['alunos_ids'][:10]}...")

    # Encontrar as respostas do aluno
    respostas_aluno = None
    for aluno_data in grupo_key['respostas_alunos']:
        if aluno_data['aluno_id'] == aluno_id:
            respostas_aluno = aluno_data['respostas']
            break

    if respostas_aluno is None:
        raise ValueError(
            f"Respostas do aluno {aluno_id} não encontradas no {grupo}")

    return respostas_aluno


def estimar_theta_aluno_individual(arquivo_respostas, arquivo_parametros, grupo, aluno_id):

    # Obter respostas do aluno
    respostas_aluno = preparar_dados_aluno_individual(
        arquivo_respostas, grupo, aluno_id)

    # Carregar parâmetros das questões
    parametros_questoes = carregar_parametros_questoes(
        arquivo_parametros, grupo)

    # Verificar compatibilidade
    if len(respostas_aluno) != len(parametros_questoes):
        print(
            f"AVISO: Número de respostas ({len(respostas_aluno)}) diferente do número de parâmetros ({len(parametros_questoes)})")
        # Usar o menor tamanho
        n = min(len(respostas_aluno), len(parametros_questoes))
        respostas_aluno = respostas_aluno[:n]
        parametros_questoes = parametros_questoes[:n]
        print(f"Usando {n} questões")

    # Extrair parâmetros
    a = [p['parametro_a'] for p in parametros_questoes]
    b = [p['parametro_b'] for p in parametros_questoes]
    g = [p['parametro_c'] for p in parametros_questoes]

    theta, log_ver = estimar_theta_aluno_otimizacao(
        respostas_aluno, a, b, g)

    return {
        'aluno_id': aluno_id,
        'grupo': grupo,
        'theta': theta,
        'log_verossimilhanca': log_ver,
        'numero_questoes_utilizadas': len(respostas_aluno)
    }


def estimar_theta_aluno_otimizacao(respostas_aluno, a, b, g):

    respostas = np.array(respostas_aluno)
    a = np.array(a)
    b = np.array(b)
    g = np.array(g)

    def funcao_verossimilhanca(theta):
        # Calcular probabilidades para todos os itens
        z = a * (theta - b)
        p = g + (1 - g) / (1 + np.exp(-z))
        p = np.clip(p, 1e-10, 1 - 1e-10)

        # Log-verossimilhança
        ll = np.sum(respostas * np.log(p) + (1 - respostas) * np.log(1 - p))
        return -ll  # Negativo para minimização

    # Otimização
    resultado = minimize(
        funcao_verossimilhanca,
        x0=0.0,
        method='L-BFGS-B',
        bounds=[(-4, 4)]
    )

    if resultado.success:
        theta_estimado = resultado.x[0]
        # Calcular log-verossimilhança no ponto ótimo (valor positivo)
        log_ver = -resultado.fun
        return theta_estimado, log_ver
    else:
        print("Otimizacao nao convergiu. Retornando theta = 0, log_ver = -1000000")
        return 0.0, -1000000.0
