# -*- coding: utf-8 -*-
"""
Modelos de dados para o Sistema Organizador de Extratos Bancários
"""

import re
import json
from dataclasses import dataclass, asdict
from datetime import date, datetime
from pathlib import Path
from typing import Optional, Dict, Any, Literal
from enum import Enum

class AccountType(Enum):
    """Tipos de conta suportados"""
    CORRENTE = "corrente"
    POUPANCA = "poupanca"
    APLICACAO = "aplicacao"
    CARTAO = "cartao"
    INDEFINIDO = "INDEFINIDO"

class ProcessingStatus(Enum):
    """Status de processamento de arquivo"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"

@dataclass
class FileMetadata:
    """Metadados de arquivo"""
    file_path: Path
    file_size: int
    file_extension: str
    encoding: Optional[str] = None
    creation_date: Optional[datetime] = None
    modification_date: Optional[datetime] = None
    
    def __post_init__(self):
        if isinstance(self.file_path, str):
            self.file_path = Path(self.file_path)
        
        if self.file_path.exists():
            stat = self.file_path.stat()
            if not self.creation_date:
                self.creation_date = datetime.fromtimestamp(stat.st_ctime)
            if not self.modification_date:
                self.modification_date = datetime.fromtimestamp(stat.st_mtime)
            if not self.file_size:
                self.file_size = stat.st_size
        
        if not self.file_extension:
            self.file_extension = self.file_path.suffix.lower()

@dataclass
class ExtractData:
    """Dados extraídos de um extrato bancário"""
    data_inicio: Optional[date]
    data_fim: Optional[date]
    banco: str
    numero_conta: str
    tipo_conta: str
    confianca: float
    arquivo_original: str
    
    # Campos opcionais
    agencia: Optional[str] = None
    nome_titular: Optional[str] = None
    saldo_inicial: Optional[float] = None
    saldo_final: Optional[float] = None
    moeda: str = "BRL"
    
    def __post_init__(self):
        """Validação e normalização pós-inicialização"""
        # Normaliza strings
        self.banco = self._normalize_string(self.banco)
        self.numero_conta = self._normalize_account_number(self.numero_conta)
        self.tipo_conta = self._normalize_account_type(self.tipo_conta)
        
        # Valida confiança
        self.confianca = max(0.0, min(1.0, self.confianca))
        
        # Valida datas
        if self.data_inicio and self.data_fim:
            if self.data_inicio > self.data_fim:
                self.data_inicio, self.data_fim = self.data_fim, self.data_inicio
    
    def _normalize_string(self, value: str) -> str:
        """Normaliza string removendo caracteres especiais"""
        if not value or value == "INDEFINIDO":
            return "INDEFINIDO"
        return value.strip().upper()
    
    def _normalize_account_number(self, account: str) -> str:
        """Normaliza número da conta mantendo apenas dígitos"""
        if not account or account == "INDEFINIDO":
            return "INDEFINIDO"
        # Remove tudo exceto dígitos
        digits_only = re.sub(r'\D', '', account)
        return digits_only if digits_only else "INDEFINIDO"
    
    def _normalize_account_type(self, account_type: str) -> str:
        """Normaliza tipo de conta"""
        if not account_type or account_type == "INDEFINIDO":
            return "INDEFINIDO"
        
        account_type = account_type.lower().strip()
        
        # Mapeamento de tipos
        type_mapping = {
            "corrente": "corrente",
            "conta corrente": "corrente",
            "cc": "corrente",
            "poupança": "poupanca",
            "poupanca": "poupanca",
            "cp": "poupanca",
            "investimento": "aplicacao",
            "aplicação": "aplicacao",
            "aplicacao": "aplicacao",
            "cartão": "cartao",
            "cartao": "cartao",
            "cartão de crédito": "cartao",
            "cartao de credito": "cartao"
        }
        
        return type_mapping.get(account_type, "INDEFINIDO")
    
    def to_filename(self, sequence: int = 1) -> str:
        """Gera nome de arquivo baseado nos dados extraídos"""
        # Componentes do nome do arquivo
        year = self.data_inicio.year if self.data_inicio else "XXXX"
        month = self.data_inicio.month if self.data_inicio else "XX"
        
        tipo = self.tipo_conta.upper() if self.tipo_conta != "INDEFINIDO" else "EXTRATO"
        conta = self.numero_conta if self.numero_conta != "INDEFINIDO" else "XXXXX"
        
        # Formato: YYYY-MM_TIPO_CONTA_EXTRATO_NNN
        filename = f"{year}-{month:02d}_{tipo}_{conta}_EXTRATO_{sequence:03d}"
        
        # Sanitiza o nome do arquivo
        filename = self._sanitize_filename(filename)
        
        return filename
    
    def _sanitize_filename(self, filename: str) -> str:
        """Remove caracteres inválidos do nome do arquivo"""
        # Remove caracteres não permitidos no Windows
        invalid_chars = r'[<>:"/\\|?*]'
        filename = re.sub(invalid_chars, '_', filename)
        
        # Remove espaços extras e underscores duplos
        filename = re.sub(r'[\s_]+', '_', filename)
        
        # Limita o tamanho
        max_length = 200  # Deixa espaço para extensão
        if len(filename) > max_length:
            filename = filename[:max_length]
        
        return filename.strip('_')
    
    def get_folder_path(self, base_path: Path) -> Path:
        """Gera caminho da pasta baseado na data"""
        if not self.data_inicio:
            return base_path / "SEM_DATA"
        
        year = self.data_inicio.year
        month = self.data_inicio.month
        month_name = [
            "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
            "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"
        ][month - 1]
        
        # Estrutura: YYYY/MM_MesNome/TIPO_BANCO_CONTA
        year_folder = f"{year}"
        month_folder = f"{month:02d}_{month_name}"
        
        # Pasta específica da conta
        tipo = self.tipo_conta.upper() if self.tipo_conta != "INDEFINIDO" else "EXTRATO"
        banco = self.banco if self.banco != "INDEFINIDO" else "BANCO_INDEFINIDO"
        conta = self.numero_conta if self.numero_conta != "INDEFINIDO" else "CONTA_INDEFINIDA"
        
        account_folder = f"{tipo}_{banco}_{conta}"
        account_folder = self._sanitize_filename(account_folder)
        
        return base_path / year_folder / month_folder / account_folder
    
    def validate(self) -> tuple[bool, list[str]]:
        """Valida os dados extraídos"""
        errors = []
        
        # Validações básicas
        if self.confianca < 0.2:
            errors.append("Confiança muito baixa")
        
        if self.banco == "INDEFINIDO":
            errors.append("Banco não identificado")
        
        if self.numero_conta == "INDEFINIDO":
            errors.append("Número da conta não identificado")
        
        if self.tipo_conta == "INDEFINIDO":
            errors.append("Tipo de conta não identificado")
        
        # Validação de datas
        if self.data_inicio and self.data_fim:
            if self.data_inicio > self.data_fim:
                errors.append("Data de início posterior à data de fim")
            
            # Verifica se as datas são razoáveis (não muito antigas ou futuras)
            today = date.today()
            if self.data_inicio < date(1990, 1, 1):
                errors.append("Data de início muito antiga")
            if self.data_fim > today:
                errors.append("Data de fim no futuro")
        
        return len(errors) == 0, errors
    
    def to_dict(self) -> Dict[str, Any]:
        """Converte para dicionário"""
        data = asdict(self)
        
        # Converte datas para string
        if self.data_inicio:
            data['data_inicio'] = self.data_inicio.isoformat()
        if self.data_fim:
            data['data_fim'] = self.data_fim.isoformat()
        
        return data
    
    def to_json(self) -> str:
        """Converte para JSON"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ExtractData':
        """Cria instância a partir de dicionário"""
        # Converte strings de data para objetos date
        if 'data_inicio' in data and isinstance(data['data_inicio'], str):
            try:
                data['data_inicio'] = date.fromisoformat(data['data_inicio'])
            except (ValueError, TypeError):
                data['data_inicio'] = None
        
        if 'data_fim' in data and isinstance(data['data_fim'], str):
            try:
                data['data_fim'] = date.fromisoformat(data['data_fim'])
            except (ValueError, TypeError):
                data['data_fim'] = None
        
        return cls(**data)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'ExtractData':
        """Cria instância a partir de JSON"""
        data = json.loads(json_str)
        return cls.from_dict(data)

@dataclass
class ProcessingResult:
    """Resultado do processamento de um arquivo"""
    file_path: Path
    status: ProcessingStatus
    extract_data: Optional[ExtractData] = None
    error_message: Optional[str] = None
    processing_time: Optional[float] = None
    output_path: Optional[Path] = None
    
    def __post_init__(self):
        if isinstance(self.file_path, str):
            self.file_path = Path(self.file_path)
        if isinstance(self.output_path, str):
            self.output_path = Path(self.output_path)
        if isinstance(self.status, str):
            self.status = ProcessingStatus(self.status)
    
    @property
    def success(self) -> bool:
        """Indica se o processamento foi bem-sucedido"""
        return self.status == ProcessingStatus.COMPLETED
    
    def to_dict(self) -> Dict[str, Any]:
        """Converte para dicionário"""
        data = {
            'file_path': str(self.file_path),
            'status': self.status.value,
            'error_message': self.error_message,
            'processing_time': self.processing_time,
            'output_path': str(self.output_path) if self.output_path else None
        }
        
        if self.extract_data:
            data['extract_data'] = self.extract_data.to_dict()
        
        return data

@dataclass
class BatchProcessingStats:
    """Estatísticas de processamento em lote"""
    total_files: int = 0
    processed_files: int = 0
    successful_files: int = 0
    failed_files: int = 0
    skipped_files: int = 0
    total_time: float = 0.0
    average_time_per_file: float = 0.0
    
    def update_stats(self, result: ProcessingResult):
        """Atualiza estatísticas com resultado de processamento"""
        self.processed_files += 1
        
        if result.status == ProcessingStatus.COMPLETED:
            self.successful_files += 1
        elif result.status == ProcessingStatus.FAILED:
            self.failed_files += 1
        elif result.status == ProcessingStatus.SKIPPED:
            self.skipped_files += 1
        
        if result.processing_time:
            self.total_time += result.processing_time
            self.average_time_per_file = self.total_time / self.processed_files
    
    @property
    def success_rate(self) -> float:
        """Taxa de sucesso do processamento"""
        if self.processed_files == 0:
            return 0.0
        return self.successful_files / self.processed_files
    
    @property
    def remaining_files(self) -> int:
        """Arquivos restantes para processar"""
        return self.total_files - self.processed_files
    
    @property
    def estimated_time_remaining(self) -> float:
        """Tempo estimado restante em segundos"""
        if self.average_time_per_file == 0:
            return 0.0
        return self.remaining_files * self.average_time_per_file