# -*- coding: utf-8 -*-
"""
Exceções customizadas do sistema organizador de extratos bancários
"""

import logging
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

class BankStatementOrganizerError(Exception):
    """Exceção base do sistema"""
    
    def __init__(self, message: str, error_code: Optional[str] = None, context: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.error_code = error_code or self.__class__.__name__
        self.context = context or {}
        
        # Log do erro
        logger.error(f"{self.error_code}: {message}", extra={'context': self.context})
    
    def to_dict(self) -> Dict[str, Any]:
        """Converte exceção para dicionário"""
        return {
            'error_type': self.__class__.__name__,
            'error_code': self.error_code,
            'message': self.message,
            'context': self.context
        }

class FileProcessingError(BankStatementOrganizerError):
    """Erro no processamento de arquivos"""
    pass

class FileNotFoundError(FileProcessingError):
    """Arquivo não encontrado"""
    pass

class FileNotSupportedError(FileProcessingError):
    """Tipo de arquivo não suportado"""
    pass

class FileCorruptedError(FileProcessingError):
    """Arquivo corrompido ou ilegível"""
    pass

class FileTooLargeError(FileProcessingError):
    """Arquivo muito grande"""
    pass

class FilePermissionError(FileProcessingError):
    """Erro de permissão de arquivo"""
    pass

class APIError(BankStatementOrganizerError):
    """Erro na API do Gemini"""
    pass

class APIKeyError(APIError):
    """Erro de chave de API"""
    pass

class APIQuotaExceededError(APIError):
    """Cota da API excedida"""
    pass

class APIRateLimitError(APIError):
    """Limite de taxa da API excedido"""
    pass

class APITimeoutError(APIError):
    """Timeout na API"""
    pass

class APIResponseError(APIError):
    """Erro na resposta da API"""
    pass

class DataExtractionError(BankStatementOrganizerError):
    """Erro na extração de dados"""
    pass

class DataValidationError(BankStatementOrganizerError):
    """Erro na validação de dados"""
    pass

class DataParsingError(DataExtractionError):
    """Erro no parsing de dados"""
    pass

class InsufficientDataError(DataExtractionError):
    """Dados insuficientes extraídos"""
    pass

class ConfigurationError(BankStatementOrganizerError):
    """Erro de configuração"""
    pass

class OrganizationError(BankStatementOrganizerError):
    """Erro na organização de arquivos"""
    pass

class DirectoryCreationError(OrganizationError):
    """Erro ao criar diretório"""
    pass

class FileMoveError(OrganizationError):
    """Erro ao mover arquivo"""
    pass

class DiskSpaceError(OrganizationError):
    """Espaço em disco insuficiente"""
    pass

class GUIError(BankStatementOrganizerError):
    """Erro na interface gráfica"""
    pass

class ValidationError(BankStatementOrganizerError):
    """Erro de validação geral"""
    pass

# Mapeamento de códigos de erro HTTP para exceções
HTTP_ERROR_MAPPING = {
    400: APIResponseError,
    401: APIKeyError,
    403: APIKeyError,
    404: APIResponseError,
    429: APIRateLimitError,
    500: APIResponseError,
    502: APIResponseError,
    503: APIResponseError,
    504: APITimeoutError,
}

def handle_api_error(status_code: int, message: str, context: Optional[Dict[str, Any]] = None) -> APIError:
    """Cria exceção apropriada baseada no código de status HTTP"""
    error_class = HTTP_ERROR_MAPPING.get(status_code, APIError)
    return error_class(message, f"HTTP_{status_code}", context)

def handle_file_error(error: Exception, file_path: str) -> FileProcessingError:
    """Cria exceção apropriada baseada no erro de arquivo"""
    context = {'file_path': file_path}
    
    if isinstance(error, FileNotFoundError):
        return FileNotFoundError(f"Arquivo não encontrado: {file_path}", context=context)
    elif isinstance(error, PermissionError):
        return FilePermissionError(f"Sem permissão para acessar: {file_path}", context=context)
    elif isinstance(error, OSError):
        return FileProcessingError(f"Erro do sistema ao acessar: {file_path}", context=context)
    else:
        return FileProcessingError(f"Erro desconhecido ao processar: {file_path}", context=context)

__all__ = [
    'BankStatementOrganizerError',
    'FileProcessingError',
    'FileNotFoundError',
    'FileNotSupportedError',
    'FileCorruptedError',
    'FileTooLargeError',
    'FilePermissionError',
    'APIError',
    'APIKeyError',
    'APIQuotaExceededError',
    'APIRateLimitError',
    'APITimeoutError',
    'APIResponseError',
    'DataExtractionError',
    'DataValidationError',
    'DataParsingError',
    'InsufficientDataError',
    'ConfigurationError',
    'OrganizationError',
    'DirectoryCreationError',
    'FileMoveError',
    'DiskSpaceError',
    'GUIError',
    'ValidationError',
    'handle_api_error',
    'handle_file_error',
]