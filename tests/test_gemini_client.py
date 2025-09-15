# -*- coding: utf-8 -*-
"""
Testes para o módulo GeminiClient
"""

import pytest
import time
from unittest.mock import Mock, patch, MagicMock
import json
from datetime import datetime, timedelta

from core.gemini_client import GeminiClient, APIKeyInfo, APIStatus
from exceptions import APIError, RateLimitError, AuthenticationError

class TestGeminiClient:
    """Testes para a classe GeminiClient"""
    
    def setup_method(self):
        """Configuração para cada teste"""
        self.api_keys = [
            "test_key_1",
            "test_key_2",
            "test_key_3"
        ]
        self.client = GeminiClient(self.api_keys)
    
    def teardown_method(self):
        """Limpeza após cada teste"""
        # Reset circuit breaker state
        self.client.circuit_breaker_open = False
        self.client.circuit_breaker_failures = 0
        self.client.circuit_breaker_last_failure = None
    
    # Testes de inicialização
    def test_init_with_api_keys(self):
        """Testa inicialização com chaves de API"""
        assert len(self.client.api_keys) == 3
        assert self.client.current_key_index == 0
        assert self.client.rate_limiter is not None
        assert self.client.circuit_breaker_open == False
    
    def test_init_without_api_keys(self):
        """Testa inicialização sem chaves de API"""
        with pytest.raises(ValueError, match="Pelo menos uma chave de API é necessária"):
            GeminiClient([])
    
    def test_init_with_none_api_keys(self):
        """Testa inicialização com None"""
        with pytest.raises(ValueError, match="Pelo menos uma chave de API é necessária"):
            GeminiClient(None)
    
    # Testes de rotação de chaves
    def test_get_current_api_key(self):
        """Testa obtenção da chave atual"""
        assert self.client.get_current_api_key() == "test_key_1"
    
    def test_rotate_api_key(self):
        """Testa rotação de chaves"""
        initial_key = self.client.get_current_api_key()
        self.client.rotate_api_key()
        new_key = self.client.get_current_api_key()
        
        assert new_key != initial_key
        assert new_key == "test_key_2"
    
    def test_rotate_api_key_wrap_around(self):
        """Testa rotação que volta ao início"""
        # Roda todas as chaves
        self.client.current_key_index = 2
        self.client.rotate_api_key()
        
        assert self.client.current_key_index == 0
        assert self.client.get_current_api_key() == "test_key_1"
    
    # Testes de rate limiting
    def test_rate_limiter_allows_request(self):
        """Testa se rate limiter permite requisição"""
        # Primeira requisição deve ser permitida
        assert self.client.rate_limiter.can_make_request() == True
    
    def test_rate_limiter_blocks_excessive_requests(self):
        """Testa se rate limiter bloqueia requisições excessivas"""
        # Simula muitas requisições
        for _ in range(65):  # Mais que o limite de 60/min
            self.client.rate_limiter.record_request()
        
        assert self.client.rate_limiter.can_make_request() == False
    
    def test_rate_limiter_resets_after_time(self):
        """Testa se rate limiter reseta após tempo"""
        # Simula requisições até o limite
        for _ in range(60):
            self.client.rate_limiter.record_request()
        
        # Deve estar bloqueado
        assert self.client.rate_limiter.can_make_request() == False
        
        # Simula passagem de tempo
        self.client.rate_limiter.requests = []
        
        # Agora deve permitir
        assert self.client.rate_limiter.can_make_request() == True
    
    # Testes de circuit breaker
    def test_circuit_breaker_opens_after_failures(self):
        """Testa se circuit breaker abre após falhas"""
        # Simula falhas consecutivas
        for _ in range(5):
            self.client.record_failure()
        
        assert self.client.circuit_breaker_open == True
    
    def test_circuit_breaker_stays_closed_with_few_failures(self):
        """Testa se circuit breaker permanece fechado com poucas falhas"""
        # Simula poucas falhas
        for _ in range(3):
            self.client.record_failure()
        
        assert self.client.circuit_breaker_open == False
    
    def test_circuit_breaker_resets_after_timeout(self):
        """Testa se circuit breaker reseta após timeout"""
        # Abre o circuit breaker
        for _ in range(5):
            self.client.record_failure()
        
        assert self.client.circuit_breaker_open == True
        
        # Simula passagem de tempo
        self.client.circuit_breaker_last_failure = datetime.now() - timedelta(minutes=6)
        
        # Deve permitir tentativa
        assert self.client.is_circuit_breaker_open() == False
    
    # Testes de requisições HTTP
    @patch('requests.post')
    def test_make_request_success(self, mock_post):
        """Testa requisição bem-sucedida"""
        # Mock response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'candidates': [{
                'content': {
                    'parts': [{'text': 'Resposta do Gemini'}]
                }
            }]
        }
        mock_post.return_value = mock_response
        
        response = self.client.make_request("Teste de prompt")
        
        assert response is not None
        assert mock_post.called
    
    @patch('requests.post')
    def test_make_request_rate_limit_error(self, mock_post):
        """Testa tratamento de erro de rate limit"""
        # Mock response com erro 429
        mock_response = Mock()
        mock_response.status_code = 429
        mock_response.text = "Rate limit exceeded"
        mock_post.return_value = mock_response
        
        with pytest.raises(RateLimitError):
            self.client.make_request("Teste")
    
    @patch('requests.post')
    def test_make_request_auth_error(self, mock_post):
        """Testa tratamento de erro de autenticação"""
        # Mock response com erro 401
        mock_response = Mock()
        mock_response.status_code = 401
        mock_response.text = "Invalid API key"
        mock_post.return_value = mock_response
        
        with pytest.raises(AuthenticationError):
            self.client.make_request("Teste")
    
    @patch('requests.post')
    def test_make_request_server_error(self, mock_post):
        """Testa tratamento de erro do servidor"""
        # Mock response com erro 500
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.text = "Internal server error"
        mock_post.return_value = mock_response
        
        with pytest.raises(APIError):
            self.client.make_request("Teste")
    
    @patch('requests.post')
    def test_make_request_connection_error(self, mock_post):
        """Testa tratamento de erro de conexão"""
        import requests
        mock_post.side_effect = requests.ConnectionError("Connection failed")
        
        with pytest.raises(APIError):
            self.client.make_request("Teste")
    
    @patch('requests.post')
    def test_make_request_timeout(self, mock_post):
        """Testa tratamento de timeout"""
        import requests
        mock_post.side_effect = requests.Timeout("Request timeout")
        
        with pytest.raises(APIError):
            self.client.make_request("Teste")
    
    # Testes de retry logic
    @patch('requests.post')
    def test_make_request_with_retry_success(self, mock_post):
        """Testa retry bem-sucedido após falha"""
        # Primeira chamada falha, segunda sucede
        mock_response_fail = Mock()
        mock_response_fail.status_code = 500
        mock_response_fail.text = "Server error"
        
        mock_response_success = Mock()
        mock_response_success.status_code = 200
        mock_response_success.json.return_value = {
            'candidates': [{
                'content': {
                    'parts': [{'text': 'Sucesso no retry'}]
                }
            }]
        }
        
        mock_post.side_effect = [mock_response_fail, mock_response_success]
        
        response = self.client.make_request_with_retry("Teste")
        
        assert response is not None
        assert mock_post.call_count == 2
    
    @patch('requests.post')
    def test_make_request_with_retry_all_fail(self, mock_post):
        """Testa quando todas as tentativas de retry falham"""
        # Todas as tentativas falham
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.text = "Server error"
        mock_post.return_value = mock_response
        
        with pytest.raises(APIError):
            self.client.make_request_with_retry("Teste")
        
        # Deve ter tentado 3 vezes (configuração padrão)
        assert mock_post.call_count == 3
    
    @patch('requests.post')
    def test_make_request_with_retry_rotates_keys(self, mock_post):
        """Testa se retry roda as chaves de API"""
        # Simula erro de autenticação que força rotação
        mock_response = Mock()
        mock_response.status_code = 401
        mock_response.text = "Invalid API key"
        mock_post.return_value = mock_response
        
        initial_key_index = self.client.current_key_index
        
        with pytest.raises(AuthenticationError):
            self.client.make_request_with_retry("Teste")
        
        # Chave deve ter sido rotacionada
        assert self.client.current_key_index != initial_key_index
    
    # Testes de análise de texto
    @patch.object(GeminiClient, 'make_request_with_retry')
    def test_analyze_bank_statement_success(self, mock_request):
        """Testa análise bem-sucedida de extrato"""
        # Mock response
        mock_response = {
            'candidates': [{
                'content': {
                    'parts': [{
                        'text': json.dumps({
                            'bank_name': 'Banco do Brasil',
                            'account_number': '12345-6',
                            'period': 'Janeiro 2024',
                            'transactions': [
                                {
                                    'date': '2024-01-15',
                                    'description': 'PIX Recebido',
                                    'amount': 100.00,
                                    'type': 'credit'
                                }
                            ]
                        })
                    }]
                }
            }]
        }
        mock_request.return_value = mock_response
        
        text = "Banco do Brasil - Extrato Janeiro 2024"
        result = self.client.analyze_bank_statement(text)
        
        assert result is not None
        assert 'bank_name' in result
        assert result['bank_name'] == 'Banco do Brasil'
        assert mock_request.called
    
    @patch.object(GeminiClient, 'make_request_with_retry')
    def test_analyze_bank_statement_invalid_json(self, mock_request):
        """Testa tratamento de JSON inválido na resposta"""
        # Mock response com JSON inválido
        mock_response = {
            'candidates': [{
                'content': {
                    'parts': [{
                        'text': 'Resposta inválida não-JSON'
                    }]
                }
            }]
        }
        mock_request.return_value = mock_response
        
        text = "Texto de teste"
        result = self.client.analyze_bank_statement(text)
        
        # Deve usar fallback regex
        assert result is not None
        assert isinstance(result, dict)
    
    @patch.object(GeminiClient, 'make_request_with_retry')
    def test_analyze_bank_statement_api_error(self, mock_request):
        """Testa tratamento de erro da API"""
        mock_request.side_effect = APIError("API Error")
        
        text = "Texto de teste"
        result = self.client.analyze_bank_statement(text)
        
        # Deve usar fallback regex
        assert result is not None
        assert isinstance(result, dict)
    
    # Testes de fallback regex
    def test_fallback_regex_analysis_banco_do_brasil(self):
        """Testa análise regex para Banco do Brasil"""
        text = """
        Banco do Brasil
        Agência: 1234-5
        Conta: 67890-1
        Período: Janeiro 2024
        
        15/01/2024 PIX Recebido +100,00
        16/01/2024 Compra Débito -50,00
        """
        
        result = self.client.fallback_regex_analysis(text)
        
        assert result['bank_name'] == 'Banco do Brasil'
        assert '1234-5' in result['account_info']
        assert '67890-1' in result['account_info']
        assert len(result['transactions']) >= 2
    
    def test_fallback_regex_analysis_caixa(self):
        """Testa análise regex para Caixa Econômica"""
        text = """
        CAIXA ECONÔMICA FEDERAL
        Agência: 0001
        Conta: 12345-6
        
        Data: 15/01/2024
        Histórico: Depósito
        Valor: R$ 200,00
        """
        
        result = self.client.fallback_regex_analysis(text)
        
        assert 'CAIXA' in result['bank_name']
        assert '0001' in result['account_info']
        assert len(result['transactions']) >= 1
    
    def test_fallback_regex_analysis_no_matches(self):
        """Testa análise regex sem correspondências"""
        text = "Texto sem informações bancárias relevantes"
        
        result = self.client.fallback_regex_analysis(text)
        
        assert result['bank_name'] == 'Não identificado'
        assert result['account_info'] == 'Não identificado'
        assert len(result['transactions']) == 0
    
    # Testes de parsing de resposta
    def test_parse_response_valid_json(self):
        """Testa parsing de resposta com JSON válido"""
        response = {
            'candidates': [{
                'content': {
                    'parts': [{
                        'text': json.dumps({'bank_name': 'Teste', 'transactions': []})
                    }]
                }
            }]
        }
        
        result = self.client.parse_response(response)
        
        assert result['bank_name'] == 'Teste'
        assert 'transactions' in result
    
    def test_parse_response_no_candidates(self):
        """Testa parsing de resposta sem candidatos"""
        response = {'candidates': []}
        
        with pytest.raises(APIError, match="Resposta da API não contém candidatos"):
            self.client.parse_response(response)
    
    def test_parse_response_no_content(self):
        """Testa parsing de resposta sem conteúdo"""
        response = {
            'candidates': [{
                'content': {'parts': []}
            }]
        }
        
        with pytest.raises(APIError, match="Resposta da API não contém texto"):
            self.client.parse_response(response)
    
    def test_parse_response_invalid_structure(self):
        """Testa parsing de resposta com estrutura inválida"""
        response = {'invalid': 'structure'}
        
        with pytest.raises(APIError):
            self.client.parse_response(response)
    
    # Testes de informações de API key
    def test_get_api_key_info(self):
        """Testa obtenção de informações da chave de API"""
        info = self.client.get_api_key_info()
        
        assert isinstance(info, APIKeyInfo)
        assert info.current_key == "test_key_1"
        assert info.total_keys == 3
        assert info.current_index == 0
        assert info.status == APIStatus.ACTIVE
    
    def test_get_api_key_info_circuit_breaker_open(self):
        """Testa informações quando circuit breaker está aberto"""
        self.client.circuit_breaker_open = True
        
        info = self.client.get_api_key_info()
        
        assert info.status == APIStatus.CIRCUIT_BREAKER_OPEN
    
    # Testes de configuração
    def test_client_with_custom_config(self):
        """Testa cliente com configuração customizada"""
        custom_config = {
            'gemini': {
                'max_retries': 5,
                'retry_delay': 2.0,
                'timeout': 60,
                'rate_limit_per_minute': 30
            }
        }
        
        client = GeminiClient(self.api_keys, custom_config)
        
        assert client.config['gemini']['max_retries'] == 5
        assert client.config['gemini']['retry_delay'] == 2.0
    
    # Testes de performance
    @patch.object(GeminiClient, 'make_request_with_retry')
    def test_analyze_large_text_performance(self, mock_request):
        """Testa performance com texto grande"""
        # Mock response
        mock_response = {
            'candidates': [{
                'content': {
                    'parts': [{
                        'text': json.dumps({'bank_name': 'Teste', 'transactions': []})
                    }]
                }
            }]
        }
        mock_request.return_value = mock_response
        
        # Texto grande (simula extrato longo)
        large_text = "Linha de extrato\n" * 10000
        
        start_time = time.time()
        result = self.client.analyze_bank_statement(large_text)
        end_time = time.time()
        
        # Deve processar em tempo razoável
        assert (end_time - start_time) < 10.0
        assert result is not None
    
    # Testes de integração
    @patch('requests.post')
    def test_full_analysis_workflow(self, mock_post):
        """Testa fluxo completo de análise"""
        # Mock response bem-sucedida
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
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
        mock_post.return_value = mock_response
        
        # Texto de extrato bancário
        bank_text = """
        Banco do Brasil
        Extrato de Conta Corrente
        Agência: 1234-5 Conta: 12345-6
        Período: Janeiro 2024
        
        Saldo Anterior: R$ 1.000,00
        
        15/01/2024 PIX Recebido João Silva +100,00
        16/01/2024 Compra Débito Supermercado -50,00
        
        Saldo Atual: R$ 1.050,00
        """
        
        # Executa análise
        result = self.client.analyze_bank_statement(bank_text)
        
        # Verifica resultados
        assert result['bank_name'] == 'Banco do Brasil'
        assert result['account_number'] == '12345-6'
        assert result['agency'] == '1234-5'
        assert len(result['transactions']) == 2
        assert result['balance']['initial'] == 1000.00
        assert result['balance']['final'] == 1050.00
        
        # Verifica transações
        transactions = result['transactions']
        assert transactions[0]['description'] == 'PIX Recebido'
        assert transactions[0]['amount'] == 100.00
        assert transactions[1]['description'] == 'Compra Débito'
        assert transactions[1]['amount'] == -50.00

if __name__ == "__main__":
    pytest.main([__file__, "-v"])