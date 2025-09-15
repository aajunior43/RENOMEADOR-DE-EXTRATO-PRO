# -*- coding: utf-8 -*-
"""
Configuração de fixtures e utilitários para testes
"""

import pytest
import tempfile
import shutil
import json
from pathlib import Path
from datetime import datetime
from unittest.mock import Mock, patch
import pandas as pd

from core.file_processor import FileProcessor
from core.gemini_client import GeminiClient
from core.file_organizer import FileOrganizer
from core.api_manager import APIKeyManager
from core.data_models import ExtractedData, Transaction, BankInfo, FileMetadata
from config.settings import Settings

# Configuração global para testes
pytest_plugins = []

@pytest.fixture(scope="session")
def test_config():
    """Configuração de teste para toda a sessão"""
    return {
        'files': {
            'max_size_mb': 100,
            'supported_extensions': ['.pdf', '.xlsx', '.xls', '.csv', '.ofx', '.txt'],
            'encoding_detection': True,
            'backup_originals': True
        },
        'gemini': {
            'model': 'gemini-pro',
            'max_retries': 3,
            'retry_delay': 1.0,
            'timeout': 30,
            'rate_limit_per_minute': 60,
            'circuit_breaker_threshold': 5,
            'circuit_breaker_timeout': 300
        },
        'organization': {
            'folder_structure': '{bank}/{year}/{month}',
            'filename_pattern': '{bank}_{period}_{original}',
            'duplicate_strategy': 'rename',
            'create_backups': True,
            'cleanup_empty_folders': True
        },
        'api_keys': {
            'encryption_key': 'test_encryption_key_for_testing_only',
            'max_keys': 50,
            'auto_cleanup': False
        },
        'logging': {
            'level': 'INFO',
            'file_logging': False,
            'max_log_size_mb': 10,
            'backup_count': 5
        }
    }

@pytest.fixture
def temp_dir():
    """Diretório temporário para testes"""
    temp_path = tempfile.mkdtemp()
    yield Path(temp_path)
    shutil.rmtree(temp_path, ignore_errors=True)

@pytest.fixture
def sample_bank_data():
    """Dados bancários de exemplo para testes"""
    return ExtractedData(
        bank_info=BankInfo(
            name="Banco do Brasil",
            agency="1234-5",
            account="67890-1"
        ),
        transactions=[
            Transaction(
                date=datetime(2024, 1, 15),
                description="PIX Recebido",
                amount=100.00,
                transaction_type="credit",
                category="Transferência"
            ),
            Transaction(
                date=datetime(2024, 1, 16),
                description="Compra Débito",
                amount=-50.00,
                transaction_type="debit",
                category="Compras"
            ),
            Transaction(
                date=datetime(2024, 1, 17),
                description="Saque ATM",
                amount=-100.00,
                transaction_type="debit",
                category="Saque"
            )
        ],
        period="Janeiro 2024",
        balance_initial=1000.00,
        balance_final=950.00
    )

@pytest.fixture
def sample_file_metadata(temp_dir):
    """Metadados de arquivo de exemplo"""
    test_file = temp_dir / "extrato_teste.pdf"
    test_file.write_text("Conteúdo de teste")
    
    return FileMetadata(
        file_path=test_file,
        file_size=test_file.stat().st_size,
        file_type=".pdf",
        encoding="utf-8",
        created_date=datetime.now(),
        modified_date=datetime.now()
    )

@pytest.fixture
def test_api_keys():
    """Chaves de API de teste"""
    return [
        "AIzaSyTest1234567890abcdef1234567890",
        "AIzaSyTest0987654321fedcba0987654321",
        "AIzaSyTestABCDEF1234567890ABCDEF1234"
    ]

@pytest.fixture
def file_processor(test_config):
    """Instância do FileProcessor para testes"""
    return FileProcessor(test_config)

@pytest.fixture
def gemini_client(test_api_keys, test_config):
    """Instância do GeminiClient para testes"""
    return GeminiClient(test_api_keys, test_config)

@pytest.fixture
def file_organizer(temp_dir, test_config):
    """Instância do FileOrganizer para testes"""
    output_dir = temp_dir / "organized"
    backup_dir = temp_dir / "backup"
    
    return FileOrganizer(
        output_directory=str(output_dir),
        backup_directory=str(backup_dir),
        config=test_config
    )

@pytest.fixture
def api_manager(temp_dir, test_config):
    """Instância do APIKeyManager para testes"""
    config_file = temp_dir / "test_api_keys.json"
    return APIKeyManager(str(config_file), test_config)

@pytest.fixture
def mock_gemini_response():
    """Resposta mock da API Gemini"""
    return {
        'candidates': [{
            'content': {
                'parts': [{
                    'text': json.dumps({
                        'bank_name': 'Banco do Brasil',
                        'account_number': '12345-6',
                        'agency': '1234-5',
                        'period': 'Janeiro 2024',
                        'transactions': [
                            {
                                'date': '2024-01-15',
                                'description': 'PIX Recebido',
                                'amount': 100.00,
                                'type': 'credit'
                            },
                            {
                                'date': '2024-01-16',
                                'description': 'Compra Débito',
                                'amount': -50.00,
                                'type': 'debit'
                            }
                        ],
                        'balance': {
                            'initial': 1000.00,
                            'final': 1050.00
                        }
                    })
                }]
            }
        }]
    }

@pytest.fixture
def sample_pdf_content():
    """Conteúdo de exemplo de um extrato em PDF"""
    return """
    Banco do Brasil S.A.
    Extrato de Conta Corrente
    
    Agência: 1234-5
    Conta: 67890-1
    Titular: João da Silva
    Período: 01/01/2024 a 31/01/2024
    
    Saldo Anterior: R$ 1.000,00
    
    Data        Histórico                    Valor        Saldo
    15/01/2024  PIX Recebido João Silva     +100,00      1.100,00
    16/01/2024  Compra Débito Supermercado   -50,00      1.050,00
    17/01/2024  Saque ATM Bradesco          -100,00        950,00
    20/01/2024  TED Recebida Maria Silva    +200,00      1.150,00
    25/01/2024  Pagamento Boleto Energia     -85,50      1.064,50
    
    Saldo Atual: R$ 1.064,50
    
    Resumo do Período:
    Total de Créditos: R$ 300,00
    Total de Débitos: R$ 235,50
    """

@pytest.fixture
def sample_csv_content():
    """Conteúdo de exemplo de um extrato em CSV"""
    return """
Data,Descrição,Valor,Tipo,Saldo
2024-01-15,PIX Recebido,100.00,Crédito,1100.00
2024-01-16,Compra Débito,-50.00,Débito,1050.00
2024-01-17,Saque ATM,-100.00,Débito,950.00
2024-01-20,TED Recebida,200.00,Crédito,1150.00
2024-01-25,Pagamento Boleto,-85.50,Débito,1064.50
"""

@pytest.fixture
def sample_excel_data():
    """Dados de exemplo para arquivo Excel"""
    return pd.DataFrame({
        'Data': ['2024-01-15', '2024-01-16', '2024-01-17', '2024-01-20', '2024-01-25'],
        'Descrição': [
            'PIX Recebido',
            'Compra Débito',
            'Saque ATM',
            'TED Recebida',
            'Pagamento Boleto'
        ],
        'Valor': [100.00, -50.00, -100.00, 200.00, -85.50],
        'Tipo': ['Crédito', 'Débito', 'Débito', 'Crédito', 'Débito'],
        'Saldo': [1100.00, 1050.00, 950.00, 1150.00, 1064.50]
    })

@pytest.fixture
def sample_ofx_content():
    """Conteúdo de exemplo de um arquivo OFX"""
    return """
OFXHEADER:100
DATA:OFXSGML
VERSION:102
SECURITY:NONE
ENCODING:USASCII
CHARSET:1252
COMPRESSION:NONE
OLDFILEUID:NONE
NEWFILEUID:NONE

<OFX>
<SIGNONMSGSRSV1>
<SONRS>
<STATUS>
<CODE>0
<SEVERITY>INFO
</STATUS>
<DTSERVER>20240131120000
<LANGUAGE>POR
</SONRS>
</SIGNONMSGSRSV1>

<BANKMSGSRSV1>
<STMTTRNRS>
<TRNUID>1
<STATUS>
<CODE>0
<SEVERITY>INFO
</STATUS>
<STMTRS>
<CURDEF>BRL
<BANKACCTFROM>
<BANKID>001
<ACCTID>12345-6
<ACCTTYPE>CHECKING
</BANKACCTFROM>
<BANKTRANLIST>
<DTSTART>20240101
<DTEND>20240131

<STMTTRN>
<TRNTYPE>CREDIT
<DTPOSTED>20240115
<TRNAMT>100.00
<FITID>001
<NAME>PIX Recebido
<MEMO>Transferência PIX
</STMTTRN>

<STMTTRN>
<TRNTYPE>DEBIT
<DTPOSTED>20240116
<TRNAMT>-50.00
<FITID>002
<NAME>Compra Débito
<MEMO>Supermercado
</STMTTRN>

</BANKTRANLIST>
<LEDGERBAL>
<BALAMT>1050.00
<DTASOF>20240131
</LEDGERBAL>
</STMTRS>
</STMTTRNRS>
</BANKMSGSRSV1>
</OFX>
"""

# Utilitários para testes

def create_test_file(temp_dir: Path, filename: str, content: str) -> Path:
    """Cria arquivo de teste com conteúdo específico"""
    file_path = temp_dir / filename
    file_path.write_text(content, encoding='utf-8')
    return file_path

def create_test_binary_file(temp_dir: Path, filename: str, content: bytes) -> Path:
    """Cria arquivo binário de teste"""
    file_path = temp_dir / filename
    file_path.write_bytes(content)
    return file_path

def create_test_excel_file(temp_dir: Path, filename: str, data: pd.DataFrame) -> Path:
    """Cria arquivo Excel de teste"""
    file_path = temp_dir / filename
    data.to_excel(file_path, index=False)
    return file_path

@pytest.fixture
def create_file_helper(temp_dir):
    """Helper para criar arquivos de teste"""
    def _create_file(filename: str, content: str = "test content") -> Path:
        return create_test_file(temp_dir, filename, content)
    return _create_file

@pytest.fixture
def create_binary_file_helper(temp_dir):
    """Helper para criar arquivos binários de teste"""
    def _create_binary_file(filename: str, content: bytes = b"test content") -> Path:
        return create_test_binary_file(temp_dir, filename, content)
    return _create_binary_file

@pytest.fixture
def create_excel_file_helper(temp_dir):
    """Helper para criar arquivos Excel de teste"""
    def _create_excel_file(filename: str, data: pd.DataFrame = None) -> Path:
        if data is None:
            data = pd.DataFrame({'A': [1, 2, 3], 'B': ['a', 'b', 'c']})
        return create_test_excel_file(temp_dir, filename, data)
    return _create_excel_file

# Mocks comuns

@pytest.fixture
def mock_requests_success():
    """Mock para requisições HTTP bem-sucedidas"""
    with patch('requests.post') as mock_post, patch('requests.get') as mock_get:
        # Configurar response de sucesso
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'success': True}
        mock_response.text = 'Success'
        
        mock_post.return_value = mock_response
        mock_get.return_value = mock_response
        
        yield {'post': mock_post, 'get': mock_get, 'response': mock_response}

@pytest.fixture
def mock_requests_error():
    """Mock para requisições HTTP com erro"""
    with patch('requests.post') as mock_post, patch('requests.get') as mock_get:
        # Configurar response de erro
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.json.side_effect = json.JSONDecodeError("Invalid JSON", "", 0)
        mock_response.text = 'Internal Server Error'
        
        mock_post.return_value = mock_response
        mock_get.return_value = mock_response
        
        yield {'post': mock_post, 'get': mock_get, 'response': mock_response}

@pytest.fixture
def mock_file_operations():
    """Mock para operações de arquivo"""
    with patch('shutil.copy2') as mock_copy, \
         patch('shutil.move') as mock_move, \
         patch('os.remove') as mock_remove:
        
        yield {
            'copy': mock_copy,
            'move': mock_move,
            'remove': mock_remove
        }

# Configurações de marcadores

def pytest_configure(config):
    """Configuração adicional do pytest"""
    # Registrar marcadores customizados
    config.addinivalue_line(
        "markers", "unit: marca testes unitários"
    )
    config.addinivalue_line(
        "markers", "integration: marca testes de integração"
    )
    config.addinivalue_line(
        "markers", "slow: marca testes lentos"
    )
    config.addinivalue_line(
        "markers", "api: marca testes que fazem chamadas de API"
    )

def pytest_collection_modifyitems(config, items):
    """Modifica itens de teste coletados"""
    # Adiciona marcador 'slow' para testes que demoram
    slow_marker = pytest.mark.slow
    
    for item in items:
        # Marca testes que contêm 'performance' ou 'large' como lentos
        if 'performance' in item.name or 'large' in item.name:
            item.add_marker(slow_marker)
        
        # Marca testes de API
        if 'api' in item.name or 'gemini' in item.name:
            item.add_marker(pytest.mark.api)

# Fixtures de sessão para configuração global

@pytest.fixture(scope="session", autouse=True)
def setup_test_environment():
    """Configuração do ambiente de teste"""
    # Configurações globais para testes
    import os
    os.environ['TESTING'] = 'true'
    os.environ['LOG_LEVEL'] = 'DEBUG'
    
    yield
    
    # Limpeza após todos os testes
    if 'TESTING' in os.environ:
        del os.environ['TESTING']
    if 'LOG_LEVEL' in os.environ:
        del os.environ['LOG_LEVEL']

@pytest.fixture(scope="function", autouse=True)
def reset_singletons():
    """Reseta singletons entre testes"""
    # Reset de qualquer estado global que possa interferir entre testes
    yield
    
    # Limpeza após cada teste
    import gc
    gc.collect()