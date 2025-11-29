import random
import os
import glob
import json
from datetime import datetime


def criar_grupos_aleatorios(total_itens, num_grupos):
    """Cria grupos aleatórios com distribuição uniforme"""
    numeros = list(range(total_itens))
    random.shuffle(numeros)

    grupos = {f"grupo_{i+1}": [] for i in range(num_grupos)}

    for i, numero in enumerate(numeros):
        grupo_nome = f"grupo_{(i % num_grupos) + 1}"
        grupos[grupo_nome].append(numero)

    # Ordena os grupos para facilitar leitura
    for grupo in grupos.values():
        grupo.sort()

    return grupos


def salvar_grupos(grupos, output_dir):
    """Salva os grupos em arquivo texto"""
    os.makedirs(output_dir, exist_ok=True)

    if os.path.exists(output_dir) and os.listdir(output_dir):
        arquivos_txt = glob.glob(os.path.join(output_dir, "*.txt"))
        for arquivo in arquivos_txt:
            os.remove(arquivo)

    # Arquivo com timestamp para evitar sobrescrita acidental
    grupos_path = os.path.join(output_dir, f"grupos_sortidos.json")

    # Estrutura para JSON
    dados_grupos = {
        "metadata": {
            "data_criacao": datetime.now().isoformat(),
            "total_itens": sum(len(g) for g in grupos.values())
        },
        "grupos": {}
    }

    # Preencher os grupos
    for nome, numeros in grupos.items():
        dados_grupos["grupos"][nome] = {
            "quantidade_itens": len(numeros),
            "itens": numeros
        }

    # Salvar em JSON
    with open(grupos_path, 'w', encoding='utf-8') as f:
        json.dump(dados_grupos, f, indent=2, ensure_ascii=False)

    return grupos_path


def processar_respostas_por_grupo(input_path, grupos, output_dir):
    """Processa o arquivo de respostas binárias baseado nos grupos criados e salva em JSON"""
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            linhas = f.readlines()

        print(f"Total de alunos processados: {len(linhas)}")

        # Estrutura para armazenar todos os dados
        dados_respostas = {
            "metadata": {
                "data_processamento": datetime.now().isoformat(),
                "total_alunos": len(linhas),
                "arquivo_origem": input_path,
                "total_grupos": len(grupos)
            },
            "grupos": {}
        }

        # Processar cada grupo
        for grupo_nome, indices in grupos.items():
            grupo_respostas = []

            for linha_num, linha in enumerate(linhas, 1):
                # Dividir a linha em valores binários (0 e 1)
                valores = linha.strip().split()

                # Verificar se a linha tem pelo menos 175 valores
                if len(valores) < 175:
                    print(
                        f"Aviso: Linha {linha_num} tem apenas {len(valores)} valores")
                    continue

                # Selecionar apenas os valores correspondentes aos índices do grupo
                respostas_grupo = []
                for idx in indices:
                    if idx < len(valores):
                        # Converter para inteiro para economizar espaço
                        respostas_grupo.append(int(valores[idx]))
                    else:
                        # Valor -1 para índice não existente
                        respostas_grupo.append(-1)

                grupo_respostas.append(respostas_grupo)

            # Adicionar grupo aos dados
            dados_respostas["grupos"][grupo_nome] = {
                "quantidade_questoes": len(indices),
                "indices_questoes": indices,
                "respostas_alunos": grupo_respostas,
                "total_alunos_grupo": len(grupo_respostas)
            }

            print(
                f"Grupo {grupo_nome} processado: {len(grupo_respostas)} alunos, {len(indices)} questões")

        # Salvar arquivo JSON único
        output_path = os.path.join(output_dir, "respostas_por_grupo.json")

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(dados_respostas, f, indent=2, ensure_ascii=False)

        print(f"Arquivo JSON criado: {output_path}")
        print(f"Total de grupos salvos: {len(dados_respostas['grupos'])}")

        return True

    except FileNotFoundError:
        print(f"Arquivo de respostas não encontrado: {input_path}")
        return False
    except Exception as e:
        print(f"Erro ao processar respostas: {e}")
        return False
