# Sistema Organizador de Extratos Bancários com IA

## 🎯 OBJETIVO
Desenvolver um sistema Python completo que automatiza a organização de extratos bancários brasileiros usando Google Gemini API, com interface gráfica intuitiva e estrutura hierárquica de pastas.

## 🏗️ ARQUITETURA DO SISTEMA

### Estrutura Modular
```
organizador-extratos/
├── main.py                          # Ponto de entrada
├── requirements.txt                 # Dependências
├── setup.py                        # Instalação
├── config/
│   ├── settings.py                  # Configurações padrão
│   └── gemini_prompts.py           # Templates de prompts
├── core/
│   ├── __init__.py
│   ├── file_processor.py           # Processamento de arquivos
│   ├── gemini_client.py            # Cliente Gemini API
│   ├── file_organizer.py           # Organização de arquivos
│   ├── api_manager.py              # Gestão de API keys
│   └── data_models.py              # Modelos de dados
├── utils/
│   ├── __init__.py
│   ├── file_utils.py               # Utilitários de arquivo
│   ├── date_utils.py               # Manipulação de datas
│   ├── logger.py                   # Sistema de logging
│   └── validators.py               # Validações
├── gui/
│   ├── __init__.py
│   ├── main_window.py              # Interface principal
│   ├── progress_dialog.py          # Diálogo de progresso
│   └── settings_dialog.py          # Configurações
├── exceptions/
│   ├── __init__.py
│   └── custom_exceptions.py        # Exceções customizadas
└── tests/
    ├── __init__.py
    ├── test_file_processor.py
    ├── test_gemini_client.py
    └── fixtures/                   # Arquivos de teste
```

## 📋 ESPECIFICAÇÕES TÉCNICAS

### 1. Processamento de Arquivos

**Formatos Suportados:**
- PDF (PyPDF2, pdfplumber para fallback)
- Excel (XLS/XLSX) com pandas/openpyxl
- CSV com encoding automático
- OFX/QIF (ofxtools)
- TXT com múltiplos encodings

**Extração de Dados:**
```python
class FileProcessor:
    def extract_text(self, file_path: Path) -> str
    def detect_encoding(self, file_path: Path) -> str
    def validate_file(self, file_path: Path) -> bool
    def get_file_metadata(self, file_path: Path) -> FileMetadata
```

### 2. Integração Gemini API

**Configuração Robusta:**
```python
class GeminiClient:
    def __init__(self, api_keys: List[str], rate_limit: float = 10.0)
    def analyze_extract(self, text: str) -> ExtractData
    def rotate_key(self) -> None
    def handle_rate_limit(self, delay: float) -> None
```

**Sistema de Retry:**
- Retry exponencial: 1s, 2s, 4s, 8s
- Máximo 5 tentativas
- Fallback para análise local
- Circuit breaker pattern

### 3. Modelo de Dados

```python
@dataclass
class ExtractData:
    data_inicio: date
    data_fim: date
    banco: str
    numero_conta: str
    tipo_conta: Literal["corrente", "poupanca", "aplicacao"]
    confianca: float
    arquivo_original: str
    
    def to_filename(self) -> str
    def validate(self) -> bool
```

### 4. Estrutura de Organização

**Hierarquia de Pastas:**
```
📁 2024/
├── 📁 01_Janeiro/
│   ├── 📁 CORRENTE_BANCO_DO_BRASIL_12345/
│   │   └── 📄 2024-01_CORRENTE_12345_EXTRATO_001.pdf
│   └── 📁 APLICACAO_ITAU_67890/
│       └── 📄 2024-01_APLICACAO_67890_EXTRATO_001.xlsx
└── 📁 02_Fevereiro/
    └── 📁 CORRENTE_CAIXA_54321/
        └── 📄 2024-02_CORRENTE_54321_EXTRATO_001.pdf
```

**Regras de Nomenclatura:**
- Formato: `YYYY-MM_TIPO_CONTA_NUMERO_EXTRATO_NNN.ext`
- Incremento automático para duplicatas
- Sanitização de caracteres especiais
- Máximo 255 caracteres

## 🤖 PROMPT GEMINI OTIMIZADO

### Template Estruturado
```python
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
   • Extrair APENAS dígitos principais (sem DV)

2️⃣ BANCO:
   • Banco do Brasil, BB → "BANCO_DO_BRASIL"
   • Caixa Econômica → "CAIXA_ECONOMICA"
   • Bradesco → "BRADESCO"
   • Itaú/Itau → "ITAU_UNIBANCO"
   • Santander → "SANTANDER"

3️⃣ PERÍODO:
   • "Período: DD/MM/YYYY a DD/MM/YYYY"
   • "De DD/MM/YYYY até DD/MM/YYYY"
   • Converter para formato ISO (YYYY-MM-DD)

4️⃣ TIPO CONTA:
   • "Conta Corrente" → "corrente"
   • "Poupança" → "poupanca"
   • "Investimento"/"Aplicação" → "aplicacao"

📤 RESPOSTA OBRIGATÓRIA (JSON válido):
{
  "data_inicio": "YYYY-MM-DD ou INDEFINIDO",
  "data_fim": "YYYY-MM-DD ou INDEFINIDO", 
  "banco": "NOME_PADRONIZADO ou INDEFINIDO",
  "numero_conta": "APENAS_DIGITOS ou INDEFINIDO",
  "tipo_conta": "corrente|poupanca|aplicacao ou INDEFINIDO",
  "confianca": 0.0-1.0
}

🎯 CRITÉRIOS DE CONFIANÇA:
• 1.0: Todos os dados encontrados claramente
• 0.8: Banco + conta identificados
• 0.6: Apenas banco identificado  
• 0.4: Dados parciais/ambíguos
• 0.2: Muito pouca informação
• 0.0: Nenhum dado bancário identificado

TEXTO DO EXTRATO:
{text}
"""
```

## 🖥️ INTERFACE GRÁFICA

### Componentes Principais

**Janela Principal:**
```python
class MainWindow(tk.Tk):
    - Frame de seleção de pastas (origem/destino)
    - Campo de API key com validação
    - Botões de ação (Processar/Pausar/Parar)
    - Barra de progresso animada
    - Log em tempo real com filtros
    - Menu de configurações avançadas
```

**Recursos da Interface:**
- Drag & drop para pastas
- Preview de arquivos detectados
- Estimativa de tempo restante
- Estatísticas em tempo real
- Botão de ajuda integrado
- Tema escuro/claro

### CLI Alternativa
```bash
python -m organizador_extratos \
  --input "/caminho/origem" \
  --output "/caminho/destino" \
  --api-key "sua_chave" \
  --batch-size 10 \
  --verbose
```

## ⚙️ SISTEMA DE CONFIGURAÇÃO

### Arquivo de Config (JSON)
```json
{
  "api_settings": {
    "gemini_keys": ["key1", "key2", "key3"],
    "rate_limit_seconds": 10,
    "max_retries": 5,
    "timeout_seconds": 30
  },
  "file_settings": {
    "supported_extensions": [".pdf", ".xlsx", ".xls", ".csv", ".ofx", ".txt"],
    "max_file_size_mb": 50,
    "backup_enabled": true,
    "parallel_processing": false
  },
  "logging": {
    "level": "INFO",
    "max_files": 10,
    "max_size_mb": 5
  },
  "ui_preferences": {
    "theme": "light",
    "window_size": "800x600",
    "remember_paths": true
  }
}
```

## 🛡️ TRATAMENTO DE ERROS

### Hierarquia de Exceções
```python
class OrganizadorError(Exception): pass
class APIQuotaExceededError(OrganizadorError): pass
class FileProcessingError(OrganizadorError): pass
class InvalidAPIKeyError(OrganizadorError): pass
class InsufficientSpaceError(OrganizadorError): pass
```

### Estratégias de Recuperação
1. **API Indisponível:** Fallback para análise regex
2. **Arquivo Corrompido:** Skip com log detalhado
3. **Falta de Espaço:** Verificação prévia obrigatória
4. **Permissão Negada:** Sugestão de executar como admin

## 📊 SISTEMA DE LOGS

### Configuração Multi-Level
```python
# logger.py
import logging
from logging.handlers import RotatingFileHandler

class OrganizadorLogger:
    def setup_logger(self, name: str, level: str = "INFO"):
        logger = logging.getLogger(name)
        
        # Console Handler
        console = logging.StreamHandler()
        console.setFormatter(self.get_formatter())
        
        # File Handler (Rotating)
        file_handler = RotatingFileHandler(
            filename="logs/organizador.log",
            maxBytes=5*1024*1024,  # 5MB
            backupCount=10
        )
        file_handler.setFormatter(self.get_formatter())
        
        logger.addHandler(console)
        logger.addHandler(file_handler)
        return logger
```

## 🚀 PERFORMANCE E OTIMIZAÇÃO

### Processamento Inteligente
- Cache de texto extraído (TTL: 1 hora)
- Processamento lazy de arquivos grandes
- Thread pool para I/O assíncrono
- Progressão granular (por arquivo e por etapa)

### Monitoramento de Recursos
```python
class ResourceMonitor:
    def check_disk_space(self, path: Path, required_mb: int) -> bool
    def monitor_memory_usage(self) -> float
    def estimate_processing_time(self, file_count: int) -> timedelta
```

## 🔧 INSTALAÇÃO E DEPLOYMENT

### Setup Automatizado
```python
# setup.py
from setuptools import setup, find_packages

setup(
    name="organizador-extratos-bancarios",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "google-generativeai>=0.3.0",
        "PyPDF2>=3.0.0", 
        "pdfplumber>=0.9.0",
        "pandas>=1.5.0",
        "openpyxl>=3.1.0",
        "ofxtools>=0.9.0",
        "chardet>=5.0.0",
        "cryptography>=41.0.0"
    ],
    entry_points={
        "console_scripts": [
            "organizador-extratos=organizador_extratos.main:main",
        ],
    }
)
```

### Scripts de Inicialização
```batch
@echo off
REM iniciar.bat
cd /d "%~dp0"
python -m venv venv
call venv\Scripts\activate
pip install -r requirements.txt
python main.py
pause
```

## ✅ TESTES E VALIDAÇÃO

### Suite de Testes
```python
# tests/test_gemini_client.py
class TestGeminiClient:
    def test_extract_banco_do_brasil(self)
    def test_extract_multiple_accounts(self)
    def test_api_rotation_on_quota_exceeded(self)
    def test_fallback_on_api_failure(self)
    def test_confidence_scoring(self)
```

### Arquivos de Teste Incluídos
- Extratos BB, Caixa, Bradesco, Itaú, Santander
- Formatos PDF, Excel, CSV, OFX
- Casos edge: arquivos corrompidos, formatos antigos

## 🎯 CRITÉRIOS DE SUCESSO

### Funcionalidades Obrigatórias
- [x] Processamento de 5+ formatos de arquivo
- [x] Integração robusta com Gemini API
- [x] Interface gráfica intuitiva
- [x] Sistema de backup automático
- [x] Logs detalhados
- [x] Tratamento de erros abrangente
- [x] Documentação completa

### Métricas de Performance
- **Precisão:** >85% na extração de dados
- **Velocidade:** <30s para 10 arquivos médios
- **Confiabilidade:** >99% uptime com fallbacks
- **Usabilidade:** Interface utilizável por leigos

### Compatibilidade
- **Python:** 3.8+
- **OS:** Windows 7+, Linux, macOS
- **Encodings:** UTF-8, ISO-8859-1, Windows-1252
- **Bancos:** Principais bancos brasileiros

## 📚 DOCUMENTAÇÃO OBRIGATÓRIA

1. **README.md:** Instalação e uso básico
2. **INSTALL.md:** Guia detalhado de instalação
3. **API_GUIDE.md:** Como obter chaves Gemini
4. **TROUBLESHOOTING.md:** Solução de problemas comuns
5. **CHANGELOG.md:** Histórico de versões
6. **CONTRIBUTING.md:** Guia para contribuidores

---

**IMPORTANTE:** Este prompt está otimizado para desenvolvimento iterativo. Implemente primeiro o núcleo (processamento + Gemini + organização) e depois adicione features avançadas (GUI, otimizações, testes).