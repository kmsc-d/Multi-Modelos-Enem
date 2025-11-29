import json
import os


def salvar_resultados_json(output_param_path, iteracao, nome_arquivo="resultados.json"):

    # Dicionário para armazenar todos os resultados
    resultados_completos = {}

    # Percorrer todos os arquivos na pasta de parâmetros
    for arquivo in os.listdir(output_param_path):
        if arquivo.endswith("_parametros.json"):
            try:
                caminho_arquivo = os.path.join(output_param_path, arquivo)

                # Ler o arquivo JSON
                with open(caminho_arquivo, 'r', encoding='utf-8') as f:
                    dados_grupo = json.load(f)

                # Extrair o nome do grupo
                grupo = dados_grupo.get("grupo", "")

                # Extrair apenas os parâmetros a, b e c de cada questão
                parametros_simplificados = []
                for questao in dados_grupo.get("parametros_por_questao", []):
                    parametros_simplificados.append({
                        "indice_questao": questao.get("indice_questao"),
                        "parametro_a": questao.get("parametro_a"),
                        "parametro_b": questao.get("parametro_b"),
                        "parametro_c": questao.get("parametro_c")
                    })

                # Adicionar ao dicionário de resultados (apenas os parâmetros das questões)
                resultados_completos[grupo] = parametros_simplificados

            except (json.JSONDecodeError, KeyError, FileNotFoundError) as e:
                print(f"Erro ao processar arquivo {arquivo}: {e}")
                continue

    # Dados a serem salvos
    dados_salvar = {
        "iteracao": iteracao,
        "resultados": resultados_completos
    }

    # Verificar se o arquivo já existe (mesma lógica da função original)
    if os.path.exists(nome_arquivo):
        try:
            # Carregar dados existentes
            with open(nome_arquivo, 'r', encoding='utf-8') as arquivo:
                dados_existentes = json.load(arquivo)

            # Se já for uma lista, verificar se a iteração já existe
            if isinstance(dados_existentes, list):
                # Verificar se já existe uma entrada com a mesma iteração
                for i, item in enumerate(dados_existentes):
                    if item.get('iteracao') == iteracao:
                        # Substituir a iteração existente
                        dados_existentes[i] = dados_salvar
                        dados_finais = dados_existentes
                        break
                else:
                    # Se não encontrou a iteração, adicionar novo item
                    dados_existentes.append(dados_salvar)
                    dados_finais = dados_existentes
            else:
                # Se for um dicionário único, converter para lista
                if dados_existentes.get('iteracao') == iteracao:
                    dados_finais = [dados_salvar]  # Substituir
                else:
                    dados_finais = [dados_existentes,
                                    dados_salvar]  # Adicionar

        except (json.JSONDecodeError, KeyError) as e:
            print(f"Erro ao ler arquivo existente. Criando novo: {e}")
            dados_finais = [dados_salvar]
    else:
        # Arquivo não existe, criar nova lista
        dados_finais = [dados_salvar]

    # Salvar todos os dados no arquivo
    with open(nome_arquivo, 'w', encoding='utf-8') as arquivo:
        json.dump(dados_finais, arquivo, ensure_ascii=False, indent=2)

    print(f"Resultados da iteração {iteracao} salvos em {nome_arquivo}")
    print(f"Total de grupos processados: {len(resultados_completos)}")
    print(f"Total de execuções no arquivo: {len(dados_finais)}")


def ler_resultados(nome_arquivo="resultados.json"):

    if not os.path.exists(nome_arquivo):
        print(f"Arquivo {nome_arquivo} não encontrado.")
        return None

    try:
        with open(nome_arquivo, 'r', encoding='utf-8') as arquivo:
            dados = json.load(arquivo)

        print(f"Carregados {len(dados)} execuções do arquivo {nome_arquivo}")
        return dados
    except (json.JSONDecodeError, KeyError) as e:
        print(f"Erro ao ler arquivo {nome_arquivo}: {e}")
        return None
