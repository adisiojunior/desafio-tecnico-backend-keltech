"""
Script para processar a planilha Excel e extrair regras de negócio.
Este script ajuda a entender a estrutura da planilha antes de implementar a lógica.
"""
import pandas as pd
import json
import sys
import os

def process_excel(file_path):
    """Processa a planilha Excel e retorna um dicionário com todas as abas."""
    try:
        # Ler todas as abas
        excel_data = pd.read_excel(file_path, sheet_name=None)
        
        result = {}
        for sheet_name, df in excel_data.items():
            result[sheet_name] = {
                'columns': df.columns.tolist(),
                'shape': df.shape,
                'data': df.to_dict('records'),
                'head': df.head(20).to_dict('records')  # Primeiras 20 linhas
            }
        
        return result
    except Exception as e:
        print(f"Erro ao processar planilha: {e}", file=sys.stderr)
        return None

if __name__ == "__main__":
    excel_path = sys.argv[1] if len(sys.argv) > 1 else "REVERSIBILITY EXEMPLO.xlsx"
    
    if not os.path.exists(excel_path):
        print(f"Arquivo não encontrado: {excel_path}", file=sys.stderr)
        sys.exit(1)
    
    data = process_excel(excel_path)
    
    if data:
        print(json.dumps(data, indent=2, default=str, ensure_ascii=False))
    else:
        sys.exit(1)
