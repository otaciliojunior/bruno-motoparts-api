import pdfplumber
import re
import csv
import os

# --- 1. CONFIGURAÇÕES ---
NOME_ARQUIVO_PDF = 'arquivo tabela preço site +10% atualizada.pdf' 
NOME_ARQUIVO_CSV = 'produtos_extraidos.csv'
ITENS_ESPERADOS = 3077

# --- 2. O "CÉREBRO": EXPRESSÃO REGULAR (CORRIGIDA) ---
#
# MUDANÇAS:
# 1. (UN|M|PR): Agora aceita "UN", "M" ou "PR" como unidade.
# 2. re.DOTALL: Será usado no 'findall' para que (.*?) capture
#    nomes de produtos que quebram a linha.
#
REGEX_PADRAO_PRODUTO = r'^(\d{6})\s+(.*?)\s+(UN|M|PR)\s+([\d.,]+)$'


def extrair_texto_completo(caminho_pdf):
    """
    Abre o PDF, lê todas as páginas e extrai o texto bruto.
    """
    print(f"Iniciando a leitura do arquivo: {caminho_pdf}")
    texto_completo = ""
    
    if not os.path.exists(caminho_pdf):
        print(f"--- ERRO ---")
        print(f"Arquivo PDF não encontrado em '{caminho_pdf}'")
        return None

    try:
        with pdfplumber.open(caminho_pdf) as pdf:
            total_paginas = len(pdf.pages)
            print(f"O PDF tem {total_paginas} páginas. Extraindo texto...")
            
            for i, pagina in enumerate(pdf.pages):
                texto_pagina = pagina.extract_text(x_tolerance=2, y_tolerance=2)
                
                if texto_pagina:
                    texto_completo += texto_pagina + "\n"
                
                print(f"Processando página {i + 1} de {total_paginas}...")
                
    except Exception as e:
        print(f"ERRO ao ler o PDF: {e}")
        return None

    print("Leitura do PDF concluída. Analisando dados...")
    return texto_completo


def processar_texto_com_regex(texto):
    """
    Usa a expressão regular (REGEX) para encontrar todos os produtos no texto.
    """
    if not texto:
        print("Nenhum texto foi extraído para processar.")
        return []

    try:
        # *** MUDANÇA IMPORTANTE AQUI ***
        # Adicionamos re.DOTALL para que '.*?' possa capturar
        # nomes de produtos com quebra de linha.
        itens_encontrados = re.findall(
            REGEX_PADRAO_PRODUTO, 
            texto, 
            re.MULTILINE | re.DOTALL
        )
        return itens_encontrados
        
    except Exception as e:
        print(f"ERRO ao aplicar o Regex: {e}")
        return []

def limpar_dados(itens_encontrados):
    """
    Limpa os dados capturados (remove espaços, padroniza preço).
    """
    dados_limpos = []
    for item in itens_encontrados:
        # Nossos grupos de captura: (código, nome, unidade, preço)
        codigo = item[0].strip()
        nome = item[1].strip()
        unidade = item[2].strip() # Agora também capturamos a unidade
        
        # Limpa o preço
        preco = item[3].strip()
        
        if ',' in preco:
            preco_padronizado = preco.replace('.', '').replace(',', '.')
        else:
            preco_padronizado = preco 

        # Remove quebras de linha e espaços extras no nome
        nome = re.sub(r'\s+', ' ', nome)

        # Adicionamos a unidade como uma coluna extra no CSV
        dados_limpos.append([codigo, nome, unidade, preco_padronizado])
        
    return dados_limpos


def salvar_csv(dados, nome_arquivo):
    """
    Salva a lista de dados em um arquivo CSV.
    """
    try:
        with open(nome_arquivo, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            # Adicionado "Unidade" ao cabeçalho
            writer.writerow(['Codigo', 'Produto', 'Unidade', 'Preco'])
            writer.writerows(dados)
            
        print(f"\n--- SUCESSO! ---")
        print(f"Arquivo '{nome_arquivo}' gerado com sucesso.")
        
    except Exception as e:
        print(f"ERRO ao salvar o arquivo CSV: {e}")


def main():
    """
    Função principal que orquestra o processo.
    """
    texto_bruto = extrair_texto_completo(NOME_ARQUIVO_PDF)
    
    if texto_bruto:
        itens_capturados = processar_texto_com_regex(texto_bruto)
        
        total_itens = len(itens_capturados)
        print(f"Análise concluída. Total de itens encontrados: {total_itens}")
        
        if total_itens == 0:
            print("Nenhum item correspondeu ao padrão Regex.")
            return

        dados_finais = limpar_dados(itens_capturados)
        salvar_csv(dados_finais, NOME_ARQUIVO_CSV)
        
        # Validação final
        if total_itens == ITENS_ESPERADOS:
            print(f"--- META ATINGIDA! ---")
            print(f"Validação OK: O número de itens extraídos ({total_itens}) bate com o esperado ({ITENS_ESPERADOS}).")
        else:
            print(f"\n--- ATENÇÃO ---")
            print(f"Foram extraídos {total_itens} itens, mas o esperado era {ITENS_ESPERADOS}.")
            print("Estamos quase lá. Verifique o CSV.")

if __name__ == "__main__":
    main()