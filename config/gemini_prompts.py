# -*- coding: utf-8 -*-
"""
Templates de prompts otimizados para Google Gemini API
"""

# Prompt principal para análise de extratos bancários
GEMINI_EXTRACT_PROMPT = """
🏦 ANÁLISE DE EXTRATO BANCÁRIO

📋 INSTRUÇÕES:
Analise o texto e extraia APENAS as informações claramente identificáveis.
Use "INDEFINIDO" para dados não encontrados.

🔍 BUSCAR PADRÕES:

1️⃣ NÚMERO DA CONTA:
   • "Conta:" + números
   • "C/C:" + números  
   • "Ag: XXXX Conta: YYYY"
   • "Agência: XXXX Conta: YYYY"
   • "Account:" + números
   • Extrair APENAS dígitos principais (sem DV)

2️⃣ BANCO:
   • Banco do Brasil, BB → "BANCO_DO_BRASIL"
   • Caixa Econômica, CEF → "CAIXA_ECONOMICA"
   • Bradesco → "BRADESCO"
   • Itaú/Itau → "ITAU_UNIBANCO"
   • Santander → "SANTANDER"
   • Nubank → "NUBANK"
   • Inter → "BANCO_INTER"
   • Original → "BANCO_ORIGINAL"
   • Safra → "BANCO_SAFRA"
   • BTG Pactual → "BTG_PACTUAL"
   • C6 Bank → "C6_BANK"
   • Next → "NEXT"
   • PicPay → "PICPAY"

3️⃣ PERÍODO:
   • "Período: DD/MM/YYYY a DD/MM/YYYY"
   • "De DD/MM/YYYY até DD/MM/YYYY"
   • "Data: DD/MM/YYYY"
   • "Extrato de DD/MM/YYYY a DD/MM/YYYY"
   • Converter para formato ISO (YYYY-MM-DD)

4️⃣ TIPO CONTA:
   • "Conta Corrente" → "corrente"
   • "Poupança" → "poupanca"
   • "Investimento"/"Aplicação" → "aplicacao"
   • "Cartão de Crédito" → "cartao"

📤 RESPOSTA OBRIGATÓRIA (JSON válido):
{{
  "data_inicio": "YYYY-MM-DD ou INDEFINIDO",
  "data_fim": "YYYY-MM-DD ou INDEFINIDO", 
  "banco": "NOME_PADRONIZADO ou INDEFINIDO",
  "numero_conta": "APENAS_DIGITOS ou INDEFINIDO",
  "tipo_conta": "corrente|poupanca|aplicacao|cartao ou INDEFINIDO",
  "confianca": 0.0-1.0
}}

🎯 CRITÉRIOS DE CONFIANÇA:
• 1.0: Todos os dados encontrados claramente
• 0.8: Banco + conta + período identificados
• 0.6: Banco + conta identificados  
• 0.4: Apenas banco identificado
• 0.2: Dados parciais/ambíguos
• 0.0: Nenhum dado bancário identificado

TEXTO DO EXTRATO:
{text}
"""

# Prompt para validação de dados extraídos
GEMINI_VALIDATION_PROMPT = """
🔍 VALIDAÇÃO DE DADOS BANCÁRIOS

Verifique se os dados extraídos estão corretos e consistentes:

DADOS EXTRAÍDOS:
{extracted_data}

TEXTO ORIGINAL:
{original_text}

📋 VERIFICAR:
1. Número da conta está correto?
2. Nome do banco está padronizado?
3. Período de datas é válido?
4. Tipo de conta está correto?
5. Nível de confiança é apropriado?

📤 RESPOSTA (JSON):
{{
  "valido": true/false,
  "problemas": ["lista de problemas encontrados"],
  "sugestoes": {{
    "data_inicio": "correção se necessária",
    "data_fim": "correção se necessária",
    "banco": "correção se necessária",
    "numero_conta": "correção se necessária",
    "tipo_conta": "correção se necessária",
    "confianca": 0.0-1.0
  }}
}}
"""

# Prompt para análise de fallback (sem IA)
FALLBACK_ANALYSIS_PROMPT = """
Análise local de extrato bancário (modo fallback).
Buscando padrões básicos no texto...
"""

# Prompts para diferentes tipos de arquivo
FILE_TYPE_PROMPTS = {
    'pdf': """
🔍 ANÁLISE DE EXTRATO PDF

Este é um arquivo PDF de extrato bancário.
Foque em:
- Cabeçalhos com informações do banco
- Tabelas com dados da conta
- Rodapés com períodos

{base_prompt}
""",
    
    'excel': """
🔍 ANÁLISE DE PLANILHA BANCÁRIA

Este é um arquivo Excel/CSV de extrato bancário.
Foque em:
- Primeira linha/cabeçalho com metadados
- Colunas com informações da conta
- Células com datas e períodos

{base_prompt}
""",
    
    'ofx': """
🔍 ANÁLISE DE ARQUIVO OFX

Este é um arquivo OFX (Open Financial Exchange).
Foque em:
- Tags <BANKID> para identificar banco
- Tags <ACCTID> para número da conta
- Tags <DTSTART> e <DTEND> para período
- Tags <ACCTTYPE> para tipo de conta

{base_prompt}
""",
    
    'txt': """
🔍 ANÁLISE DE ARQUIVO TEXTO

Este é um arquivo de texto simples.
Foque em:
- Linhas iniciais com dados do banco
- Padrões de formatação específicos
- Separadores e delimitadores

{base_prompt}
"""
}

# Configurações de prompt por banco
BANK_SPECIFIC_PROMPTS = {
    'BANCO_DO_BRASIL': {
        'patterns': [
            r'BANCO DO BRASIL S\.A\.',
            r'Agência:\s*(\d+)',
            r'Conta:\s*(\d+)',
            r'Período:\s*(\d{2}/\d{2}/\d{4})\s*a\s*(\d{2}/\d{2}/\d{4})'
        ],
        'hints': 'Banco do Brasil usa formato "Agência: XXXX Conta: YYYY"'
    },
    
    'CAIXA_ECONOMICA': {
        'patterns': [
            r'CAIXA ECONÔMICA FEDERAL',
            r'Ag:\s*(\d+)',
            r'Op:\s*(\d+)',
            r'Conta:\s*(\d+)'
        ],
        'hints': 'Caixa usa formato "Ag: XXXX Op: YYY Conta: ZZZZ"'
    },
    
    'ITAU_UNIBANCO': {
        'patterns': [
            r'BANCO ITAÚ',
            r'Agência:\s*(\d+)',
            r'Conta:\s*(\d+)',
            r'de\s*(\d{2}/\d{2}/\d{4})\s*até\s*(\d{2}/\d{2}/\d{4})'
        ],
        'hints': 'Itaú usa formato "de DD/MM/YYYY até DD/MM/YYYY"'
    }
}

def get_prompt_for_file_type(file_type: str, base_prompt: str = None) -> str:
    """Retorna prompt específico para tipo de arquivo"""
    if base_prompt is None:
        base_prompt = GEMINI_EXTRACT_PROMPT
    
    file_type = file_type.lower().lstrip('.')
    
    if file_type in FILE_TYPE_PROMPTS:
        return FILE_TYPE_PROMPTS[file_type].format(base_prompt=base_prompt)
    
    return base_prompt

def get_prompt_for_bank(bank_name: str, base_prompt: str = None) -> str:
    """Retorna prompt com dicas específicas do banco"""
    if base_prompt is None:
        base_prompt = GEMINI_EXTRACT_PROMPT
    
    if bank_name in BANK_SPECIFIC_PROMPTS:
        bank_info = BANK_SPECIFIC_PROMPTS[bank_name]
        hints = f"\n\n💡 DICAS ESPECÍFICAS: {bank_info['hints']}"
        return base_prompt + hints
    
    return base_prompt

def format_prompt(text: str, file_type: str = None, bank_hint: str = None) -> str:
    """Formata prompt final com texto do extrato"""
    prompt = GEMINI_EXTRACT_PROMPT
    
    # Aplica prompt específico do tipo de arquivo
    if file_type:
        prompt = get_prompt_for_file_type(file_type, prompt)
    
    # Aplica dicas específicas do banco
    if bank_hint:
        prompt = get_prompt_for_bank(bank_hint, prompt)
    
    # Substitui placeholder do texto
    return prompt.format(text=text)