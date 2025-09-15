# -*- coding: utf-8 -*-
"""
Testes para o módulo APIKeyManager
"""

import pytest
import tempfile
import json
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta

from core.api_manager import APIKeyManager, api_manager
from exceptions import APIError, AuthenticationError

class TestAPIKeyManager:
    """Testes para a classe APIKeyManager"""
    
    def setup_method(self):
        """Configuração para cada teste"""
        self.temp_dir = tempfile.mkdtemp()
        self.config_file = Path(self.temp_dir) / "api_keys.json"
        
        # Cria manager com arquivo temporário
        self.manager = APIKeyManager(str(self.config_file))
        
        # Chaves de teste
        self.test_keys = [
            "AIzaSyTest1234567890abcdef",
            "AIzaSyTest0987654321fedcba",
            "AIzaSyTestABCDEF1234567890"
        ]
    
    def teardown_method(self):
        """Limpeza após cada teste"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    # Testes de inicialização
    def test_init_creates_config_file(self):
        """Testa se inicialização cria arquivo de configuração"""
        assert self.config_file.exists()
        
        # Verifica conteúdo inicial
        with open(self.config_file, 'r') as f:
            data = json.load(f)
        
        assert 'api_keys' in data
        assert 'metadata' in data
        assert isinstance(data['api_keys'], list)
    
    def test_init_with_existing_config(self):
        """Testa inicialização com arquivo existente"""
        # Cria arquivo de configuração manualmente
        config_data = {
            'api_keys': [
                {
                    'key': self.manager.encrypt_key("test_key_1"),
                    'name': 'Test Key 1',
                    'created_at': datetime.now().isoformat(),
                    'last_used': None,
                    'usage_count': 0,
                    'is_active': True
                }
            ],
            'metadata': {
                'created_at': datetime.now().isoformat(),
                'last_modified': datetime.now().isoformat(),
                'total_keys': 1
            }
        }
        
        with open(self.config_file, 'w') as f:
            json.dump(config_data, f)
        
        # Cria novo manager
        manager = APIKeyManager(str(self.config_file))
        
        assert len(manager.get_all_keys()) == 1
    
    # Testes de criptografia
    def test_encrypt_decrypt_key(self):
        """Testa criptografia e descriptografia de chaves"""
        original_key = "AIzaSyTest1234567890abcdef"
        
        # Criptografa
        encrypted = self.manager.encrypt_key(original_key)
        assert encrypted != original_key
        assert len(encrypted) > len(original_key)
        
        # Descriptografa
        decrypted = self.manager.decrypt_key(encrypted)
        assert decrypted == original_key
    
    def test_encrypt_empty_key(self):
        """Testa criptografia de chave vazia"""
        with pytest.raises(ValueError, match="Chave de API não pode estar vazia"):
            self.manager.encrypt_key("")
    
    def test_decrypt_invalid_key(self):
        """Testa descriptografia de chave inválida"""
        with pytest.raises(Exception):  # Pode ser ValueError ou outro erro de criptografia
            self.manager.decrypt_key("chave_invalida")
    
    # Testes de adição de chaves
    def test_add_key_success(self):
        """Testa adição bem-sucedida de chave"""
        key = self.test_keys[0]
        
        result = self.manager.add_key(key, "Chave de Teste")
        
        assert result == True
        assert len(self.manager.get_all_keys()) == 1
        
        # Verifica se foi salva
        keys = self.manager.get_all_keys()
        assert keys[0]['name'] == "Chave de Teste"
        assert keys[0]['is_active'] == True
    
    def test_add_key_duplicate(self):
        """Testa adição de chave duplicada"""
        key = self.test_keys[0]
        
        # Adiciona primeira vez
        self.manager.add_key(key, "Primeira")
        
        # Tenta adicionar novamente
        result = self.manager.add_key(key, "Segunda")
        
        assert result == False
        assert len(self.manager.get_all_keys()) == 1
    
    def test_add_key_invalid_format(self):
        """Testa adição de chave com formato inválido"""
        invalid_keys = [
            "chave_muito_curta",
            "AIzaSy",  # Muito curta
            "InvalidPrefix1234567890abcdef",  # Prefixo inválido
            "AIzaSy!@#$%^&*()",  # Caracteres inválidos
        ]
        
        for invalid_key in invalid_keys:
            with pytest.raises(ValueError):
                self.manager.add_key(invalid_key, "Teste")
    
    def test_add_multiple_keys(self):
        """Testa adição de múltiplas chaves"""
        for i, key in enumerate(self.test_keys):
            result = self.manager.add_key(key, f"Chave {i+1}")
            assert result == True
        
        assert len(self.manager.get_all_keys()) == 3
    
    # Testes de remoção de chaves
    def test_remove_key_success(self):
        """Testa remoção bem-sucedida de chave"""
        key = self.test_keys[0]
        self.manager.add_key(key, "Teste")
        
        result = self.manager.remove_key(key)
        
        assert result == True
        assert len(self.manager.get_all_keys()) == 0
    
    def test_remove_key_not_found(self):
        """Testa remoção de chave inexistente"""
        result = self.manager.remove_key("chave_inexistente")
        
        assert result == False
    
    def test_remove_key_by_name(self):
        """Testa remoção de chave por nome"""
        key = self.test_keys[0]
        self.manager.add_key(key, "Chave para Remover")
        
        result = self.manager.remove_key_by_name("Chave para Remover")
        
        assert result == True
        assert len(self.manager.get_all_keys()) == 0
    
    # Testes de validação
    def test_validate_key_format_valid(self):
        """Testa validação de formato válido"""
        valid_keys = [
            "AIzaSyTest1234567890abcdef",
            "AIzaSyABCDEF1234567890abcdef1234567890",
            "AIzaSy" + "a" * 33  # Tamanho mínimo
        ]
        
        for key in valid_keys:
            assert self.manager.validate_key_format(key) == True
    
    def test_validate_key_format_invalid(self):
        """Testa validação de formato inválido"""
        invalid_keys = [
            "",  # Vazia
            "AIzaSy",  # Muito curta
            "InvalidPrefix1234567890",  # Prefixo inválido
            "AIzaSy!@#$%^&*()",  # Caracteres inválidos
            "AIzaSy" + "a" * 100  # Muito longa
        ]
        
        for key in invalid_keys:
            assert self.manager.validate_key_format(key) == False
    
    @patch('requests.get')
    def test_test_key_success(self, mock_get):
        """Testa teste bem-sucedido de chave"""
        # Mock response bem-sucedida
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'models': []}
        mock_get.return_value = mock_response
        
        key = self.test_keys[0]
        result = self.manager.test_key(key)
        
        assert result == True
    
    @patch('requests.get')
    def test_test_key_invalid(self, mock_get):
        """Testa teste de chave inválida"""
        # Mock response de erro
        mock_response = Mock()
        mock_response.status_code = 401
        mock_response.text = "Invalid API key"
        mock_get.return_value = mock_response
        
        key = "chave_invalida"
        result = self.manager.test_key(key)
        
        assert result == False
    
    @patch('requests.get')
    def test_test_key_connection_error(self, mock_get):
        """Testa teste com erro de conexão"""
        import requests
        mock_get.side_effect = requests.ConnectionError("Connection failed")
        
        key = self.test_keys[0]
        result = self.manager.test_key(key)
        
        assert result == False
    
    # Testes de obtenção de chaves
    def test_get_all_keys_empty(self):
        """Testa obtenção de chaves quando não há nenhuma"""
        keys = self.manager.get_all_keys()
        
        assert isinstance(keys, list)
        assert len(keys) == 0
    
    def test_get_all_keys_with_data(self):
        """Testa obtenção de chaves com dados"""
        # Adiciona chaves
        for i, key in enumerate(self.test_keys):
            self.manager.add_key(key, f"Chave {i+1}")
        
        keys = self.manager.get_all_keys()
        
        assert len(keys) == 3
        for key_data in keys:
            assert 'name' in key_data
            assert 'created_at' in key_data
            assert 'is_active' in key_data
            assert 'usage_count' in key_data
    
    def test_get_active_keys_only(self):
        """Testa obtenção apenas de chaves ativas"""
        # Adiciona chaves
        self.manager.add_key(self.test_keys[0], "Ativa")
        self.manager.add_key(self.test_keys[1], "Inativa")
        
        # Desativa uma chave
        self.manager.deactivate_key(self.test_keys[1])
        
        active_keys = self.manager.get_active_keys()
        
        assert len(active_keys) == 1
        assert active_keys[0]['name'] == "Ativa"
    
    def test_get_key_by_name(self):
        """Testa obtenção de chave por nome"""
        key = self.test_keys[0]
        self.manager.add_key(key, "Chave Específica")
        
        found_key = self.manager.get_key_by_name("Chave Específica")
        
        assert found_key is not None
        assert found_key['name'] == "Chave Específica"
    
    def test_get_key_by_name_not_found(self):
        """Testa obtenção de chave inexistente por nome"""
        found_key = self.manager.get_key_by_name("Inexistente")
        
        assert found_key is None
    
    # Testes de ativação/desativação
    def test_activate_deactivate_key(self):
        """Testa ativação e desativação de chave"""
        key = self.test_keys[0]
        self.manager.add_key(key, "Teste")
        
        # Desativa
        result = self.manager.deactivate_key(key)
        assert result == True
        
        key_data = self.manager.get_key_by_name("Teste")
        assert key_data['is_active'] == False
        
        # Ativa novamente
        result = self.manager.activate_key(key)
        assert result == True
        
        key_data = self.manager.get_key_by_name("Teste")
        assert key_data['is_active'] == True
    
    def test_activate_nonexistent_key(self):
        """Testa ativação de chave inexistente"""
        result = self.manager.activate_key("chave_inexistente")
        assert result == False
    
    # Testes de uso de chaves
    def test_record_key_usage(self):
        """Testa registro de uso de chave"""
        key = self.test_keys[0]
        self.manager.add_key(key, "Teste")
        
        # Registra uso
        self.manager.record_key_usage(key)
        
        key_data = self.manager.get_key_by_name("Teste")
        assert key_data['usage_count'] == 1
        assert key_data['last_used'] is not None
    
    def test_record_multiple_usages(self):
        """Testa registro de múltiplos usos"""
        key = self.test_keys[0]
        self.manager.add_key(key, "Teste")
        
        # Registra múltiplos usos
        for _ in range(5):
            self.manager.record_key_usage(key)
        
        key_data = self.manager.get_key_by_name("Teste")
        assert key_data['usage_count'] == 5
    
    def test_get_usage_statistics(self):
        """Testa obtenção de estatísticas de uso"""
        # Adiciona chaves e registra usos
        for i, key in enumerate(self.test_keys):
            self.manager.add_key(key, f"Chave {i+1}")
            for _ in range(i + 1):  # Usos diferentes para cada chave
                self.manager.record_key_usage(key)
        
        stats = self.manager.get_usage_statistics()
        
        assert 'total_keys' in stats
        assert 'active_keys' in stats
        assert 'total_usage' in stats
        assert 'most_used_key' in stats
        
        assert stats['total_keys'] == 3
        assert stats['active_keys'] == 3
        assert stats['total_usage'] == 6  # 1 + 2 + 3
    
    # Testes de limpeza
    def test_cleanup_unused_keys(self):
        """Testa limpeza de chaves não utilizadas"""
        # Adiciona chaves
        for i, key in enumerate(self.test_keys):
            self.manager.add_key(key, f"Chave {i+1}")
        
        # Usa apenas uma chave
        self.manager.record_key_usage(self.test_keys[0])
        
        # Simula chaves antigas (modifica diretamente para teste)
        keys_data = self.manager.get_all_keys()
        for key_data in keys_data[1:]:  # Pula a primeira (usada)
            key_data['created_at'] = (datetime.now() - timedelta(days=31)).isoformat()
        
        # Salva mudanças
        self.manager.save_config()
        
        # Executa limpeza
        removed = self.manager.cleanup_unused_keys(days=30)
        
        assert len(removed) >= 1
        assert len(self.manager.get_all_keys()) < 3
    
    def test_cleanup_invalid_keys(self):
        """Testa limpeza de chaves inválidas"""
        # Adiciona chaves válidas
        self.manager.add_key(self.test_keys[0], "Válida")
        
        # Adiciona chave inválida manualmente (simula corrupção)
        invalid_key_data = {
            'key': 'chave_corrompida',
            'name': 'Corrompida',
            'created_at': datetime.now().isoformat(),
            'last_used': None,
            'usage_count': 0,
            'is_active': True
        }
        
        # Adiciona diretamente aos dados
        with open(self.config_file, 'r') as f:
            config = json.load(f)
        
        config['api_keys'].append(invalid_key_data)
        
        with open(self.config_file, 'w') as f:
            json.dump(config, f)
        
        # Recarrega manager
        self.manager.load_config()
        
        # Executa limpeza
        removed = self.manager.cleanup_invalid_keys()
        
        assert len(removed) >= 1
        # Deve manter apenas a chave válida
        valid_keys = [k for k in self.manager.get_all_keys() if k['name'] == 'Válida']
        assert len(valid_keys) == 1
    
    # Testes de exportação/importação
    def test_export_keys(self):
        """Testa exportação de chaves"""
        # Adiciona chaves
        for i, key in enumerate(self.test_keys):
            self.manager.add_key(key, f"Chave {i+1}")
        
        export_file = Path(self.temp_dir) / "export.json"
        result = self.manager.export_keys(str(export_file))
        
        assert result == True
        assert export_file.exists()
        
        # Verifica conteúdo
        with open(export_file, 'r') as f:
            export_data = json.load(f)
        
        assert 'api_keys' in export_data
        assert 'metadata' in export_data
        assert len(export_data['api_keys']) == 3
    
    def test_export_keys_no_sensitive_data(self):
        """Testa se exportação não inclui dados sensíveis"""
        self.manager.add_key(self.test_keys[0], "Teste")
        
        export_file = Path(self.temp_dir) / "export.json"
        self.manager.export_keys(str(export_file), include_keys=False)
        
        with open(export_file, 'r') as f:
            export_data = json.load(f)
        
        # Não deve conter chaves reais
        for key_data in export_data['api_keys']:
            assert 'key' not in key_data or key_data['key'] == '[REDACTED]'
    
    def test_import_keys(self):
        """Testa importação de chaves"""
        # Cria arquivo de importação
        import_data = {
            'api_keys': [
                {
                    'key': self.manager.encrypt_key(self.test_keys[0]),
                    'name': 'Importada 1',
                    'created_at': datetime.now().isoformat(),
                    'last_used': None,
                    'usage_count': 0,
                    'is_active': True
                }
            ],
            'metadata': {
                'exported_at': datetime.now().isoformat(),
                'total_keys': 1
            }
        }
        
        import_file = Path(self.temp_dir) / "import.json"
        with open(import_file, 'w') as f:
            json.dump(import_data, f)
        
        result = self.manager.import_keys(str(import_file))
        
        assert result == True
        assert len(self.manager.get_all_keys()) == 1
        
        imported_key = self.manager.get_key_by_name("Importada 1")
        assert imported_key is not None
    
    # Testes de tratamento de erros
    def test_load_config_corrupted_file(self):
        """Testa carregamento de arquivo corrompido"""
        # Corrompe arquivo
        with open(self.config_file, 'w') as f:
            f.write("json inválido {")
        
        # Deve criar nova configuração
        self.manager.load_config()
        
        assert len(self.manager.get_all_keys()) == 0
    
    def test_save_config_permission_error(self):
        """Testa erro de permissão ao salvar"""
        with patch('builtins.open', side_effect=PermissionError("Permission denied")):
            with pytest.raises(Exception):
                self.manager.save_config()
    
    # Testes do manager global
    def test_global_api_manager(self):
        """Testa instância global do manager"""
        assert api_manager is not None
        assert isinstance(api_manager, APIKeyManager)
    
    def test_global_manager_operations(self):
        """Testa operações com manager global"""
        # Adiciona chave
        result = api_manager.add_key(self.test_keys[0], "Global Test")
        assert result == True
        
        # Verifica se foi adicionada
        keys = api_manager.get_all_keys()
        global_key = next((k for k in keys if k['name'] == 'Global Test'), None)
        assert global_key is not None
        
        # Remove chave
        api_manager.remove_key(self.test_keys[0])
    
    # Testes de configuração
    def test_manager_with_custom_config(self):
        """Testa manager com configuração customizada"""
        custom_config = {
            'api_keys': {
                'encryption_key': 'custom_key_for_testing',
                'max_keys': 10,
                'auto_cleanup': True
            }
        }
        
        manager = APIKeyManager(str(self.config_file), custom_config)
        
        assert manager.config['api_keys']['max_keys'] == 10
        assert manager.config['api_keys']['auto_cleanup'] == True
    
    # Testes de performance
    def test_large_number_of_keys_performance(self):
        """Testa performance com muitas chaves"""
        import time
        
        # Adiciona muitas chaves
        start_time = time.time()
        
        for i in range(50):
            key = f"AIzaSyTest{i:04d}" + "a" * 25
            self.manager.add_key(key, f"Chave {i}")
        
        end_time = time.time()
        
        # Deve processar em tempo razoável
        assert (end_time - start_time) < 5.0
        assert len(self.manager.get_all_keys()) == 50
    
    # Testes de integração
    def test_full_key_lifecycle(self):
        """Testa ciclo completo de vida de uma chave"""
        key = self.test_keys[0]
        
        # 1. Adiciona chave
        assert self.manager.add_key(key, "Teste Completo") == True
        
        # 2. Valida formato
        assert self.manager.validate_key_format(key) == True
        
        # 3. Testa chave (mock)
        with patch.object(self.manager, 'test_key', return_value=True):
            assert self.manager.test_key(key) == True
        
        # 4. Registra uso
        self.manager.record_key_usage(key)
        
        # 5. Verifica estatísticas
        stats = self.manager.get_usage_statistics()
        assert stats['total_usage'] == 1
        
        # 6. Desativa chave
        assert self.manager.deactivate_key(key) == True
        
        # 7. Verifica se está inativa
        key_data = self.manager.get_key_by_name("Teste Completo")
        assert key_data['is_active'] == False
        
        # 8. Reativa chave
        assert self.manager.activate_key(key) == True
        
        # 9. Exporta configuração
        export_file = Path(self.temp_dir) / "lifecycle_export.json"
        assert self.manager.export_keys(str(export_file)) == True
        
        # 10. Remove chave
        assert self.manager.remove_key(key) == True
        assert len(self.manager.get_all_keys()) == 0

if __name__ == "__main__":
    pytest.main([__file__, "-v"])