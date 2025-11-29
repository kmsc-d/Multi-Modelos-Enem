import random
import os
import glob
import json
from datetime import datetime


def criar_grupos_aleatorios(n_alunos, n_grupos):
    """Cria grupos aleatórios com distribuição uniforme"""
    numeros = list(range(n_alunos))
    random.shuffle(numeros)

    grupos = {f"grupo_{i+1}": [] for i in range(n_grupos)}

    for i, numero in enumerate(numeros):
        grupo_nome = f"grupo_{(i % n_grupos) + 1}"
        grupos[grupo_nome].append(numero)

    # Ordena os grupos para facilitar leitura
    for grupo in grupos.values():
        grupo.sort()

    return grupos


def salvar_grupos(grupos, output_dir):

    os.makedirs(output_dir, exist_ok=True)

    # Limpar arquivos TXT existentes (mantém a lógica original)
    if os.path.exists(output_dir) and os.listdir(output_dir):
        arquivos_txt = glob.glob(os.path.join(output_dir, "*.txt"))
        for arquivo in arquivos_txt:
            os.remove(arquivo)

    # Arquivo com timestamp para evitar sobrescrita acidental
    grupos_path = os.path.join(output_dir, "grupos_alunos.json")

    # Estrutura para JSON adaptada para alunos
    dados_grupos = {
        "metadata": {
            "data_criacao": datetime.now().isoformat(),
            "total_alunos": sum(len(g) for g in grupos.values())
        },
        "grupos": {}
    }

    # Preencher os grupos com dados dos alunos
    for nome_grupo, alunos in grupos.items():
        dados_grupos["grupos"][nome_grupo] = {
            "quantidade_alunos": len(alunos),
            "alunos": alunos  # Agora contém a lista de alunos
        }

    # Salvar em JSON
    with open(grupos_path, 'w', encoding='utf-8') as f:
        json.dump(dados_grupos, f, indent=2, ensure_ascii=False)

    return grupos_path


def separar_areas(arquivo_entrada, areas):
    # Lê todas as linhas do arquivo
    with open(arquivo_entrada, 'r') as f:
        linhas = f.readlines()

    # Cria um dicionário para armazenar os arquivos de saída
    arquivos_saida = {}

    # Abre os arquivos de saída para escrita
    for area in areas.keys():
        arquivos_saida[area] = open(
            f"C:/Users/Kelvin/Desktop/clusters_materias/clusters_alunos/dados/divididos/{area}.txt", 'w')

    # Processa cada linha
    for i, linha in enumerate(linhas):
        # Remove espaços em branco e quebras de linha
        linha = linha.strip()

        # Divide os valores
        valores = linha.split()

        # Para cada área, extrai os valores correspondentes
        for area, (inicio, fim, quantidade) in areas.items():  # ✅ Mudança aqui
            # Extrai os valores da área atual
            valores_area = valores[inicio:fim]

            # Converte para string e escreve no arquivo correspondente
            linha_area = ' '.join(valores_area)
            arquivos_saida[area].write(linha_area + '\n')

    # Fecha todos os arquivos
    for arquivo in arquivos_saida.values():
        arquivo.close()

    print("Separação concluída!")


def processar_respostas_por_grupo(input_path, grupos, output_dir):

    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            linhas = f.readlines()

        print(f"Total de alunos no arquivo: {len(linhas)}")

        # Estrutura para armazenar todos os dados
        dados_respostas = {
            "metadata": {
                "data_processamento": datetime.now().isoformat(),
                "total_alunos_arquivo": len(linhas),
                "arquivo_origem": input_path,
                "total_grupos": len(grupos)
            },
            "grupos": {}
        }

        # Processar cada grupo
        for grupo_nome, alunos in grupos.items():
            grupo_respostas = []

            # Para cada aluno no grupo, buscar suas respostas
            for aluno_id in alunos:
                # Verificar se o aluno_id existe no arquivo (linha 0 = aluno 0)
                if aluno_id < len(linhas):
                    linha = linhas[aluno_id].strip()

                    # Dividir a linha em valores binários (0 e 1)
                    valores = linha.split()

                    # Verificar se a linha tem valores suficientes
                    if len(valores) < 1:
                        print(f"Aviso: Aluno {aluno_id} não tem respostas")
                        continue

                    # Converter respostas para inteiro
                    respostas_aluno = [int(valor) for valor in valores]

                    # Adicionar as respostas do aluno ao grupo
                    grupo_respostas.append({
                        "aluno_id": aluno_id,
                        "respostas": respostas_aluno
                    })
                else:
                    print(
                        f"Aviso: Aluno {aluno_id} não encontrado no arquivo (arquivo tem {len(linhas)} linhas)")

            # Adicionar grupo aos dados
            dados_respostas["grupos"][grupo_nome] = {
                "quantidade_alunos": len(alunos),
                "alunos_ids": alunos,
                "respostas_alunos": grupo_respostas,
            }

            print(
                f"Grupo {grupo_nome} processado: {len(grupo_respostas)} alunos de {len(alunos)} esperados")

        # Salvar arquivo JSON único
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(
            output_dir, "respostas_alunos_por_grupo.json")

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
