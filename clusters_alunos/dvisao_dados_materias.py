def separar_areas(arquivo_entrada, areas):
    # Lê todas as linhas do arquivo
    with open(arquivo_entrada, 'r') as f:
        linhas = f.readlines()

    # Cria um dicionário para armazenar os arquivos de saída
    arquivos_saida = {}

    # Abre os arquivos de saída para escrita
    for area in areas.keys():
        arquivos_saida[area] = open(
            f"C:/Users/Kelvin/Desktop/R Teste/dados_separados/{area}.txt", 'w')

    # Processa cada linha
    for i, linha in enumerate(linhas):
        # Remove espaços em branco e quebras de linha
        linha = linha.strip()

        # Divide os valores
        valores = linha.split()

        # Para cada área, extrai os valores correspondentes
        for area, (inicio, fim) in areas.items():
            # Extrai os valores da área atual
            valores_area = valores[inicio:fim]

            # Converte para string e escreve no arquivo correspondente
            linha_area = ' '.join(valores_area)
            arquivos_saida[area].write(linha_area + '\n')

    # Fecha todos os arquivos
    for arquivo in arquivos_saida.values():
        arquivo.close()

    print("Separação concluída!")


# Definição das áreas
areas = {
    "1 - MT": (0, 45),
    "2 - CN": (45, 90),
    "3 - CH": (90, 135),
    "4 - LC": (135, 175)
}

# Nome do arquivo de entrada
# Substitua pelo nome do seu arquivo
arquivo_entrada = "C:/Users/Kelvin/Desktop/R Teste/dados/file.txt"

# Executa a separação
separar_areas(arquivo_entrada, areas)
