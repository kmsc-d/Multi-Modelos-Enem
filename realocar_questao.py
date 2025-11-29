import json
import copy
import os


def substituir_arquivos_grupo_rename(temp_path, caminho_grupos, j, grupo_temp):

    # Arquivos na pasta temp
    arquivo_grupos_temp = os.path.join(
        temp_path, f"grupos_sortidos_com_{j}_no_{grupo_temp}.json")
    arquivo_respostas_temp = os.path.join(
        temp_path, f"respostas_por_grupo_com_{j}_no_{grupo_temp}.json")

    # Arquivos na pasta destino
    arquivo_grupos_destino = os.path.join(
        caminho_grupos, "grupos_sortidos.json")
    arquivo_respostas_destino = os.path.join(
        caminho_grupos, "respostas_por_grupo.json")

    # Verificar se os arquivos temporários existem
    if not all(os.path.exists(arquivo) for arquivo in [arquivo_grupos_temp, arquivo_respostas_temp]):
        print("Arquivos temporários não encontrados")
        return False

    try:
        # Remover arquivos antigos
        for arquivo in [arquivo_grupos_destino, arquivo_respostas_destino]:
            if os.path.exists(arquivo):
                os.remove(arquivo)

        # Mover e renomear arquivos
        os.rename(arquivo_grupos_temp, arquivo_grupos_destino)
        os.rename(arquivo_respostas_temp, arquivo_respostas_destino)

        return True

    except Exception as e:
        print(f"Erro ao mover arquivos: {e}")
        return False


def analisar_realocacoes(caminho_grupos, questao):

    try:
        # Carregar os dados do JSON
        with open(caminho_grupos, 'r', encoding='utf-8') as f:
            dados = json.load(f)

        grupos = dados.get("grupos", {})

        # Encontrar o grupo atual da questão
        grupo_atual = None
        for nome_grupo, info in grupos.items():
            if questao in info["itens"]:
                grupo_atual = nome_grupo
                break

        if grupo_atual is None:
            return {
                "questao": questao,
                "erro": f"Questão {questao} não encontrada em nenhum grupo",
                "grupo_atual": None,
                "grupos_alternativos": []
            }

        # Encontrar grupos alternativos
        grupos_alternativos = [g for g in grupos.keys() if g != grupo_atual]

        resultado = {
            "questao": questao,
            "grupo_atual": grupo_atual,
            "grupos_alternativos": grupos_alternativos
        }

        return resultado

    except FileNotFoundError:
        return {
            "questao": questao,
            "erro": f"Arquivo {caminho_grupos} não encontrado",
            "grupo_atual": None,
            "grupos_alternativos": []
        }
    except json.JSONDecodeError:
        return {
            "questao": questao,
            "erro": f"Erro ao ler o arquivo JSON {caminho_grupos}",
            "grupo_atual": None,
            "grupos_alternativos": []
        }


def copiar_questao_para_grupo_n(caminho_grupos, caminho_respostas, caminho_temp, questao, grupo_original, grupo_destino):
    pasta_temp = caminho_temp
    os.makedirs(pasta_temp, exist_ok=True)

    for arquivo in os.listdir(pasta_temp):
        caminho_arquivo = os.path.join(pasta_temp, arquivo)
        if os.path.isfile(caminho_arquivo):
            os.remove(caminho_arquivo)

    with open(caminho_grupos, 'r', encoding='utf-8') as f:
        dados_grupos_originais = json.load(f)

    with open(caminho_respostas, 'r', encoding='utf-8') as f:
        dados_respostas_originais = json.load(f)

    grupo_origem_grupos = dados_grupos_originais["grupos"][grupo_original]
    grupo_origem_respostas = dados_respostas_originais["grupos"][grupo_original]

    posicao_origem = grupo_origem_grupos["itens"].index(questao)

    respostas_questao = []
    for aluno_respostas in grupo_origem_respostas["respostas_alunos"]:
        if posicao_origem < len(aluno_respostas):
            respostas_questao.append(aluno_respostas[posicao_origem])
        else:
            respostas_questao.append(-1)  # Valor padrão se não existir

    resultados = []

    dados_grupos_temp = copy.deepcopy(dados_grupos_originais)
    dados_respostas_temp = copy.deepcopy(dados_respostas_originais)

    sucesso = copiar_questao_para_grupo(
        dados_grupos_temp,
        dados_respostas_temp,
        questao,
        grupo_original,
        grupo_destino,
        respostas_questao,
        posicao_origem
    )

    if sucesso:
        nome_arquivo_grupos = os.path.basename(caminho_grupos).replace(
            '.json', f'_com_{questao}_no_{grupo_destino}.json')

        caminho_grupos_modificado = os.path.join(
            pasta_temp, nome_arquivo_grupos)

        with open(caminho_grupos_modificado, 'w', encoding='utf-8') as f:
            json.dump(dados_grupos_temp, f, indent=2, ensure_ascii=False)

        nome_arquivo_respostas = os.path.basename(caminho_respostas).replace(
            '.json', f'_com_{questao}_no_{grupo_destino}.json')

        caminho_respostas_modificado = os.path.join(
            pasta_temp, nome_arquivo_respostas)

        with open(caminho_respostas_modificado, 'w', encoding='utf-8') as f:
            json.dump(dados_respostas_temp, f, indent=2, ensure_ascii=False)

        resultado_grupo = {
            "grupo_destino": grupo_destino,
            "arquivo_grupos": caminho_grupos_modificado,
            "arquivo_respostas": caminho_respostas_modificado,
            "tamanho_original_origem": len(dados_grupos_originais["grupos"][grupo_original]["itens"]),
            "tamanho_novo_origem": len(dados_grupos_temp["grupos"][grupo_original]["itens"]),
            "tamanho_original_destino": len(dados_grupos_originais["grupos"][grupo_destino]["itens"]),
            "tamanho_novo_destino": len(dados_grupos_temp["grupos"][grupo_destino]["itens"])
        }

        resultados.append(resultado_grupo)

    return resultados


def copiar_questao_para_grupos(caminho_grupos, caminho_respostas, questao, caminho_temp):

    pasta_temp = caminho_temp
    os.makedirs(pasta_temp, exist_ok=True)

    for arquivo in os.listdir(pasta_temp):
        caminho_arquivo = os.path.join(pasta_temp, arquivo)
        if os.path.isfile(caminho_arquivo):
            os.remove(caminho_arquivo)

    # 1. Analisar grupos possíveis
    resultado = analisar_realocacoes(caminho_grupos, questao)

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

    # 3. Encontrar informações da questão nos dados originais
    grupo_origem_grupos = dados_grupos_originais["grupos"][grupo_original]
    grupo_origem_respostas = dados_respostas_originais["grupos"][grupo_original]

    # Encontrar posição da questão no grupo origem
    posicao_origem = grupo_origem_grupos["itens"].index(questao)

    # Extrair respostas da questão para todos os alunos
    respostas_questao = []
    for aluno_respostas in grupo_origem_respostas["respostas_alunos"]:
        if posicao_origem < len(aluno_respostas):
            respostas_questao.append(aluno_respostas[posicao_origem])
        else:
            respostas_questao.append(-1)  # Valor padrão se não existir

    resultados = []

    # 4. Para cada grupo possível, criar uma versão onde a questão foi MOVIDA
    for grupo_destino in grupos_possiveis:

        # Fazer cópias dos originais para cada versão
        dados_grupos_temp = copy.deepcopy(dados_grupos_originais)
        dados_respostas_temp = copy.deepcopy(dados_respostas_originais)

        sucesso = copiar_questao_para_grupo(
            dados_grupos_temp,
            dados_respostas_temp,
            questao,
            grupo_original,
            grupo_destino,
            respostas_questao,
            posicao_origem
        )

        if sucesso:

            nome_arquivo_grupos = os.path.basename(caminho_grupos).replace(
                '.json', f'_com_{questao}_no_{grupo_destino}.json')

            caminho_grupos_modificado = os.path.join(
                pasta_temp, nome_arquivo_grupos)
            with open(caminho_grupos_modificado, 'w', encoding='utf-8') as f:
                json.dump(dados_grupos_temp, f, indent=2, ensure_ascii=False)

            nome_arquivo_respostas = os.path.basename(caminho_respostas).replace(
                '.json', f'_com_{questao}_no_{grupo_destino}.json')
            caminho_respostas_modificado = os.path.join(
                pasta_temp, nome_arquivo_respostas)

            with open(caminho_respostas_modificado, 'w', encoding='utf-8') as f:
                json.dump(dados_respostas_temp, f,
                          indent=2, ensure_ascii=False)

            # Coletar resultados
            resultado_grupo = {
                "grupo_destino": grupo_destino,
                "arquivo_grupos": caminho_grupos_modificado,
                "arquivo_respostas": caminho_respostas_modificado,
                "tamanho_original_origem": len(dados_grupos_originais["grupos"][grupo_original]["itens"]),
                "tamanho_novo_origem": len(dados_grupos_temp["grupos"][grupo_original]["itens"]),
                "tamanho_original_destino": len(dados_grupos_originais["grupos"][grupo_destino]["itens"]),
                "tamanho_novo_destino": len(dados_grupos_temp["grupos"][grupo_destino]["itens"])
            }

            resultados.append(resultado_grupo)
        else:
            print(f"Falha ao mover para {grupo_destino}")

    return resultados


def copiar_questao_para_grupo(dados_grupos, dados_respostas, questao, grupo_origem, grupo_destino, respostas_questao, posicao_origem):

    try:
        # A. REMOVER DO GRUPO ORIGEM

        # 1. Remover do arquivo de grupos (grupos_sortidos.json)
        grupo_orig_grupos = dados_grupos["grupos"][grupo_origem]
        grupo_orig_grupos["itens"].remove(questao)
        grupo_orig_grupos["quantidade_itens"] = len(grupo_orig_grupos["itens"])

        # 2. Remover do arquivo de respostas (respostas_por_grupo.json)
        grupo_orig_respostas = dados_respostas["grupos"][grupo_origem]

        # Remover o índice
        grupo_orig_respostas["indices_questoes"].remove(questao)

        # Remover as respostas de TODOS os alunos
        for aluno_respostas in grupo_orig_respostas["respostas_alunos"]:
            if posicao_origem < len(aluno_respostas):
                aluno_respostas.pop(posicao_origem)

        # Atualizar quantidade
        grupo_orig_respostas["quantidade_questoes"] = len(
            grupo_orig_respostas["indices_questoes"])

        # B. ADICIONAR NO GRUPO DESTINO

        # 1. Adicionar no arquivo de grupos (grupos_sortidos.json)
        grupo_dest_grupos = dados_grupos["grupos"][grupo_destino]

        # Encontrar posição correta para manter ordem crescente
        nova_posicao_grupos = 0
        for i, idx in enumerate(grupo_dest_grupos["itens"]):
            if questao > idx:
                nova_posicao_grupos = i + 1
            else:
                break

        # Inserir questão na posição correta
        grupo_dest_grupos["itens"].insert(nova_posicao_grupos, questao)
        grupo_dest_grupos["quantidade_itens"] = len(grupo_dest_grupos["itens"])

        # 2. Adicionar no arquivo de respostas (respostas_por_grupo.json)
        grupo_dest_respostas = dados_respostas["grupos"][grupo_destino]

        # Encontrar posição correta para o índice
        nova_posicao_respostas = 0
        for i, idx in enumerate(grupo_dest_respostas["indices_questoes"]):
            if questao > idx:
                nova_posicao_respostas = i + 1
            else:
                break

        # Inserir o índice
        grupo_dest_respostas["indices_questoes"].insert(
            nova_posicao_respostas, questao)

        # Inserir respostas para todos os alunos
        for i, aluno_respostas in enumerate(grupo_dest_respostas["respostas_alunos"]):
            if i < len(respostas_questao):
                aluno_respostas.insert(
                    nova_posicao_respostas, respostas_questao[i])
            else:
                aluno_respostas.insert(nova_posicao_respostas, -1)

        # Atualizar quantidade
        grupo_dest_respostas["quantidade_questoes"] = len(
            grupo_dest_respostas["indices_questoes"])

        return True

    except Exception as e:
        print(f"Erro ao mover para {grupo_destino}: {e}")
        import traceback
        traceback.print_exc()
        return False
