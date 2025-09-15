# -*- coding: utf-8 -*-
"""
Configurações padrão do Sistema Organizador de Extratos Bancários
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Any

# Configurações padrão
DEFAULT_CONFIG = {
    "api_settings": {
        "gemini_keys": [],
        "rate_limit_seconds": 10,
        "max_retries": 5,
        "timeout_seconds": 30,
        "circuit_breaker_threshold": 5,
        "circuit_breaker_timeout": 300
    },
    "file_settings": {
        "supported_extensions": [".pdf", ".xlsx", ".xls", ".csv", ".ofx", ".qif", ".txt"],
        "max_file_size_mb": 50,
        "backup_enabled": True,
        "parallel_processing": False,
        "encoding_detection": True,
        "fallback_encodings": ["utf-8", "iso-8859-1", "windows-1252", "cp1252"]
    },
    "organization_settings": {
        "folder_structure": "year/account/month",
        "filename_pattern": "{year}-{month:02d}_{tipo}_{conta}_EXTRATO_{seq:03d}.{ext}",
        "sanitize_filenames": True,
        "max_filename_length": 255,
        "duplicate_handling": "increment",
        "organize_by_account": True,
        "separate_by_file_type": True,
        "preserve_originals": True,
        "copy_instead_of_move": True,
        "progress_logging": {
            "enabled": True,
            "log_file": "logs/processing_progress.log",
            "checkpoint_interval": 10,
            "resume_on_restart": True
        },
        "file_type_patterns": {
            "pdf_corrente": "PDF_CONTA_CORRENTE",
            "pdf_aplicacao": "PDF_CONTA_APLICACAO",
            "ofx": "OFX"
        }
    },
    "logging": {
        "level": "INFO",
        "max_files": 10,
        "max_size_mb": 5,
        "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        "date_format": "%Y-%m-%d %H:%M:%S"
    },
    "ui_preferences": {
        "theme": "light",
        "window_size": "800x600",
        "remember_paths": True,
        "auto_save_settings": True,
        "progress_update_interval": 100
    },
    "performance": {
        "cache_enabled": True,
        "cache_ttl_hours": 1,
        "memory_limit_mb": 512,
        "disk_space_check": True,
        "min_free_space_mb": 100
    },
    "verification_settings": {
        "enabled": True,
        "interval": 10,
        "auto_correction": False,
        "detailed_logging": True,
        "verify_folder_structure": True,
        "verify_filename_format": True,
        "verify_file_content": True,
        "minimum_success_rate": 0.8,
        "max_issues_per_report": 10,
        "correction_backup": True
    }
}

# Mapeamento de bancos brasileiros
BANK_MAPPING = {
    "banco do brasil": "BANCO_DO_BRASIL",
    "bb": "BANCO_DO_BRASIL",
    "caixa econômica": "CAIXA_ECONOMICA",
    "caixa economica": "CAIXA_ECONOMICA",
    "cef": "CAIXA_ECONOMICA",
    "bradesco": "BRADESCO",
    "itaú": "ITAU_UNIBANCO",
    "itau": "ITAU_UNIBANCO",
    "santander": "SANTANDER",
    "nubank": "NUBANK",
    "inter": "BANCO_INTER",
    "original": "BANCO_ORIGINAL",
    "safra": "BANCO_SAFRA",
    "btg pactual": "BTG_PACTUAL",
    "c6 bank": "C6_BANK",
    "next": "NEXT",
    "picpay": "PICPAY"
}

# Tipos de conta suportados
ACCOUNT_TYPES = {
    "corrente": "corrente",
    "poupança": "poupanca",
    "poupanca": "poupanca",
    "investimento": "aplicacao",
    "aplicação": "aplicacao",
    "aplicacao": "aplicacao"
}

class ConfigManager:
    """Gerenciador de configurações da aplicação"""
    
    def __init__(self, config_file: str = "config.json"):
        self.config_file = Path(config_file)
        self.config = DEFAULT_CONFIG.copy()
        self.load_config()
    
    def load_config(self) -> None:
        """Carrega configurações do arquivo JSON"""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    user_config = json.load(f)
                    self._merge_config(self.config, user_config)
            except (json.JSONDecodeError, FileNotFoundError) as e:
                print(f"⚠️  Erro ao carregar configurações: {e}")
                print("📁 Usando configurações padrão")
    

    
    def _merge_config(self, base: Dict[str, Any], update: Dict[str, Any]) -> None:
        """Mescla configurações recursivamente"""
        for key, value in update.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._merge_config(base[key], value)
            else:
                base[key] = value
    
    def get(self, key_path: str, default=None):
        """Obtém valor de configuração usando notação de ponto"""
        keys = key_path.split('.')
        value = self.config
        
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        
        return value
    
    def get_config(self) -> Dict[str, Any]:
        """Retorna a configuração completa"""
        return self.config.copy()
    
    def save_config(self, config: Dict[str, Any] = None) -> None:
        """Salva configuração fornecida ou atual"""
        if config is not None:
            self.config = config
        
        try:
            self.config_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"❌ Erro ao salvar configurações: {e}")
    
    def set(self, key_path: str, value: Any) -> None:
        """Define valor de configuração usando notação de ponto"""
        keys = key_path.split('.')
        config = self.config
        
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        
        config[keys[-1]] = value
    
    def get_api_keys(self) -> List[str]:
        """Retorna lista de chaves da API Gemini"""
        keys = self.get('api_settings.gemini_keys', [])
        # Adiciona chave de variável de ambiente se disponível
        env_key = os.getenv('GEMINI_API_KEY')
        if env_key and env_key not in keys:
            keys.append(env_key)
        return keys
    
    def add_api_key(self, api_key: str) -> None:
        """Adiciona nova chave da API"""
        keys = self.get_api_keys()
        if api_key not in keys:
            keys.append(api_key)
            self.set('api_settings.gemini_keys', keys)
            self.save_config()
    
    def get_supported_extensions(self) -> List[str]:
        """Retorna extensões de arquivo suportadas"""
        return self.get('file_settings.supported_extensions', [])
    
    def is_file_supported(self, file_path: Path) -> bool:
        """Verifica se arquivo é suportado"""
        return file_path.suffix.lower() in self.get_supported_extensions()
    
    def get_bank_name(self, bank_text: str) -> str:
        """Normaliza nome do banco"""
        bank_lower = bank_text.lower().strip()
        return BANK_MAPPING.get(bank_lower, "INDEFINIDO")
    
    def get_account_type(self, account_text: str) -> str:
        """Normaliza tipo de conta"""
        account_lower = account_text.lower().strip()
        return ACCOUNT_TYPES.get(account_lower, "INDEFINIDO")

# Instância global do gerenciador de configurações
config_manager = ConfigManager()