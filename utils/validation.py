# -*- coding: utf-8 -*-
"""
Utilitários de validação para o sistema organizador de extratos bancários
"""

import re
import os
import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple, Union
from datetime import datetime, date
from decimal import Decimal, InvalidOperation

logger = logging.getLogger(__name__)

class ValidationError(Exception):
    """Exceção para erros de validação"""
    pass

class DataValidator:
    """Validador de dados extraídos"""
    
    # Padrões regex para validação
    PATTERNS = {
        'date': [
            r'\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b',  # DD/MM/YYYY ou DD-MM-YYYY
            r'\b(\d{4})[/-](\d{1,2})[/-](\d{1,2})\b',  # YYYY/MM/DD ou YYYY-MM-DD
            r'\b(\d{1,2})\s+(jan|fev|mar|abr|mai|jun|jul|ago|set|out|nov|dez)\s+(\d{4})\b',  # DD MMM YYYY
        ],
        'money': [
            r'R\$\s*([\d.,]+)',  # R$ 1.234,56
            r'([\d.,]+)\s*R\$',  # 1.234,56 R$
            r'\b([\d.,]+)\b',    # 1.234,56
        ],
        'bank_account': [
            r'\b(\d{4,6})[-\s]*(\d{1,2})[-\s]*(\d{6,12})[-\s]*(\d{1,2})\b',  # Agência-Dígito-Conta-Dígito
            r'\b(\d{4,6})\s*[-/]\s*(\d{6,12})\b',  # Agência/Conta
        ],
        'cpf_cnpj': [
            r'\b(\d{3}\.\d{3}\.\d{3}-\d{2})\b',  # CPF formatado
            r'\b(\d{11})\b',  # CPF sem formatação
            r'\b(\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2})\b',  # CNPJ formatado
            r'\b(\d{14})\b',  # CNPJ sem formatação
        ]
    }
    
    @staticmethod
    def validate_date(date_str: str) -> Optional[datetime]:
        """Valida e converte string de data"""
        if not date_str or not isinstance(date_str, str):
            return None
        
        date_str = date_str.strip()
        
        # Tenta diferentes formatos
        formats = [
            '%d/%m/%Y', '%d-%m-%Y', '%d.%m.%Y',
            '%Y/%m/%d', '%Y-%m-%d', '%Y.%m.%d',
            '%d/%m/%y', '%d-%m-%y', '%d.%m.%y',
            '%y/%m/%d', '%y-%m-%d', '%y.%m.%d',
            '%d %b %Y', '%d %B %Y',
            '%b %d, %Y', '%B %d, %Y',
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(date_str, fmt)
            except ValueError:
                continue
        
        # Tenta regex patterns
        for pattern in DataValidator.PATTERNS['date']:
            match = re.search(pattern, date_str, re.IGNORECASE)
            if match:
                try:
                    groups = match.groups()
                    if len(groups) == 3:
                        if len(groups[2]) == 4:  # YYYY
                            day, month, year = int(groups[0]), int(groups[1]), int(groups[2])
                        else:  # Assume YYYY-MM-DD
                            year, month, day = int(groups[0]), int(groups[1]), int(groups[2])
                        
                        return datetime(year, month, day)
                except (ValueError, IndexError):
                    continue
        
        logger.warning(f"Data inválida: {date_str}")
        return None
    
    @staticmethod
    def validate_money(money_str: str) -> Optional[Decimal]:
        """Valida e converte string de valor monetário"""
        if not money_str or not isinstance(money_str, str):
            return None
        
        # Remove caracteres não numéricos exceto vírgula, ponto e sinal
        cleaned = re.sub(r'[^\d.,-]', '', money_str.strip())
        
        if not cleaned:
            return None
        
        try:
            # Trata diferentes formatos
            if ',' in cleaned and '.' in cleaned:
                # Formato: 1.234.567,89 ou 1,234,567.89
                if cleaned.rfind(',') > cleaned.rfind('.'):
                    # Vírgula é decimal: 1.234.567,89
                    cleaned = cleaned.replace('.', '').replace(',', '.')
                else:
                    # Ponto é decimal: 1,234,567.89
                    cleaned = cleaned.replace(',', '')
            elif ',' in cleaned:
                # Apenas vírgula - pode ser milhares ou decimal
                parts = cleaned.split(',')
                if len(parts) == 2 and len(parts[1]) <= 2:
                    # Provavelmente decimal: 1234,56
                    cleaned = cleaned.replace(',', '.')
                else:
                    # Provavelmente milhares: 1,234,567
                    cleaned = cleaned.replace(',', '')
            
            # Converte para Decimal
            value = Decimal(cleaned)
            
            # Validações básicas
            if value < 0:
                logger.warning(f"Valor negativo: {money_str}")
            
            if value > Decimal('999999999.99'):
                logger.warning(f"Valor muito alto: {money_str}")
                return None
            
            return value
            
        except (InvalidOperation, ValueError) as e:
            logger.warning(f"Valor monetário inválido: {money_str} - {e}")
            return None
    
    @staticmethod
    def validate_bank_name(bank_name: str) -> Optional[str]:
        """Valida e normaliza nome do banco"""
        if not bank_name or not isinstance(bank_name, str):
            return None
        
        # Remove caracteres especiais e normaliza
        cleaned = re.sub(r'[^\w\s]', '', bank_name.strip())
        cleaned = ' '.join(cleaned.split())  # Remove espaços extras
        
        if len(cleaned) < 2:
            return None
        
        # Mapeamento de nomes comuns
        bank_mapping = {
            'bb': 'Banco do Brasil',
            'banco do brasil': 'Banco do Brasil',
            'caixa': 'Caixa Econômica Federal',
            'cef': 'Caixa Econômica Federal',
            'itau': 'Itaú',
            'bradesco': 'Bradesco',
            'santander': 'Santander',
            'nubank': 'Nubank',
            'inter': 'Banco Inter',
            'original': 'Banco Original',
            'c6': 'C6 Bank',
            'next': 'Next',
            'picpay': 'PicPay',
        }
        
        # Busca correspondência
        cleaned_lower = cleaned.lower()
        for key, value in bank_mapping.items():
            if key in cleaned_lower:
                return value
        
        # Capitaliza primeira letra de cada palavra
        return cleaned.title()
    
    @staticmethod
    def validate_account_type(account_type: str) -> Optional[str]:
        """Valida e normaliza tipo de conta"""
        if not account_type or not isinstance(account_type, str):
            return None
        
        cleaned = account_type.strip().lower()
        
        # Mapeamento de tipos
        type_mapping = {
            'corrente': 'Conta Corrente',
            'conta corrente': 'Conta Corrente',
            'cc': 'Conta Corrente',
            'poupanca': 'Poupança',
            'poupança': 'Poupança',
            'cp': 'Poupança',
            'investimento': 'Investimento',
            'inv': 'Investimento',
            'cartao': 'Cartão de Crédito',
            'cartão': 'Cartão de Crédito',
            'credito': 'Cartão de Crédito',
            'crédito': 'Cartão de Crédito',
        }
        
        for key, value in type_mapping.items():
            if key in cleaned:
                return value
        
        return account_type.title()
    
    @staticmethod
    def validate_cpf(cpf: str) -> bool:
        """Valida CPF"""
        if not cpf or not isinstance(cpf, str):
            return False
        
        # Remove formatação
        cpf = re.sub(r'\D', '', cpf)
        
        # Verifica tamanho
        if len(cpf) != 11:
            return False
        
        # Verifica se todos os dígitos são iguais
        if cpf == cpf[0] * 11:
            return False
        
        # Calcula primeiro dígito verificador
        sum1 = sum(int(cpf[i]) * (10 - i) for i in range(9))
        digit1 = 11 - (sum1 % 11)
        if digit1 >= 10:
            digit1 = 0
        
        # Calcula segundo dígito verificador
        sum2 = sum(int(cpf[i]) * (11 - i) for i in range(10))
        digit2 = 11 - (sum2 % 11)
        if digit2 >= 10:
            digit2 = 0
        
        # Verifica dígitos
        return cpf[9] == str(digit1) and cpf[10] == str(digit2)
    
    @staticmethod
    def validate_cnpj(cnpj: str) -> bool:
        """Valida CNPJ"""
        if not cnpj or not isinstance(cnpj, str):
            return False
        
        # Remove formatação
        cnpj = re.sub(r'\D', '', cnpj)
        
        # Verifica tamanho
        if len(cnpj) != 14:
            return False
        
        # Verifica se todos os dígitos são iguais
        if cnpj == cnpj[0] * 14:
            return False
        
        # Calcula primeiro dígito verificador
        weights1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        sum1 = sum(int(cnpj[i]) * weights1[i] for i in range(12))
        digit1 = 11 - (sum1 % 11)
        if digit1 >= 10:
            digit1 = 0
        
        # Calcula segundo dígito verificador
        weights2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        sum2 = sum(int(cnpj[i]) * weights2[i] for i in range(13))
        digit2 = 11 - (sum2 % 11)
        if digit2 >= 10:
            digit2 = 0
        
        # Verifica dígitos
        return cnpj[12] == str(digit1) and cnpj[13] == str(digit2)
    
    @staticmethod
    def validate_extracted_data(data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Valida dados extraídos completos"""
        errors = []
        
        # Campos obrigatórios
        required_fields = ['banco', 'conta', 'periodo_inicio', 'periodo_fim']
        
        for field in required_fields:
            if field not in data or not data[field]:
                errors.append(f"Campo obrigatório ausente: {field}")
        
        # Validações específicas
        if 'periodo_inicio' in data and data['periodo_inicio']:
            if not DataValidator.validate_date(str(data['periodo_inicio'])):
                errors.append("Data de início inválida")
        
        if 'periodo_fim' in data and data['periodo_fim']:
            if not DataValidator.validate_date(str(data['periodo_fim'])):
                errors.append("Data de fim inválida")
        
        if 'saldo_inicial' in data and data['saldo_inicial']:
            if not DataValidator.validate_money(str(data['saldo_inicial'])):
                errors.append("Saldo inicial inválido")
        
        if 'saldo_final' in data and data['saldo_final']:
            if not DataValidator.validate_money(str(data['saldo_final'])):
                errors.append("Saldo final inválido")
        
        # Valida transações se existirem
        if 'transacoes' in data and isinstance(data['transacoes'], list):
            for i, transacao in enumerate(data['transacoes']):
                if not isinstance(transacao, dict):
                    errors.append(f"Transação {i+1}: formato inválido")
                    continue
                
                # Valida campos da transação
                if 'data' in transacao and transacao['data']:
                    if not DataValidator.validate_date(str(transacao['data'])):
                        errors.append(f"Transação {i+1}: data inválida")
                
                if 'valor' in transacao and transacao['valor']:
                    if not DataValidator.validate_money(str(transacao['valor'])):
                        errors.append(f"Transação {i+1}: valor inválido")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """Sanitiza nome de arquivo"""
        if not filename:
            return "arquivo"
        
        # Remove caracteres inválidos
        sanitized = re.sub(r'[<>:"/\\|?*]', '_', filename)
        
        # Remove espaços extras e pontos no final
        sanitized = sanitized.strip('. ')
        
        # Limita tamanho
        if len(sanitized) > 200:
            sanitized = sanitized[:200]
        
        return sanitized or "arquivo"
    
    @staticmethod
    def validate_file_path(file_path: Union[str, Path]) -> bool:
        """Valida caminho de arquivo"""
        try:
            path = Path(file_path)
            
            # Verifica se o arquivo existe
            if not path.exists():
                return False
            
            # Verifica se é um arquivo (não diretório)
            if not path.is_file():
                return False
            
            # Verifica se é legível
            if not os.access(path, os.R_OK):
                return False
            
            return True
            
        except (OSError, ValueError):
            return False
    
    @staticmethod
    def validate_directory_path(dir_path: Union[str, Path]) -> bool:
        """Valida caminho de diretório"""
        try:
            path = Path(dir_path)
            
            # Verifica se o diretório existe
            if not path.exists():
                return False
            
            # Verifica se é um diretório
            if not path.is_dir():
                return False
            
            # Verifica se é acessível
            if not os.access(path, os.R_OK | os.W_OK):
                return False
            
            return True
            
        except (OSError, ValueError):
            return False
    
    @staticmethod
    def validate_json_structure(data: Any, schema: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Valida estrutura JSON contra schema simples"""
        errors = []
        
        def validate_field(value, field_schema, field_name):
            if 'type' in field_schema:
                expected_type = field_schema['type']
                
                if expected_type == 'string' and not isinstance(value, str):
                    errors.append(f"{field_name}: esperado string, recebido {type(value).__name__}")
                elif expected_type == 'number' and not isinstance(value, (int, float)):
                    errors.append(f"{field_name}: esperado number, recebido {type(value).__name__}")
                elif expected_type == 'array' and not isinstance(value, list):
                    errors.append(f"{field_name}: esperado array, recebido {type(value).__name__}")
                elif expected_type == 'object' and not isinstance(value, dict):
                    errors.append(f"{field_name}: esperado object, recebido {type(value).__name__}")
            
            if 'required' in field_schema and field_schema['required'] and not value:
                errors.append(f"{field_name}: campo obrigatório")
            
            if 'min_length' in field_schema and isinstance(value, str):
                if len(value) < field_schema['min_length']:
                    errors.append(f"{field_name}: tamanho mínimo {field_schema['min_length']}")
            
            if 'max_length' in field_schema and isinstance(value, str):
                if len(value) > field_schema['max_length']:
                    errors.append(f"{field_name}: tamanho máximo {field_schema['max_length']}")
        
        if not isinstance(data, dict):
            errors.append("Dados devem ser um objeto")
            return False, errors
        
        # Valida campos do schema
        for field_name, field_schema in schema.items():
            if field_name in data:
                validate_field(data[field_name], field_schema, field_name)
            elif field_schema.get('required', False):
                errors.append(f"{field_name}: campo obrigatório ausente")
        
        return len(errors) == 0, errors

class FileValidator:
    """Validador de arquivos"""
    
    SUPPORTED_EXTENSIONS = {
        '.pdf': 'PDF',
        '.xlsx': 'Excel',
        '.xls': 'Excel',
        '.csv': 'CSV',
        '.ofx': 'OFX',
        '.qif': 'QIF',
        '.txt': 'Texto',
    }
    
    MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
    
    @staticmethod
    def validate_file(file_path: Union[str, Path]) -> Tuple[bool, List[str]]:
        """Valida arquivo completo"""
        errors = []
        path = Path(file_path)
        
        # Verifica existência
        if not path.exists():
            errors.append("Arquivo não encontrado")
            return False, errors
        
        # Verifica se é arquivo
        if not path.is_file():
            errors.append("Caminho não é um arquivo")
            return False, errors
        
        # Verifica extensão
        if path.suffix.lower() not in FileValidator.SUPPORTED_EXTENSIONS:
            errors.append(f"Extensão não suportada: {path.suffix}")
        
        # Verifica tamanho
        try:
            size = path.stat().st_size
            if size > FileValidator.MAX_FILE_SIZE:
                errors.append(f"Arquivo muito grande: {size / 1024 / 1024:.1f}MB")
            elif size == 0:
                errors.append("Arquivo vazio")
        except OSError:
            errors.append("Erro ao acessar arquivo")
        
        # Verifica permissões
        if not os.access(path, os.R_OK):
            errors.append("Arquivo não é legível")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def get_file_type(file_path: Union[str, Path]) -> Optional[str]:
        """Retorna tipo do arquivo"""
        path = Path(file_path)
        extension = path.suffix.lower()
        return FileValidator.SUPPORTED_EXTENSIONS.get(extension)
    
    @staticmethod
    def is_supported_file(file_path: Union[str, Path]) -> bool:
        """Verifica se arquivo é suportado"""
        return FileValidator.get_file_type(file_path) is not None

# Instâncias globais
data_validator = DataValidator()
file_validator = FileValidator()