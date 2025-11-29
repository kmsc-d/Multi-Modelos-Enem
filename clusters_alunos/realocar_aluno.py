import json
import copy
import os
from datetime import datetime


def analisar_realocacoes(caminho_grupos, aluno):

    try:
        # Carregar os dados do JSON
        with open(caminho_grupos, 'r', encoding='utf-8') as f:
            dados = json.load(f)

        grupos = dados.get("grupos", {})

        # Encontrar o grupo atual do aluno
        grupo_atual = None
        for nome_grupo, info in grupos.items():
            if aluno in info["alunos"]:
                grupo_atual = nome_grupo
                break

        if grupo_atual is None:
            return {
                "aluno": aluno,
                "erro": f"Aluno {aluno} não encontrado em nenhum grupo",
                "grupo_atual": None,
                "grupos_alternativos": []
            }

        # Encontrar grupos alternativos
        grupos_alternativos = [g for g in grupos.keys() if g != grupo_atual]

        resultado = {
            "aluno": aluno,
            "grupo_atual": grupo_atual,
            "grupos_alternativos": grupos_alternativos
        }

        return resultado

    except FileNotFoundError:
        return {
            "aluno": aluno,
            "erro": f"Arquivo {caminho_grupos} não encontrado",
            "grupo_atual": None,
            "grupos_alternativos": []
        }
    except json.JSONDecodeError:
        return {
            "aluno": aluno,
            "erro": f"Erro ao ler o arquivo JSON {caminho_grupos}",
            "grupo_atual": None,
            "grupos_alternativos": []
        }


def copiar_aluno_para_grupos(caminho_grupos, caminho_respostas, aluno, caminho_temp):

    pasta_temp = caminho_temp
    os.makedirs(pasta_temp, exist_ok=True)

    # Limpar pasta temporária
    for arquivo in os.listdir(pasta_temp):
        caminho_arquivo = os.path.join(pasta_temp, arquivo)
        if os.path.isfile(caminho_arquivo):
            os.remove(caminho_arquivo)

    # 1. Analisar grupos possíveis
    resultado = analisar_realocacoes(caminho_grupos, aluno)

    if "erro" in resultado:
        print(f"Erro na análise: {resultado['erro']}")
        return None

    grupo_original = resultado["grupo_atual"]
    grupos_possiveis = resultado["grupos_alternativos"]

    # 2. Carregar ambos os arquivos originais
    with open(caminho_grupos, 'r', encoding='utf-8') as f:
        dados_grupos_originais = json.load(f)

    with open(caminho_respostas, 'r', encoding='utf-8') as f:
        dados_respostas_originais = json.load(f)

    # 3. Encontrar informações do aluno nos dados originais
    grupo_origem_grupos = dados_grupos_originais["grupos"][grupo_original]
    grupo_origem_respostas = dados_respostas_originais["grupos"][grupo_original]

    # Encontrar posição do aluno no grupo origem
    posicao_origem = grupo_origem_grupos["alunos"].index(aluno)

    # Extrair respostas do aluno para todas as questões
    respostas_aluno = []
    if posicao_origem < len(grupo_origem_respostas["respostas_alunos"]):
        respostas_aluno = grupo_origem_respostas["respostas_alunos"][posicao_origem]

    resultados = []

    # 4. Para cada grupo possível, criar uma versão onde o aluno foi MOVIDO
    for grupo_destino in grupos_possiveis:

        # Fazer cópias dos originais para cada versão
        dados_grupos_temp = copy.deepcopy(dados_grupos_originais)
        dados_respostas_temp = copy.deepcopy(dados_respostas_originais)

        sucesso = copiar_aluno_para_grupo(
            dados_grupos_temp,
            dados_respostas_temp,
            aluno,
            grupo_original,
            grupo_destino,
            respostas_aluno,
            posicao_origem
        )

        if sucesso:

            nome_arquivo_grupos = os.path.basename(caminho_grupos).replace(
                '.json', f'_com_aluno_{aluno}_no_{grupo_destino}.json')

            caminho_grupos_modificado = os.path.join(
                pasta_temp, nome_arquivo_grupos)
            with open(caminho_grupos_modificado, 'w', encoding='utf-8') as f:
                json.dump(dados_grupos_temp, f, indent=2, ensure_ascii=False)

            nome_arquivo_respostas = os.path.basename(caminho_respostas).replace(
                '.json', f'_com_aluno_{aluno}_no_{grupo_destino}.json')
            caminho_respostas_modificado = os.path.join(
                pasta_temp, nome_arquivo_respostas)

            with open(caminho_respostas_modificado, 'w', encoding='utf-8') as f:
                json.dump(dados_respostas_temp, f,
                          indent=2, ensure_ascii=False)

            # Coletar resultados
            resultado_grupo = {
                "aluno": aluno,
                "grupo_destino": grupo_destino,
                "arquivo_grupos": caminho_grupos_modificado,
                "arquivo_respostas": caminho_respostas_modificado,
                "tamanho_original_origem": len(dados_grupos_originais["grupos"][grupo_original]["alunos"]),
                "tamanho_novo_origem": len(dados_grupos_temp["grupos"][grupo_original]["alunos"]),
                "tamanho_original_destino": len(dados_grupos_originais["grupos"][grupo_destino]["alunos"]),
                "tamanho_novo_destino": len(dados_grupos_temp["grupos"][grupo_destino]["alunos"])
            }

            resultados.append(resultado_grupo)
        else:
            print(f"Falha ao mover aluno {aluno} para {grupo_destino}")

    return resultados


def copiar_aluno_para_grupo(dados_grupos, dados_respostas, aluno, grupo_origem, grupo_destino, respostas_aluno, posicao_origem):

    try:
        # A. REMOVER DO GRUPO ORIGEM

        # 1. Remover do arquivo de grupos (grupos_sortidos.json) - usa "alunos"
        grupo_orig_grupos = dados_grupos["grupos"][grupo_origem]
        grupo_orig_grupos["alunos"].remove(aluno)
        grupo_orig_grupos["quantidade_alunos"] = len(
            grupo_orig_grupos["alunos"])

        # 2. Remover do arquivo de respostas (respostas_por_grupo.json) - usa "alunos_ids"
        grupo_orig_respostas = dados_respostas["grupos"][grupo_origem]

        # Remover o aluno de alunos_ids
        # CORREÇÃO: remover de alunos_ids também
        grupo_orig_respostas["alunos_ids"].remove(aluno)

        # Remover as respostas do aluno
        if posicao_origem < len(grupo_orig_respostas["respostas_alunos"]):
            grupo_orig_respostas["respostas_alunos"].pop(posicao_origem)

        # Atualizar quantidade de alunos
        grupo_orig_respostas["quantidade_alunos"] = len(
            grupo_orig_respostas["respostas_alunos"])

        # B. ADICIONAR NO GRUPO DESTINO

        # 1. Adicionar no arquivo de grupos (grupos_sortidos.json) - usa "alunos"
        grupo_dest_grupos = dados_grupos["grupos"][grupo_destino]

        # Encontrar posição correta para manter ordem crescente
        nova_posicao_grupos = 0
        for i, aluno_id in enumerate(grupo_dest_grupos["alunos"]):
            if aluno > aluno_id:
                nova_posicao_grupos = i + 1
            else:
                break

        # Inserir aluno na posição correta
        grupo_dest_grupos["alunos"].insert(nova_posicao_grupos, aluno)
        grupo_dest_grupos["quantidade_alunos"] = len(
            grupo_dest_grupos["alunos"])

        # 2. Adicionar no arquivo de respostas (respostas_por_grupo.json) - usa "alunos_ids"
        grupo_dest_respostas = dados_respostas["grupos"][grupo_destino]

        # Encontrar posição correta para alunos_ids
        nova_posicao_alunos_ids = 0
        # CORREÇÃO: usar alunos_ids aqui
        for i, aluno_id in enumerate(grupo_dest_respostas["alunos_ids"]):
            if aluno > aluno_id:
                nova_posicao_alunos_ids = i + 1
            else:
                break

        # Inserir aluno em alunos_ids na posição correta
        grupo_dest_respostas["alunos_ids"].insert(
            nova_posicao_alunos_ids, aluno)  # CORREÇÃO: adicionar em alunos_ids

        # Encontrar posição correta para as respostas (deve ser a mesma de alunos_ids)
        nova_posicao_respostas = nova_posicao_alunos_ids  # CORREÇÃO: usar mesma posição

        # Inserir respostas do aluno na posição correta
        grupo_dest_respostas["respostas_alunos"].insert(
            nova_posicao_respostas, respostas_aluno)

        # Atualizar quantidade de alunos
        grupo_dest_respostas["quantidade_alunos"] = len(
            grupo_dest_respostas["respostas_alunos"])

        return True

    except Exception as e:
        print(f"Erro ao mover aluno {aluno} para {grupo_destino}: {e}")
        import traceback
        traceback.print_exc()
        return False
