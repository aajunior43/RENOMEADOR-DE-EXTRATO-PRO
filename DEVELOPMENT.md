# Guia de Desenvolvimento - Bank Statement Organizer

## Visão Geral

Este documento fornece informações detalhadas sobre a arquitetura, padrões de desenvolvimento e diretrizes para contribuir com o projeto Bank Statement Organizer.

## Arquitetura do Sistema

### Estrutura de Diretórios

```
bank-statement-organizer/
├── core/                   # Módulos principais do sistema
│   ├── __init__.py
│   ├── file_processor.py   # Processamento de arquivos
│   ├── gemini_client.py    # Cliente da API Gemini
│   ├── file_organizer.py   # Organização de arquivos
│   ├── api_manager.py      # Gerenciamento de chaves API
│   └── data_models.py      # Modelos de dados
├── gui/                    # Interface gráfica
│   ├── __init__.py
│   ├── main_window.py      # Janela principal
│   ├── progress_dialog.py  # Diálogos de progresso
│   └── settings_dialog.py  # Configurações
├── cli/                    # Interface de linha de comando
│   ├── __init__.py
│   └── cli_processor.py    # Processador CLI
├── config/                 # Configurações
│   ├── __init__.py
│   └── settings.py         # Gerenciamento de configurações
├── utils/                  # Utilitários
│   ├── __init__.py
│   ├── validation.py       # Validações
│   └── logging_config.py   # Configuração de logs
├── exceptions/             # Exceções customizadas
│   └── __init__.py
├── tests/                  # Testes
│   ├── __init__.py
│   ├── conftest.py         # Configurações de teste
│   ├── test_*.py           # Arquivos de teste
│   └── ...
├── requirements.txt        # Dependências
├── setup.py               # Configuração de instalação
├── run_tests.py           # Script de execução de testes
└── README.md              # Documentação principal
```

### Componentes Principais

#### 1. Core Modules

**FileProcessor** (`core/file_processor.py`)
- Responsável pelo processamento de diferentes tipos de arquivo
- Suporta PDF, Excel, CSV, OFX e TXT
- Detecta encoding automaticamente
- Extrai texto e metadados

**GeminiClient** (`core/gemini_client.py`)
- Cliente para API do Google Gemini
- Implementa rate limiting e circuit breaker
- Suporte a múltiplas chaves API com rotação
- Retry automático com backoff exponencial

**FileOrganizer** (`core/file_organizer.py`)
- Organiza arquivos em estrutura hierárquica
- Cria backups automáticos
- Detecta e trata duplicatas
- Gera relatórios de organização

**APIKeyManager** (`core/api_manager.py`)
- Gerencia chaves de API de forma segura
- Criptografia de chaves armazenadas
- Rotação automática e validação
- Controle de uso e estatísticas

**DataModels** (`core/data_models.py`)
- Modelos de dados usando dataclasses
- Validação de tipos com type hints
- Serialização/deserialização JSON
- Estruturas para transações, bancos e metadados

#### 2. Interface Gráfica (GUI)

**MainWindow** (`gui/main_window.py`)
- Janela principal da aplicação
- Integração com todos os componentes core
- Interface drag-and-drop para arquivos
- Visualização de resultados e progresso

**ProgressDialog** (`gui/progress_dialog.py`)
- Diálogos de progresso com cancelamento
- Estimativa de tempo restante
- Estatísticas de processamento

**SettingsDialog** (`gui/settings_dialog.py`)
- Configurações da aplicação
- Gerenciamento de chaves API
- Configurações de organização e logging

#### 3. Interface CLI

**CLIProcessor** (`cli/cli_processor.py`)
- Interface de linha de comando completa
- Processamento em lote
- Configuração via argumentos
- Integração com scripts e automação

#### 4. Sistema de Configuração

**Settings** (`config/settings.py`)
- Gerenciamento centralizado de configurações
- Suporte a múltiplos formatos (JSON, YAML)
- Validação de configurações
- Configurações padrão e customizadas

#### 5. Utilitários

**Validation** (`utils/validation.py`)
- Validadores para diferentes tipos de dados
- Validação de arquivos e formatos
- Validação de dados bancários (CPF, CNPJ)

**LoggingConfig** (`utils/logging_config.py`)
- Configuração avançada de logging
- Múltiplos handlers e formatters
- Filtragem de dados sensíveis
- Logs estruturados em JSON

## Padrões de Desenvolvimento

### 1. Padrões de Código

#### Estilo de Código
- **PEP 8**: Seguir rigorosamente as diretrizes do PEP 8
- **Black**: Formatação automática com Black
- **Type Hints**: Usar type hints em todas as funções e métodos
- **Docstrings**: Documentar todas as classes e métodos públicos

#### Exemplo de Função Bem Documentada

```python
from typing import List, Optional, Dict, Any
from pathlib import Path

def process_bank_file(
    file_path: Path,
    api_key: str,
    config: Optional[Dict[str, Any]] = None
) -> ExtractedData:
    """
    Processa arquivo de extrato bancário e extrai dados estruturados.
    
    Args:
        file_path: Caminho para o arquivo de extrato
        api_key: Chave da API Gemini para processamento
        config: Configurações opcionais de processamento
    
    Returns:
        Dados extraídos do extrato bancário
    
    Raises:
        FileNotFoundError: Se o arquivo não for encontrado
        APIError: Se houver erro na API Gemini
        ValidationError: Se os dados extraídos forem inválidos
    
    Example:
        >>> data = process_bank_file(
        ...     Path("extrato.pdf"),
        ...     "AIzaSy...",
        ...     {"timeout": 30}
        ... )
        >>> print(data.bank_info.name)
        'Banco do Brasil'
    """
    # Implementação...
```

### 2. Tratamento de Erros

#### Hierarquia de Exceções

```python
# Base exception
class BankStatementOrganizerError(Exception):
    """Exceção base para o sistema"""

# Specific exceptions
class FileProcessingError(BankStatementOrganizerError):
    """Erro no processamento de arquivos"""

class APIError(BankStatementOrganizerError):
    """Erro na comunicação com APIs"""

class ValidationError(BankStatementOrganizerError):
    """Erro de validação de dados"""
```

#### Padrão de Tratamento

```python
def safe_operation() -> Result:
    try:
        # Operação principal
        result = risky_operation()
        
        # Validação
        if not validate_result(result):
            raise ValidationError("Resultado inválido")
        
        return result
        
    except FileNotFoundError as e:
        logger.error(f"Arquivo não encontrado: {e}")
        raise FileProcessingError(f"Arquivo não encontrado: {e}") from e
        
    except requests.RequestException as e:
        logger.error(f"Erro de rede: {e}")
        raise APIError(f"Erro na comunicação: {e}") from e
        
    except Exception as e:
        logger.exception("Erro inesperado")
        raise BankStatementOrganizerError(f"Erro inesperado: {e}") from e
```

### 3. Logging

#### Configuração Padrão

```python
import logging
from utils.logging_config import setup_logging

# Configurar logging no início da aplicação
setup_logging(level="INFO", file_logging=True)
logger = logging.getLogger(__name__)

# Usar logging estruturado
logger.info(
    "Processando arquivo",
    extra={
        "file_path": str(file_path),
        "file_size": file_size,
        "operation": "file_processing"
    }
)
```

#### Níveis de Log
- **DEBUG**: Informações detalhadas para debugging
- **INFO**: Informações gerais sobre operações
- **WARNING**: Situações que merecem atenção
- **ERROR**: Erros que não impedem a execução
- **CRITICAL**: Erros críticos que impedem a execução

### 4. Testes

#### Estrutura de Testes

```python
import pytest
from unittest.mock import Mock, patch
from pathlib import Path

class TestFileProcessor:
    """Testes para FileProcessor"""
    
    def setup_method(self):
        """Configuração antes de cada teste"""
        self.processor = FileProcessor()
        self.temp_dir = Path(tempfile.mkdtemp())
    
    def teardown_method(self):
        """Limpeza após cada teste"""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @pytest.mark.unit
    def test_process_pdf_file(self, sample_pdf_file):
        """Testa processamento de arquivo PDF"""
        # Arrange
        expected_text = "Banco do Brasil"
        
        # Act
        result = self.processor.extract_text(sample_pdf_file)
        
        # Assert
        assert expected_text in result
        assert len(result) > 0
    
    @pytest.mark.integration
    def test_full_processing_workflow(self, sample_files):
        """Testa fluxo completo de processamento"""
        # Teste de integração completo
        pass
    
    @pytest.mark.slow
    def test_large_file_processing(self, large_file):
        """Testa processamento de arquivos grandes"""
        # Teste de performance
        pass
```

#### Tipos de Teste
- **Unit**: Testes unitários isolados
- **Integration**: Testes de integração entre componentes
- **Slow**: Testes que demoram mais para executar
- **API**: Testes que fazem chamadas reais para APIs

#### Executando Testes

```bash
# Configurar ambiente
python run_tests.py --setup

# Testes unitários
python run_tests.py --unit

# Testes de integração
python run_tests.py --integration

# Todos os testes
python run_tests.py --all

# Com cobertura
python run_tests.py --all --coverage

# Verificações de código
python run_tests.py --lint
```

### 5. Configuração e Deployment

#### Configurações de Ambiente

```python
# config/settings.py
class Settings:
    def __init__(self):
        self.load_from_env()
        self.load_from_file()
        self.validate()
    
    def load_from_env(self):
        """Carrega configurações de variáveis de ambiente"""
        self.api_timeout = int(os.getenv('API_TIMEOUT', '30'))
        self.log_level = os.getenv('LOG_LEVEL', 'INFO')
    
    def load_from_file(self):
        """Carrega configurações de arquivo"""
        config_file = Path('config.json')
        if config_file.exists():
            with open(config_file) as f:
                config = json.load(f)
                self.update_from_dict(config)
```

#### Variáveis de Ambiente

```bash
# Desenvolvimento
export ENVIRONMENT=development
export LOG_LEVEL=DEBUG
export API_TIMEOUT=60

# Produção
export ENVIRONMENT=production
export LOG_LEVEL=INFO
export API_TIMEOUT=30
export GEMINI_API_KEY=your_api_key_here
```

## Diretrizes de Contribuição

### 1. Fluxo de Desenvolvimento

1. **Fork** do repositório
2. **Clone** do seu fork
3. **Branch** para nova feature: `git checkout -b feature/nova-funcionalidade`
4. **Desenvolvimento** seguindo os padrões
5. **Testes** - garantir que todos passem
6. **Commit** com mensagens descritivas
7. **Push** para seu fork
8. **Pull Request** com descrição detalhada

### 2. Padrões de Commit

```bash
# Formato: tipo(escopo): descrição

# Tipos:
feat(core): adiciona suporte para arquivos OFX
fix(gui): corrige erro na validação de arquivos
docs(readme): atualiza instruções de instalação
test(api): adiciona testes para GeminiClient
refactor(utils): melhora performance da validação
style(all): aplica formatação Black
```

### 3. Code Review

#### Checklist para Revisão

- [ ] Código segue padrões de estilo (PEP 8, Black)
- [ ] Todos os testes passam
- [ ] Cobertura de testes adequada (>80%)
- [ ] Documentação atualizada
- [ ] Type hints presentes
- [ ] Tratamento de erros adequado
- [ ] Logging apropriado
- [ ] Performance considerada
- [ ] Segurança verificada

### 4. Documentação

#### Atualizações Necessárias
- **README.md**: Para mudanças na instalação ou uso
- **DEVELOPMENT.md**: Para mudanças na arquitetura
- **Docstrings**: Para novas funções/classes
- **Type hints**: Para todas as assinaturas

## Ferramentas de Desenvolvimento

### 1. Ambiente de Desenvolvimento

```bash
# Criar ambiente virtual
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# Instalar dependências
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Configurar pre-commit hooks
pre-commit install
```

### 2. Ferramentas de Qualidade

- **Black**: Formatação automática
- **Flake8**: Verificação de estilo
- **MyPy**: Verificação de tipos
- **Bandit**: Verificação de segurança
- **Pytest**: Framework de testes
- **Coverage**: Cobertura de testes

### 3. IDE Configuration

#### VS Code Settings

```json
{
    "python.defaultInterpreterPath": "./venv/bin/python",
    "python.linting.enabled": true,
    "python.linting.flake8Enabled": true,
    "python.linting.mypyEnabled": true,
    "python.formatting.provider": "black",
    "python.testing.pytestEnabled": true,
    "python.testing.pytestArgs": ["tests/"]
}
```

## Performance e Otimização

### 1. Diretrizes de Performance

- **Lazy Loading**: Carregar dados apenas quando necessário
- **Caching**: Cache de resultados de operações custosas
- **Async/Await**: Para operações I/O intensivas
- **Batch Processing**: Processar múltiplos arquivos em lote
- **Memory Management**: Liberar recursos adequadamente

### 2. Monitoramento

```python
import time
import psutil
from functools import wraps

def monitor_performance(func):
    """Decorator para monitorar performance"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        start_memory = psutil.Process().memory_info().rss
        
        try:
            result = func(*args, **kwargs)
            return result
        finally:
            end_time = time.time()
            end_memory = psutil.Process().memory_info().rss
            
            logger.info(
                f"Performance: {func.__name__}",
                extra={
                    "duration": end_time - start_time,
                    "memory_delta": end_memory - start_memory,
                    "function": func.__name__
                }
            )
    
    return wrapper
```

## Segurança

### 1. Diretrizes de Segurança

- **Nunca** commitar chaves de API ou senhas
- **Criptografar** dados sensíveis armazenados
- **Validar** todas as entradas do usuário
- **Sanitizar** dados antes de processamento
- **Usar HTTPS** para todas as comunicações

### 2. Gerenciamento de Secrets

```python
# Usar variáveis de ambiente
import os
from cryptography.fernet import Fernet

class SecureStorage:
    def __init__(self):
        # Chave de criptografia de variável de ambiente
        key = os.getenv('ENCRYPTION_KEY')
        if not key:
            raise ValueError("ENCRYPTION_KEY não configurada")
        
        self.cipher = Fernet(key.encode())
    
    def encrypt(self, data: str) -> bytes:
        return self.cipher.encrypt(data.encode())
    
    def decrypt(self, encrypted_data: bytes) -> str:
        return self.cipher.decrypt(encrypted_data).decode()
```

## Troubleshooting

### 1. Problemas Comuns

#### Erro de Dependências
```bash
# Reinstalar dependências
pip install --force-reinstall -r requirements.txt
```

#### Problemas de Encoding
```python
# Detectar encoding automaticamente
import chardet

def detect_encoding(file_path):
    with open(file_path, 'rb') as f:
        raw_data = f.read(10000)
        result = chardet.detect(raw_data)
        return result['encoding']
```

#### Problemas de Performance
```python
# Profiling de código
import cProfile
import pstats

def profile_function(func):
    profiler = cProfile.Profile()
    profiler.enable()
    
    result = func()
    
    profiler.disable()
    stats = pstats.Stats(profiler)
    stats.sort_stats('cumulative')
    stats.print_stats(10)
    
    return result
```

### 2. Debug e Logging

```python
# Configurar logging detalhado para debug
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('debug.log'),
        logging.StreamHandler()
    ]
)

# Usar breakpoints para debug
import pdb; pdb.set_trace()  # Python debugger
breakpoint()  # Python 3.7+
```

## Roadmap e Futuras Melhorias

### 1. Próximas Features

- [ ] Suporte a mais bancos brasileiros
- [ ] Interface web com Flask/FastAPI
- [ ] Integração com APIs bancárias (Open Banking)
- [ ] Machine Learning para categorização automática
- [ ] Relatórios avançados e dashboards
- [ ] Sincronização com planilhas Google Sheets
- [ ] App mobile com React Native

### 2. Melhorias Técnicas

- [ ] Migração para async/await
- [ ] Implementação de cache distribuído
- [ ] Containerização com Docker
- [ ] CI/CD com GitHub Actions
- [ ] Monitoramento com Prometheus
- [ ] Documentação automática com Sphinx

---

**Última atualização**: Janeiro 2024
**Versão**: 1.0.0
**Mantenedores**: Equipe de Desenvolvimento