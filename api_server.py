import os
import re
import csv
import pdfplumber
import io # Para ler arquivos e CSV em memória
import base64 # Para transferir os arquivos via JSON
from flask import Flask, request, jsonify
from flask_cors import CORS

# --- 1. CONFIGURAÇÕES DO SERVIDOR ---
app = Flask(__name__)
# Permite que seu painel-admin.html chame esta API
CORS(app) 

# --- 2. LÓGICA DE EXTRAÇÃO (100% em memória) ---
REGEX_PADRAO_PRODUTO = r'^(\d{6})\s+(.*?)\s+(UN|M|PR)\s+([\d.,]+)$'

@app.route('/processar-pdf', methods=['POST'])
def handle_pdf_upload():
    print("API (Render): Requisição recebida em /processar-pdf")
    
    try:
        # --- 1. Receber e Decodificar o PDF ---
        # O PDF virá do admin.js como uma string Base64
        data = request.get_json()
        if "pdf_base64" not in data:
            raise ValueError("Nenhum dado 'pdf_base64' encontrado na requisição.")
            
        pdf_base64_string = data["pdf_base64"]
        
        # Remove o cabeçalho "data:application/pdf;base64,"
        pdf_base64_string = re.sub(r'^data:application/pdf;base64,', '', pdf_base64_string)
        pdf_bytes = base64.b64decode(pdf_base64_string)
        
        # Cria um "arquivo em memória" para o pdfplumber ler
        pdf_file_in_memory = io.BytesIO(pdf_bytes)
        print("API (Render): PDF recebido e decodificado.")

        # --- 2. Extrair Texto do PDF ---
        texto_completo = ""
        with pdfplumber.open(pdf_file_in_memory) as pdf:
            total_paginas = len(pdf.pages)
            print(f"API (Render): O PDF tem {total_paginas} páginas. Extraindo...")
            for pagina in pdf.pages:
                texto_pagina = pagina.extract_text(x_tolerance=2, y_tolerance=2)
                if texto_pagina:
                    texto_completo += texto_pagina + "\n"
        
        print("API (Render): Extração de texto concluída.")

        # --- 3. Processar Texto com Regex ---
        itens_capturados = re.findall(
            REGEX_PADRAO_PRODUTO, 
            texto_completo, 
            re.MULTILINE | re.DOTALL
        )
        total_itens = len(itens_capturados)
        print(f"API (Render): Regex encontrou {total_itens} itens.")
        
        # --- 4. Limpar Dados e Gerar CSV em Memória ---
        dados_json = []
        csv_in_memory = io.StringIO() # Cria um "arquivo" CSV em memória
        writer = csv.writer(csv_in_memory)
        writer.writerow(['Codigo', 'Produto', 'Unidade', 'Preco'])
        
        for item in itens_capturados:
            codigo = item[0].strip()
            nome = item[1].strip()
            unidade = item[2].strip()
            preco_str = item[3].strip()

            if ',' in preco_str:
                preco_padronizado = preco_str.replace('.', '').replace(',', '.')
            else:
                preco_padronizado = preco_str 

            nome_limpo = re.sub(r'\s+', ' ', nome)
            preco_num = float(preco_padronizado)
            
            writer.writerow([codigo, nome_limpo, unidade, preco_padronizado])
            dados_json.append({
                "codigo": codigo,
                "nome": nome_limpo,
                "preco_varejo": preco_num 
            })

        # --- 5. Codificar CSV para Base64 ---
        csv_string = csv_in_memory.getvalue()
        csv_base64 = base64.b64encode(csv_string.encode('utf-8')).decode('ascii')
        print("API (Render): CSV em Base64 gerado.")

        # --- 6. Enviar Resposta de Sucesso ---
        return jsonify({
            "status": "sucesso",
            "log": f"{total_itens} itens extraídos com sucesso do PDF.",
            "itens_extraidos": total_itens,
            "data": dados_json, # Dados para o Firebase
            "csv_base64": csv_base64 # O arquivo CSV pronto para download
        }), 200

    except Exception as e:
        print(f"ERRO CRÍTICO NA API (Render): {e}")
        return jsonify({"erro": str(e)}), 500

# Esta rota é necessária para o Render saber que a API está "viva"
@app.route('/')
def health_check():
    return "Servidor da API de PDF está rodando."

if __name__ == '__main__':
    # O Gunicorn vai cuidar disso, mas deixamos para testes locais
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=True, host='0.0.0.0', port=port)