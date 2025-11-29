import json
import matplotlib.pyplot as plt
import os
from datetime import datetime


def analisar_materias_por_grupo(arquivo_json):
    # Carregar o arquivo JSON
    with open(arquivo_json, 'r', encoding='utf-8') as file:
        dados = json.load(file)

    # Definir os intervalos das matérias
    intervalos_materias = {
        "MT": (0, 44),    # 0 a 44
        "CN": (45, 89),   # 45 a 89
        "CH": (90, 134),  # 90 a 134
        "LC": (135, 175)  # 135 a 175
    }

    resultados = {}

    # Analisar cada grupo
    for grupo_nome, grupo_info in dados["grupos"].items():
        itens = grupo_info["itens"]

        # Contador para cada matéria
        contador_materias = {"MT": 0, "CN": 0, "CH": 0, "LC": 0}

        # Classificar cada item por matéria
        for item in itens:
            if intervalos_materias["MT"][0] <= item <= intervalos_materias["MT"][1]:
                contador_materias["MT"] += 1
            elif intervalos_materias["CN"][0] <= item <= intervalos_materias["CN"][1]:
                contador_materias["CN"] += 1
            elif intervalos_materias["CH"][0] <= item <= intervalos_materias["CH"][1]:
                contador_materias["CH"] += 1
            elif intervalos_materias["LC"][0] <= item <= intervalos_materias["LC"][1]:
                contador_materias["LC"] += 1

        resultados[grupo_nome] = {
            "total_itens": len(itens),
            "distribuicao_materias": contador_materias
        }

    return resultados


def imprimir_resultados(resultados):
    print("DISTRIBUIÇÃO DE MATÉRIAS POR GRUPO")
    print("=" * 50)

    for grupo, info in resultados.items():
        print(f"\n{grupo.upper()}:")
        print(f"  Total de itens: {info['total_itens']}")
        print("  Distribuição por matéria:")

        distribuicao = info['distribuicao_materias']
        for materia, quantidade in distribuicao.items():
            percentual = (quantidade / info['total_itens']) * 100
            print(f"    {materia}: {quantidade:2d} itens ({percentual:5.1f}%)")


def salvar_resultados(resultados, nome_arquivo="resultados.txt"):
    with open(nome_arquivo, 'w', encoding='utf-8') as arquivo:
        arquivo.write("DISTRIBUIÇÃO DE MATÉRIAS POR GRUPO\n")
        arquivo.write("=" * 50 + "\n")

        for grupo, info in resultados.items():
            arquivo.write(f"\n{grupo.upper()}:\n")
            arquivo.write(f"  Total de itens: {info['total_itens']}\n")
            arquivo.write("  Distribuição por matéria:\n")

            distribuicao = info['distribuicao_materias']
            for materia, quantidade in distribuicao.items():
                percentual = (quantidade / info['total_itens']) * 100
                arquivo.write(
                    f"    {materia}: {quantidade:2d} itens ({percentual:5.1f}%)\n")


def salvar_resultados_json(resultados, iteracao, nome_arquivo="resultados.json"):

    # Dados a serem salvos
    dados_salvar = {
        "iteracao": iteracao,
        "resultados": resultados
    }

    # Verificar se o arquivo já existe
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

    print(
        f"Resultados da iteração {iteracao} salvos em {nome_arquivo} (Total de execuções: {len(dados_finais)})")


def ler_resultados(nome_arquivo="resultados.json"):

    if not os.path.exists(nome_arquivo):
        print(f"Arquivo {nome_arquivo} não encontrado.")
        return None

    try:
        with open(nome_arquivo, 'r', encoding='utf-8') as arquivo:
            dados = json.load(arquivo)

        return dados
    except (json.JSONDecodeError, KeyError) as e:
        print(f"Erro ao ler arquivo {nome_arquivo}: {e}")
        return None


def gerar_graficos_linha_agrupado(nome_arquivo_json="resultados.json", pasta_saida="graficos_linha"):

    dados = ler_resultados(nome_arquivo_json)
    if not dados:
        return

    dados_ordenados = sorted(dados, key=lambda x: x.get('iteracao', 0))

    if not os.path.exists(pasta_saida):
        os.makedirs(pasta_saida)

    cores = ['yellow', 'green', 'blue', 'red']
    materias = ['MT', 'CN', 'CH', 'LC']

    todos_grupos = set()
    for execucao in dados_ordenados:
        todos_grupos.update(execucao['resultados'].keys())

    for grupo in sorted(todos_grupos):
        print(f"Processando gráfico de linha para: {grupo}")

        # Coletar dados APENAS para o grupo específico
        iteracoes = []
        dados_por_materia = {materia: [] for materia in materias}

        for execucao in dados_ordenados:
            iteracao = execucao.get('iteracao', 0)
            resultados = execucao['resultados']

            if grupo in resultados:
                info = resultados[grupo]
                total_itens = info['total_itens']
                distribuicao = info['distribuicao_materias']

                iteracoes.append(iteracao)
                for materia in materias:
                    quantidade = distribuicao.get(materia, 0)
                    porcentagem = (quantidade / total_itens *
                                   100) if total_itens > 0 else 0
                    dados_por_materia[materia].append(porcentagem)

        if not iteracoes:
            continue

        # AMOSTRAR A CADA 5 ITERAÇÕES (não calcular médias)
        grupos_iter = []
        dados_amostrados = {materia: [] for materia in materias}
        labels = []

        # Pegar uma iteração a cada 5
        for i in range(0, len(iteracoes), 5):
            grupos_iter.append(len(grupos_iter) + 1)
            labels.append(f"It.{iteracoes[i]}")

            # Pegar os valores exatos dessa iteração, não a média
            for materia in materias:
                valor = dados_por_materia[materia][i]
                dados_amostrados[materia].append(valor)

        # Verificar se temos dados para plotar
        if not grupos_iter:
            print(f"  ERRO: Nenhum dado amostrado para {grupo}")
            continue

        # Criar gráfico de linha
        fig, ax = plt.subplots(figsize=(14, 8))

        for i, materia in enumerate(materias):
            valores = dados_amostrados[materia]

            # Plotar linha
            ax.plot(grupos_iter, valores,
                    marker='o', linewidth=3, markersize=8,
                    label=materia, color=cores[i],
                    markerfacecolor=cores[i], markeredgecolor='black',
                    markeredgewidth=1)

            # Adicionar valores nos pontos
            for j, (x, y) in enumerate(zip(grupos_iter, valores)):
                ax.annotate(f'{y:.1f}%', xy=(x, y),
                            xytext=(8, 12 if i % 2 == 0 else -20),
                            textcoords='offset points',
                            ha='center', va='bottom' if i % 2 == 0 else 'top',
                            fontsize=9, fontweight='bold',
                            bbox=dict(boxstyle='round,pad=0.2', facecolor='white', alpha=0.8))

        # Atualizar labels
        ax.set_xlabel('Amostras (a cada 5 iterações)',
                      fontsize=12, fontweight='bold')
        ax.set_ylabel('Porcentagem (%)', fontsize=12, fontweight='bold')
        ax.set_title(f'Tendência da Distribuição - {grupo}\n(Amostras a cada 5 iterações)',
                     fontsize=14, fontweight='bold')

        ax.set_xticks(grupos_iter)
        ax.set_xticklabels(labels, rotation=45, ha='right')
        ax.legend(fontsize=11)
        ax.grid(True, alpha=0.3)

        # Ajustar limites do eixo Y com zoom
        todos_valores = []
        for materia in materias:
            todos_valores.extend(dados_amostrados[materia])

        if todos_valores:
            y_min = max(0, min(todos_valores) - 3)
            y_max = min(100, max(todos_valores) + 3)
            ax.set_ylim(y_min, y_max)

        plt.tight_layout()

        nome_arquivo = f"linha_{grupo}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        caminho_completo = os.path.join(pasta_saida, nome_arquivo)
        plt.savefig(caminho_completo, dpi=300, bbox_inches='tight')
        plt.close()

        print(f"  Gráfico de linha salvo: {caminho_completo}")
        print(f"  - Total de iterações: {len(iteracoes)}")
        print(
            f"  - Amostras coletadas: {len(grupos_iter)} (a cada 5 iterações)")
        print("")


def gerar_graficos_linha_todas_iteracoes(nome_arquivo_json="resultados.json", pasta_saida="graficos_linha"):

    dados = ler_resultados(nome_arquivo_json)
    if not dados:
        return

    dados_ordenados = sorted(dados, key=lambda x: x.get('iteracao', 0))

    if not os.path.exists(pasta_saida):
        os.makedirs(pasta_saida)

    cores = ['yellow', 'green', 'blue', 'red']
    materias = ['MT', 'CN', 'CH', 'LC']

    todos_grupos = set()
    for execucao in dados_ordenados:
        todos_grupos.update(execucao['resultados'].keys())

    for grupo in sorted(todos_grupos):
        print(f"Processando gráfico de linha para: {grupo}")

        # Coletar dados APENAS para o grupo específico
        iteracoes = []
        dados_por_materia = {materia: [] for materia in materias}

        for execucao in dados_ordenados:
            iteracao = execucao.get('iteracao', 0)
            resultados = execucao['resultados']

            if grupo in resultados:
                info = resultados[grupo]
                total_itens = info['total_itens']
                distribuicao = info['distribuicao_materias']

                iteracoes.append(iteracao)
                for materia in materias:
                    quantidade = distribuicao.get(materia, 0)
                    porcentagem = (quantidade / total_itens *
                                   100) if total_itens > 0 else 0
                    dados_por_materia[materia].append(porcentagem)

        if not iteracoes:
            continue

        # Usar TODAS as iterações (sem amostragem)
        grupos_iter = list(range(1, len(iteracoes) + 1))
        labels = [f"It.{iteracao}" for iteracao in iteracoes]

        # Criar gráfico de linha
        fig, ax = plt.subplots(figsize=(max(14, len(iteracoes) * 0.3), 8))

        for i, materia in enumerate(materias):
            valores = dados_por_materia[materia]

            # Plotar linha
            ax.plot(grupos_iter, valores,
                    marker='o', linewidth=2, markersize=4,
                    label=materia, color=cores[i],
                    markerfacecolor=cores[i], markeredgecolor='black',
                    markeredgewidth=0.5)

            # Adicionar valores nos pontos (apenas a cada 5 pontos para evitar sobreposição)
            for j, (x, y) in enumerate(zip(grupos_iter, valores)):
                # Mostrar todos se <=20 iterações, ou a cada 5
                if len(iteracoes) <= 20 or j % 5 == 0:
                    ax.annotate(f'{y:.1f}%', xy=(x, y),
                                xytext=(8, 12 if i % 2 == 0 else -20),
                                textcoords='offset points',
                                ha='center', va='bottom' if i % 2 == 0 else 'top',
                                fontsize=8, fontweight='bold',
                                bbox=dict(boxstyle='round,pad=0.2', facecolor='white', alpha=0.7))

        # Configurações do gráfico
        ax.set_xlabel('Iterações', fontsize=12, fontweight='bold')
        ax.set_ylabel('Porcentagem (%)', fontsize=12, fontweight='bold')
        ax.set_title(f'Distribuição - {grupo}\n',
                     fontsize=14, fontweight='bold')

        ax.set_xticks(grupos_iter)
        ax.set_xticklabels(labels, rotation=45, ha='right', fontsize=8)

        ax.legend(fontsize=11)
        ax.grid(True, alpha=0.3)

        # Ajustar limites do eixo Y
        todos_valores = []
        for materia in materias:
            todos_valores.extend(dados_por_materia[materia])

        if todos_valores:
            y_min = max(0, min(todos_valores) - 2)
            y_max = min(100, max(todos_valores) + 2)
            ax.set_ylim(y_min, y_max)

        plt.tight_layout()

        nome_arquivo = f"linha_todas_iteracoes_{grupo}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        caminho_completo = os.path.join(pasta_saida, nome_arquivo)
        plt.savefig(caminho_completo, dpi=300, bbox_inches='tight')
        plt.close()

        print(f"  Gráfico de linha salvo: {caminho_completo}")
        print(f"  - Total de iterações plotadas: {len(iteracoes)}")
        print("")
