import json
import matplotlib.pyplot as plt
import os
import numpy as np


def gerar_graficos_barras_questoes(nome_arquivo_json, pasta_saida):

    # Carregar os dados do JSON
    with open(nome_arquivo_json, 'r', encoding='utf-8') as f:
        dados = json.load(f)

    print(f"Tipo de dados carregado: {type(dados)}")

    # Verificar se é lista ou dicionário e encontrar a última iteração
    if isinstance(dados, list):
        # Se for lista, encontrar a última iteração
        iteracoes = [item["iteracao"] for item in dados if "iteracao" in item]
        if not iteracoes:
            raise ValueError("Nenhuma iteração encontrada no JSON")

        ultima_iteracao = max(iteracoes)
        dados_ultima_iteracao = next(
            item for item in dados if item["iteracao"] == ultima_iteracao)
        resultados = dados_ultima_iteracao["resultados"]

    elif isinstance(dados, dict):
        # Se for dicionário, assumir que é apenas uma iteração
        if "iteracao" in dados:
            ultima_iteracao = dados["iteracao"]
            resultados = dados["resultados"]
        else:
            # Se não tem iteração, usar os dados diretamente
            ultima_iteracao = 0
            resultados = dados
    else:
        raise ValueError("Formato de JSON não suportado")

    print(f"Gerando gráficos para a iteração {ultima_iteracao}")
    print(f"Grupos encontrados: {list(resultados.keys())}")

    # Criar pasta principal de saída se não existir
    os.makedirs(pasta_saida, exist_ok=True)

    # Para cada grupo, criar uma pasta e gerar os gráficos
    for grupo_nome, grupo_dados in resultados.items():
        if not isinstance(grupo_dados, list):
            print(f"Aviso: Grupo {grupo_nome} não é uma lista, pulando...")
            continue

        print(f"\nProcessando grupo: {grupo_nome}")

        # Criar pasta específica para o grupo
        pasta_grupo = os.path.join(pasta_saida, f"{grupo_nome}_graficos")
        os.makedirs(pasta_grupo, exist_ok=True)

        # Ordenar as questões pelo índice
        grupo_dados_ordenados = sorted(
            grupo_dados, key=lambda x: x["indice_questao"])

        # Gerar gráfico para cada questão do grupo
        for questao_data in grupo_dados_ordenados:
            indice_questao = questao_data["indice_questao"]

            # Criar o gráfico
            fig, ax = plt.subplots(figsize=(10, 6))

            # Preparar dados para os três parâmetros
            parametros = ['a', 'b', 'c']
            valores = [
                questao_data["parametro_a"],
                questao_data["parametro_b"],
                questao_data["parametro_c"]
            ]
            cores = ['skyblue', 'lightcoral', 'lightgreen']
            labels = ['Parâmetro a\n(Discriminação)',
                      'Parâmetro b\n(Dificuldade)', 'Parâmetro c\n(Acerto casual)']

            # Criar o gráfico de barras
            x_pos = np.arange(len(parametros))
            barras = ax.bar(x_pos, valores, color=cores, alpha=0.8)

            # Personalizar o gráfico
            ax.set_title(f'Grupo {grupo_nome[-1]} - Questão {indice_questao}\nIteração {ultima_iteracao}',
                         fontsize=14, fontweight='bold', pad=20)
            ax.set_xlabel('Parâmetros da TRI', fontsize=12)
            ax.set_ylabel('Valor do Parâmetro', fontsize=12)
            ax.set_xticks(x_pos)
            ax.set_xticklabels(labels, rotation=0, ha='center')

            # Adicionar valores nas barras
            for barra, valor, param in zip(barras, valores, parametros):
                altura = barra.get_height()
                va = 'bottom' if altura >= 0 else 'top'
                offset = 0.02 * \
                    max(valores) if altura >= 0 else -0.02 * min(valores)

                ax.text(barra.get_x() + barra.get_width()/2., altura + offset,
                        f'{valor:.3f}', ha='center', va=va, fontsize=11,
                        fontweight='bold', bbox=dict(boxstyle="round,pad=0.2",
                                                     facecolor='white',
                                                     alpha=0.9,
                                                     edgecolor='gray'))

            # Adicionar linha no y=0 para referência
            ax.axhline(y=0, color='black', linestyle='-',
                       alpha=0.3, linewidth=1)

            # Adicionar grid
            ax.grid(True, alpha=0.3, axis='y')

            # Ajustar limites do eixo y para dar espaço para os textos
            y_min, y_max = ax.get_ylim()
            ax.set_ylim(y_min - 0.1 * abs(y_min), y_max + 0.1 * y_max)

            # Adicionar informações adicionais
            ax.text(0.02, 0.98, f'Grupo: {grupo_nome}', transform=ax.transAxes,
                    fontsize=10, verticalalignment='top',
                    bbox=dict(boxstyle="round,pad=0.3", facecolor='lightgray', alpha=0.7))

            # Ajustar layout
            plt.tight_layout()

            # Salvar o gráfico
            nome_arquivo = os.path.join(
                pasta_grupo, f'grupo_{grupo_nome[-1]}_questao_{indice_questao:02d}.png')
            plt.savefig(nome_arquivo, dpi=300, bbox_inches='tight')
            plt.close()

            print(
                f"  Gráfico salvo: grupo_{grupo_nome[-1]}_questao_{indice_questao:02d}.png")

        print(
            f"Concluído grupo {grupo_nome}: {len(grupo_dados_ordenados)} gráficos gerados")

    print(
        f"Gráficos organizados em pastas por grupo dentro de '{pasta_saida}'")


def gerar_graficos_comparativos(nome_arquivo_json, pasta_saida):

    # Carregar os dados do JSON
    with open(nome_arquivo_json, 'r', encoding='utf-8') as f:
        dados = json.load(f)

    print(f"Iniciando geração de gráficos comparativos")
    print(f"Tipo de dados carregado: {type(dados)}")

    # Encontrar última iteração
    if isinstance(dados, list):
        iteracoes = [item["iteracao"] for item in dados if "iteracao" in item]
        if not iteracoes:
            raise ValueError("Nenhuma iteração encontrada no JSON")

        ultima_iteracao = max(iteracoes)
        dados_ultima_iteracao = next(
            item for item in dados if item["iteracao"] == ultima_iteracao)
        resultados = dados_ultima_iteracao["resultados"]
    else:
        resultados = dados["resultados"] if "resultados" in dados else dados
        ultima_iteracao = dados.get("iteracao", 0)

    print(f"Usando iteração: {ultima_iteracao}")
    print(f"Grupos encontrados: {list(resultados.keys())}")

    # Criar pasta de saída

    pasta_saida = os.path.join(pasta_saida, "graficos_comparativos")
    os.makedirs(pasta_saida, exist_ok=True)

    # Encontrar todas as questões únicas
    todas_questoes = set()
    for grupo_dados in resultados.values():
        if isinstance(grupo_dados, list):
            for questao in grupo_dados:
                if "indice_questao" in questao:
                    todas_questoes.add(questao["indice_questao"])

    num_questoes = len(todas_questoes)
    print(f"Total de questões únicas: {num_questoes}")

    # Cores para os grupos
    cores_grupos = ['#1f77b4', '#ff7f0e',
                    '#2ca02c', '#d62728', '#9467bd', '#8c564b']

    # Para cada questão, criar um gráfico comparativo
    for indice_questao in sorted(todas_questoes):
        print(f"Processando questão {indice_questao}...")

        # Criar figura com subplots para cada parâmetro
        fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(18, 6))
        axes = [ax1, ax2, ax3]
        parametros = ['a', 'b', 'c']
        nomes_parametros = [
            'Discriminação (a)', 'Dificuldade (b)', 'Acerto Casual (c)']

        # Coletar dados de todos os grupos para esta questão
        dados_por_grupo = {grupo: None for grupo in resultados.keys()}

        for grupo_nome, grupo_dados in resultados.items():
            if not isinstance(grupo_dados, list):
                continue

            # Encontrar os dados desta questão no grupo
            questao_data = next(
                (q for q in grupo_dados if q["indice_questao"] == indice_questao), None)
            if questao_data:
                dados_por_grupo[grupo_nome] = questao_data

        # Preparar dados para o gráfico
        grupos_validos = [grupo for grupo,
                          dados in dados_por_grupo.items() if dados is not None]

        if not grupos_validos:
            print(
                f"Nenhum dado encontrado para questão {indice_questao}")
            plt.close()
            continue

        # Configurar cada subplot (parâmetro)
        for i, (ax, param, nome_param) in enumerate(zip(axes, parametros, nomes_parametros)):
            valores = []
            for grupo in grupos_validos:
                valor = dados_por_grupo[grupo][f"parametro_{param}"]
                valores.append(valor)

            # Posições no eixo x
            x_pos = np.arange(len(grupos_validos))

            # Criar barras
            barras = ax.bar(x_pos, valores, color=cores_grupos[:len(grupos_validos)],
                            alpha=0.7, edgecolor='black', linewidth=0.5)

            # Personalizar subplot
            ax.set_title(f'{nome_param}', fontsize=13, fontweight='bold')
            ax.set_xlabel('Grupos', fontsize=11)
            ax.set_ylabel('Valor', fontsize=11)
            ax.set_xticks(x_pos)
            ax.set_xticklabels([f'Grupo {g.split("_")[1]}' for g in grupos_validos],
                               rotation=45, ha='right')

            # Adicionar valores nas barras
            for barra, valor in zip(barras, valores):
                altura = barra.get_height()
                va = 'bottom' if altura >= 0 else 'top'
                offset = 0.02 * \
                    max([abs(v) for v in valores]) if altura >= 0 else - \
                    0.02 * max([abs(v) for v in valores])

                ax.text(barra.get_x() + barra.get_width()/2., altura + offset,
                        f'{valor:.3f}', ha='center', va=va, fontsize=9,
                        fontweight='bold', bbox=dict(boxstyle="round,pad=0.2",
                                                     facecolor='white',
                                                     alpha=0.9))

            # Adicionar linha no y=0
            ax.axhline(y=0, color='black', linestyle='-',
                       alpha=0.3, linewidth=1)
            ax.grid(True, alpha=0.3, axis='y', linestyle='--')

        # Título principal
        fig.suptitle(f'Comparação entre Grupos - Questão {indice_questao}',
                     fontsize=16, fontweight='bold', y=0.98)

        # Ajustar layout
        plt.tight_layout()
        plt.subplots_adjust(top=0.88)

        # Salvar o gráfico
        nome_arquivo = os.path.join(
            pasta_saida, f'comparacao_questao_{indice_questao:02d}.png')
        plt.savefig(nome_arquivo, dpi=300,
                    bbox_inches='tight', facecolor='white')
        plt.close()

        print(
            f"  ✅ Gráfico comparativo salvo: comparacao_questao_{indice_questao:02d}.png")

    print(f"\nGRÁFICOS COMPARATIVOS CONCLUÍDOS!")
    print(f"Total de gráficos gerados: {num_questoes}")
    print(f"Pasta de saída: {pasta_saida}")


def gerar_scatter_plot_2d_ab(nome_arquivo_json, pasta_saida):

    try:
        with open(nome_arquivo_json, 'r', encoding='utf-8') as f:
            dados = json.load(f)
    except FileNotFoundError:
        print(f"Erro: Arquivo {nome_arquivo_json} não encontrado.")
        return
    except json.JSONDecodeError:
        print(f"Erro: Arquivo {nome_arquivo_json} não é um JSON válido.")
        return

    if not dados:
        print("Erro: Arquivo JSON vazio.")
        return

    # Encontrar a última iteração
    ultima_iteracao = max(item["iteracao"] for item in dados)

    # Encontrar os dados da última iteração
    dados_ultima_iteracao = None
    for item in dados:
        if item["iteracao"] == ultima_iteracao:
            dados_ultima_iteracao = item
            break

    if not dados_ultima_iteracao or "resultados" not in dados_ultima_iteracao:
        print("Erro: Estrutura de dados inválida.")
        return

    # Criar pasta de saída se não existir
    os.makedirs(pasta_saida, exist_ok=True)

    # Verificar se há grupos
    if not any(grupo_nome.startswith('grupo_') for grupo_nome in dados_ultima_iteracao["resultados"].keys()):
        print("Não foram encontrados grupos na estrutura de dados.")
        return

    # Cores diferentes para cada grupo
    cores_grupos = ['blue', 'red', 'green', 'orange',
                    'purple', 'brown', 'pink', 'gray', 'olive', 'cyan']

    # Gerar um gráfico para cada grupo
    for grupo_nome, grupo_dados in dados_ultima_iteracao["resultados"].items():
        if not grupo_nome.startswith('grupo_'):
            continue

        # Extrair os parâmetros do grupo atual
        parametros_a = []
        parametros_b = []
        parametros_c = []
        indices_questao = []

        for questao in grupo_dados:
            parametros_a.append(questao["parametro_a"])
            parametros_b.append(questao["parametro_b"])
            parametros_c.append(questao["parametro_c"])
            indices_questao.append(questao["indice_questao"])

        if not parametros_a:  # Pular grupos vazios
            continue

        # Criar o scatter plot 2D para o grupo
        fig, ax = plt.subplots(figsize=(10, 8))

        # Usar cor baseada no grupo
        cor_idx = int(grupo_nome.split('_')[1]) - 1 if '_' in grupo_nome else 0
        cor = cores_grupos[cor_idx % len(cores_grupos)]

        # Criar o scatter plot a vs b
        scatter = ax.scatter(parametros_a, parametros_b,
                             color=cor, s=80, alpha=0.7, label=grupo_nome)

        # Configurar labels dos eixos
        ax.set_xlabel('a (Discriminação)', fontsize=12)
        ax.set_ylabel('b (Dificuldade)', fontsize=12)

        # Adicionar grade para melhor leitura
        ax.grid(True, alpha=0.3)

        # Título
        ax.set_title(
            f'Scatter Plot - {grupo_nome.upper()}', fontsize=14, pad=20)

        # Adicionar anotações para cada ponto (apenas números)
        for i, (a, b, idx) in enumerate(zip(parametros_a, parametros_b, indices_questao)):
            ax.annotate(f'{idx}', (a, b), xytext=(5, 5), textcoords='offset points',
                        fontsize=9, alpha=0.8,
                        bbox=dict(boxstyle="round,pad=0.2", facecolor="white", alpha=0.7))

        # Adicionar legenda do grupo
        ax.legend(loc='upper right')

        # Adicionar informações dos valores no gráfico
        info_text = f"Questões: {len(parametros_a)}\n"
        info_text += f"a: [{min(parametros_a):.2f}, {max(parametros_a):.2f}]\n"
        info_text += f"b: [{min(parametros_b):.2f}, {max(parametros_b):.2f}]"

        ax.text(0.02, 0.98, info_text, transform=ax.transAxes, fontsize=10,
                verticalalignment='top',
                bbox=dict(boxstyle="round,pad=0.3", facecolor="lightgray", alpha=0.8))

        # Ajustar layout
        plt.tight_layout()

        # Salvar o gráfico do grupo
        caminho_saida = os.path.join(
            pasta_saida, f"scatter_2d_ab_{grupo_nome}.png")
        plt.savefig(caminho_saida, dpi=300, bbox_inches='tight')
        plt.close()

        print(f"Gráfico do {grupo_nome} salvo em: {caminho_saida}")
