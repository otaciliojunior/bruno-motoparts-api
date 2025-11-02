import pdfplumber
import re
import os

# --- CONFIGURAÇÕES ---
NOME_ARQUIVO_PDF = 'arquivo tabela preço site +10% atualizada.pdf' 

# O Regex ATUAL (restritivo) que estamos testando
REGEX_ATUAL = r'^(\d{6})\s+(.*?)\s+UN\s+([\d.,]+)$'

# Palavras-chave para ignorar (lixo, cabeçalhos, etc.)
IGNORAR_LINHAS_CONTENDO = [
    'Página:', 
    'CÓDIGO', 
    'PRODUTO', 
    'PREÇO-R$',
    'Total de Itens:',
    'Rherison Bruno Da Silva Barbosa',
    'Emissão:',
    'Tipo de Produto:'
]

def extrair_texto_completo(caminho_pdf):
    """Extrai todo o texto bruto do PDF."""
    if not os.path.exists(caminho_pdf):
        print(f"ERRO: Arquivo PDF não encontrado em '{caminho_pdf}'")
        return None
        
    texto_completo = ""
    try:
        with pdfplumber.open(caminho_pdf) as pdf:
            print(f"Iniciando modo DEBUG: Lendo {len(pdf.pages)} páginas...")
            for pagina in pdf.pages:
                texto_pagina = pagina.extract_text(x_tolerance=2, y_tolerance=2)
                if texto_pagina:
                    texto_completo += texto_pagina + "\n"
    except Exception as e:
        print(f"ERRO ao ler o PDF: {e}")
        return None
    print("Leitura concluída. Procurando por linhas problemáticas...")
    return texto_completo

def main():
    texto_bruto = extrair_texto_completo(NOME_ARQUIVO_PDF)
    if not texto_bruto:
        return

    # Compila o Regex que queremos testar
    padrao = re.compile(REGEX_ATUAL, re.MULTILINE)
    
    linhas_problematicas = []
    
    # Divide o texto inteiro em linhas individuais
    linhas = texto_bruto.split('\n')
    
    for linha in linhas:
        linha_limpa = linha.strip()
        
        # 1. Filtra lixo óbvio
        if not linha_limpa or len(linha_limpa) < 10:
            continue
            
        # 2. Filtra cabeçalhos/rodapés
        if any(palavra in linha_limpa for palavra in IGNORAR_LINHAS_CONTENDO):
            continue
            
        # 3. Tenta dar "match" na linha
        match = padrao.match(linha_limpa)
        
        # 4. Se NÃO DEU MATCH, é uma linha problemática!
        if not match:
            # Vamos verificar se ela parece uma linha de produto (começa com 6 dígitos)
            if re.match(r'^\d{6}', linha_limpa):
                linhas_problematicas.append(linha_limpa)

    print("\n--- IDENTIFICAÇÃO CONCLUÍDA ---")
    if not linhas_problematicas:
        print("Nenhuma linha problemática encontrada. Isso é estranho.")
    else:
        print(f"Encontradas {len(linhas_problematicas)} linhas que falharam no Regex 'UN':\n")
        for linha in linhas_problematicas:
            print(f"FALHA: {linha}")

if __name__ == "__main__":
    main()