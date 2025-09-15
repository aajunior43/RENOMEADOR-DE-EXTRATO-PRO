# -*- coding: utf-8 -*-
"""
Gerenciador de chaves de API e configurações
"""

import os
import json
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64

from config.settings import config_manager

logger = logging.getLogger(__name__)

class APIKeyManager:
    """Gerenciador seguro de chaves de API"""
    
    def __init__(self, storage_file: str = "api_keys.enc"):
        self.storage_file = Path(storage_file)
        self.keys_cache = []
        self.encryption_key = None
        self._setup_encryption()
        self.load_keys()
    
    def _setup_encryption(self):
        """Configura chave de criptografia"""
        key_file = Path("key.enc")
        
        if key_file.exists():
            # Carrega chave existente
            with open(key_file, 'rb') as f:
                self.encryption_key = f.read()
        else:
            # Gera nova chave
            password = os.getenv('ENCRYPTION_PASSWORD', 'default_password_change_me').encode()
            salt = os.urandom(16)
            
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=32,
                salt=salt,
                iterations=100000,
            )
            
            key = base64.urlsafe_b64encode(kdf.derive(password))
            
            # Salva chave
            with open(key_file, 'wb') as f:
                f.write(key)
            
            self.encryption_key = key
            
            # Define permissões restritivas
            try:
                os.chmod(key_file, 0o600)
            except OSError:
                pass  # Windows pode não suportar
    
    def _encrypt_data(self, data: str) -> bytes:
        """Criptografa dados"""
        fernet = Fernet(self.encryption_key)
        return fernet.encrypt(data.encode())
    
    def _decrypt_data(self, encrypted_data: bytes) -> str:
        """Descriptografa dados"""
        fernet = Fernet(self.encryption_key)
        return fernet.decrypt(encrypted_data).decode()
    
    def add_key(self, api_key: str, description: str = "") -> bool:
        """Adiciona nova chave de API"""
        try:
            # Valida chave
            if not self._validate_api_key(api_key):
                logger.error("Chave de API inválida")
                return False
            
            # Verifica se já existe
            if any(key['key'] == api_key for key in self.keys_cache):
                logger.warning("Chave já existe")
                return False
            
            # Adiciona à cache
            key_info = {
                'key': api_key,
                'description': description,
                'added_date': datetime.now().isoformat(),
                'last_used': None,
                'usage_count': 0,
                'status': 'active'
            }
            
            self.keys_cache.append(key_info)
            
            # Salva
            self.save_keys()
            
            logger.info(f"Chave adicionada: {description or 'Sem descrição'}")
            return True
            
        except Exception as e:
            logger.error(f"Erro ao adicionar chave: {e}")
            return False
    
    def remove_key(self, api_key: str) -> bool:
        """Remove chave de API"""
        try:
            initial_count = len(self.keys_cache)
            self.keys_cache = [key for key in self.keys_cache if key['key'] != api_key]
            
            if len(self.keys_cache) < initial_count:
                self.save_keys()
                logger.info("Chave removida")
                return True
            else:
                logger.warning("Chave não encontrada")
                return False
                
        except Exception as e:
            logger.error(f"Erro ao remover chave: {e}")
            return False
    
    def get_keys(self) -> List[str]:
        """Retorna lista de chaves ativas"""
        active_keys = []
        
        for key_info in self.keys_cache:
            if key_info['status'] == 'active':
                active_keys.append(key_info['key'])
        
        # Adiciona chaves de variáveis de ambiente
        env_keys = self._get_env_keys()
        for env_key in env_keys:
            if env_key not in active_keys:
                active_keys.append(env_key)
        
        return active_keys
    
    def _get_env_keys(self) -> List[str]:
        """Obtém chaves de variáveis de ambiente"""
        env_keys = []
        
        # Chave única
        single_key = os.getenv('GEMINI_API_KEY')
        if single_key:
            env_keys.append(single_key)
        
        # Múltiplas chaves
        keys_str = os.getenv('GEMINI_API_KEYS')
        if keys_str:
            keys = [key.strip() for key in keys_str.split(',') if key.strip()]
            env_keys.extend(keys)
        
        # Chaves numeradas
        i = 1
        while True:
            key = os.getenv(f'GEMINI_API_KEY_{i}')
            if key:
                env_keys.append(key)
                i += 1
            else:
                break
        
        return env_keys
    
    def mark_key_used(self, api_key: str):
        """Marca chave como usada"""
        for key_info in self.keys_cache:
            if key_info['key'] == api_key:
                key_info['last_used'] = datetime.now().isoformat()
                key_info['usage_count'] += 1
                break
        
        # Salva periodicamente (a cada 10 usos)
        total_usage = sum(key.get('usage_count', 0) for key in self.keys_cache)
        if total_usage % 10 == 0:
            self.save_keys()
    
    def mark_key_error(self, api_key: str, error_type: str = "general"):
        """Marca erro na chave"""
        for key_info in self.keys_cache:
            if key_info['key'] == api_key:
                if 'errors' not in key_info:
                    key_info['errors'] = []
                
                key_info['errors'].append({
                    'type': error_type,
                    'timestamp': datetime.now().isoformat()
                })
                
                # Desativa chave se muitos erros
                if len(key_info['errors']) >= 5:
                    key_info['status'] = 'disabled'
                    logger.warning(f"Chave desativada por muitos erros: {error_type}")
                
                break
        
        self.save_keys()
    
    def get_key_stats(self) -> Dict[str, Any]:
        """Retorna estatísticas das chaves"""
        stats = {
            'total_keys': len(self.keys_cache),
            'active_keys': sum(1 for key in self.keys_cache if key['status'] == 'active'),
            'disabled_keys': sum(1 for key in self.keys_cache if key['status'] == 'disabled'),
            'env_keys': len(self._get_env_keys()),
            'total_usage': sum(key.get('usage_count', 0) for key in self.keys_cache),
            'keys_info': []
        }
        
        for i, key_info in enumerate(self.keys_cache):
            masked_key = key_info['key'][:8] + "..." + key_info['key'][-4:] if len(key_info['key']) > 12 else "***"
            
            key_stats = {
                'index': i + 1,
                'key_masked': masked_key,
                'description': key_info.get('description', ''),
                'status': key_info['status'],
                'usage_count': key_info.get('usage_count', 0),
                'last_used': key_info.get('last_used'),
                'error_count': len(key_info.get('errors', []))
            }
            
            stats['keys_info'].append(key_stats)
        
        return stats
    
    def save_keys(self):
        """Salva chaves criptografadas"""
        try:
            data = json.dumps(self.keys_cache, indent=2)
            encrypted_data = self._encrypt_data(data)
            
            # Cria backup do arquivo anterior
            if self.storage_file.exists():
                backup_file = self.storage_file.with_suffix('.bak')
                self.storage_file.rename(backup_file)
            
            # Salva novo arquivo
            with open(self.storage_file, 'wb') as f:
                f.write(encrypted_data)
            
            # Define permissões restritivas
            try:
                os.chmod(self.storage_file, 0o600)
            except OSError:
                pass  # Windows pode não suportar
                
        except Exception as e:
            logger.error(f"Erro ao salvar chaves: {e}")
    
    def load_keys(self):
        """Carrega chaves criptografadas"""
        try:
            if not self.storage_file.exists():
                self.keys_cache = []
                return
            
            with open(self.storage_file, 'rb') as f:
                encrypted_data = f.read()
            
            data = self._decrypt_data(encrypted_data)
            self.keys_cache = json.loads(data)
            
            logger.info(f"Carregadas {len(self.keys_cache)} chaves")
            
        except Exception as e:
            logger.error(f"Erro ao carregar chaves: {e}")
            self.keys_cache = []
    
    def _validate_api_key(self, api_key: str) -> bool:
        """Valida formato da chave de API"""
        if not api_key or not isinstance(api_key, str):
            return False
        
        # Remove espaços
        api_key = api_key.strip()
        
        # Verifica tamanho mínimo
        if len(api_key) < 20:
            return False
        
        # Verifica se contém apenas caracteres válidos
        import re
        if not re.match(r'^[A-Za-z0-9_-]+$', api_key):
            return False
        
        return True
    
    def test_key(self, api_key: str) -> bool:
        """Testa se chave de API funciona"""
        try:
            import google.generativeai as genai
            
            # Configura chave temporariamente
            genai.configure(api_key=api_key)
            
            # Tenta fazer uma requisição simples
            model = genai.GenerativeModel('gemini-pro')
            response = model.generate_content("Test")
            
            return bool(response.text)
            
        except Exception as e:
            logger.error(f"Erro ao testar chave: {e}")
            return False
    
    def cleanup_old_errors(self, days: int = 7):
        """Remove erros antigos das chaves"""
        cutoff_date = datetime.now() - timedelta(days=days)
        
        for key_info in self.keys_cache:
            if 'errors' in key_info:
                old_errors = key_info['errors']
                new_errors = []
                
                for error in old_errors:
                    try:
                        error_date = datetime.fromisoformat(error['timestamp'])
                        if error_date > cutoff_date:
                            new_errors.append(error)
                    except (ValueError, KeyError):
                        # Mantém erros com timestamp inválido
                        new_errors.append(error)
                
                key_info['errors'] = new_errors
                
                # Reativa chave se não há erros recentes
                if not new_errors and key_info['status'] == 'disabled':
                    key_info['status'] = 'active'
                    logger.info("Chave reativada após limpeza de erros")
        
        self.save_keys()
    
    def export_keys(self, export_file: str, include_stats: bool = True) -> bool:
        """Exporta chaves para arquivo (não criptografado - cuidado!)"""
        try:
            export_data = {
                'export_date': datetime.now().isoformat(),
                'keys': []
            }
            
            for key_info in self.keys_cache:
                key_export = {
                    'description': key_info.get('description', ''),
                    'status': key_info['status']
                }
                
                if include_stats:
                    key_export.update({
                        'added_date': key_info.get('added_date'),
                        'usage_count': key_info.get('usage_count', 0),
                        'last_used': key_info.get('last_used'),
                        'error_count': len(key_info.get('errors', []))
                    })
                
                # NÃO inclui a chave real por segurança
                export_data['keys'].append(key_export)
            
            with open(export_file, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Estatísticas exportadas para {export_file}")
            return True
            
        except Exception as e:
            logger.error(f"Erro ao exportar: {e}")
            return False

# Instância global
api_manager = APIKeyManager()