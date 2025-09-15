# -*- coding: utf-8 -*-
"""
Cliente para Google Gemini API com retry, rate limiting e rotação de chaves
"""

import json
import time
import logging
import asyncio
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

try:
    import google.generativeai as genai
    from google.generativeai.types import HarmCategory, HarmBlockThreshold
except ImportError:
    genai = None
    HarmCategory = None
    HarmBlockThreshold = None

from .data_models import ExtractData
from config.gemini_prompts import format_prompt, GEMINI_EXTRACT_PROMPT
from config.settings import config_manager

logger = logging.getLogger(__name__)

class APIStatus(Enum):
    """Status da API"""
    ACTIVE = "active"
    RATE_LIMITED = "rate_limited"
    QUOTA_EXCEEDED = "quota_exceeded"
    ERROR = "error"
    DISABLED = "disabled"

@dataclass
class APIKeyInfo:
    """Informações sobre uma chave de API"""
    key: str
    status: APIStatus = APIStatus.ACTIVE
    last_used: Optional[datetime] = None
    error_count: int = 0
    rate_limit_reset: Optional[datetime] = None
    daily_quota_used: int = 0
    daily_quota_limit: int = 1000
    
    def is_available(self) -> bool:
        """Verifica se a chave está disponível para uso"""
        if self.status == APIStatus.DISABLED:
            return False
        
        if self.status == APIStatus.RATE_LIMITED:
            if self.rate_limit_reset and datetime.now() < self.rate_limit_reset:
                return False
            else:
                self.status = APIStatus.ACTIVE
                self.rate_limit_reset = None
        
        if self.daily_quota_used >= self.daily_quota_limit:
            return False
        
        return True
    
    def mark_used(self):
        """Marca chave como usada"""
        self.last_used = datetime.now()
        self.daily_quota_used += 1
    
    def mark_error(self, error_type: str = "general"):
        """Marca erro na chave"""
        self.error_count += 1
        
        if error_type == "rate_limit":
            self.status = APIStatus.RATE_LIMITED
            self.rate_limit_reset = datetime.now() + timedelta(minutes=1)
        elif error_type == "quota_exceeded":
            self.status = APIStatus.QUOTA_EXCEEDED
        elif self.error_count >= 5:
            self.status = APIStatus.ERROR

class CircuitBreaker:
    """Circuit breaker para proteção da API"""
    
    def __init__(self, failure_threshold: int = 5, timeout: int = 300):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "closed"  # closed, open, half-open
    
    def call(self, func, *args, **kwargs):
        """Executa função com circuit breaker"""
        if self.state == "open":
            if self._should_attempt_reset():
                self.state = "half-open"
            else:
                raise Exception("Circuit breaker is open")
        
        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise e
    
    def _should_attempt_reset(self) -> bool:
        """Verifica se deve tentar resetar o circuit breaker"""
        return (self.last_failure_time and 
                datetime.now() - self.last_failure_time > timedelta(seconds=self.timeout))
    
    def _on_success(self):
        """Chamado em caso de sucesso"""
        self.failure_count = 0
        self.state = "closed"
    
    def _on_failure(self):
        """Chamado em caso de falha"""
        self.failure_count += 1
        self.last_failure_time = datetime.now()
        
        if self.failure_count >= self.failure_threshold:
            self.state = "open"

class GeminiClient:
    """Cliente para Google Gemini API com recursos avançados"""
    
    def __init__(self, api_keys: List[str] = None, rate_limit: float = 10.0):
        if not genai:
            raise ImportError("google-generativeai não está instalado")
        
        self.api_keys = [APIKeyInfo(key) for key in (api_keys or config_manager.get_api_keys())]
        self.rate_limit = rate_limit
        self.current_key_index = 0
        self.last_request_time = 0
        
        # Configurações
        self.max_retries = config_manager.get('api_settings.max_retries', 5)
        self.timeout = config_manager.get('api_settings.timeout_seconds', 30)
        
        # Circuit breaker
        self.circuit_breaker = CircuitBreaker(
            failure_threshold=config_manager.get('api_settings.circuit_breaker_threshold', 5),
            timeout=config_manager.get('api_settings.circuit_breaker_timeout', 300)
        )
        
        # Configuração do modelo
        self.model_name = "gemini-pro"
        self.generation_config = {
            "temperature": 0.1,
            "top_p": 0.8,
            "top_k": 40,
            "max_output_tokens": 2048,
        }
        
        # Configurações de segurança
        self.safety_settings = {
            HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
        } if HarmCategory and HarmBlockThreshold else {}
        
        if not self.api_keys:
            logger.warning("GeminiClient inicializado sem chaves de API")
        else:
            logger.info(f"GeminiClient inicializado com {len(self.api_keys)} chaves")
    
    def _get_available_key(self) -> Optional[APIKeyInfo]:
        """Obtém próxima chave disponível"""
        # Tenta a chave atual primeiro
        if self.api_keys[self.current_key_index].is_available():
            return self.api_keys[self.current_key_index]
        
        # Procura por chave disponível
        for i, key_info in enumerate(self.api_keys):
            if key_info.is_available():
                self.current_key_index = i
                return key_info
        
        return None
    
    def _rotate_key(self):
        """Rotaciona para próxima chave"""
        self.current_key_index = (self.current_key_index + 1) % len(self.api_keys)
        logger.info(f"Rotacionando para chave {self.current_key_index + 1}/{len(self.api_keys)}")
    
    def _wait_for_rate_limit(self):
        """Aguarda rate limit"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        
        if time_since_last < self.rate_limit:
            wait_time = self.rate_limit - time_since_last
            logger.debug(f"Aguardando rate limit: {wait_time:.2f}s")
            time.sleep(wait_time)
        
        self.last_request_time = time.time()
    
    def _make_request(self, prompt: str) -> str:
        """Faz requisição para a API"""
        key_info = self._get_available_key()
        if not key_info:
            raise Exception("Nenhuma chave de API disponível")
        
        # Configura a chave
        genai.configure(api_key=key_info.key)
        
        # Aguarda rate limit
        self._wait_for_rate_limit()
        
        try:
            # Cria modelo
            model = genai.GenerativeModel(
                model_name=self.model_name,
                generation_config=self.generation_config,
                safety_settings=self.safety_settings
            )
            
            # Faz requisição
            response = model.generate_content(prompt)
            
            if not response.text:
                raise Exception("Resposta vazia da API")
            
            key_info.mark_used()
            return response.text
            
        except Exception as e:
            error_msg = str(e).lower()
            
            if "quota" in error_msg or "limit" in error_msg:
                key_info.mark_error("quota_exceeded")
                logger.warning(f"Quota excedida para chave {self.current_key_index + 1}")
            elif "rate" in error_msg:
                key_info.mark_error("rate_limit")
                logger.warning(f"Rate limit para chave {self.current_key_index + 1}")
            else:
                key_info.mark_error()
                logger.error(f"Erro na API: {e}")
            
            raise e
    
    def analyze_extract(self, text: str, file_type: str = None) -> ExtractData:
        """Analisa extrato e retorna dados estruturados"""
        if not text or not text.strip():
            raise ValueError("Texto vazio para análise")
        
        # Se não há chaves de API, usa análise de fallback
        if not self.api_keys:
            logger.warning("Nenhuma chave de API disponível, usando análise de fallback")
            return self._fallback_analysis(text)
        
        # Limita tamanho do texto
        max_chars = 8000
        if len(text) > max_chars:
            text = text[:max_chars] + "\n[TEXTO TRUNCADO]..."
            logger.warning(f"Texto truncado para {max_chars} caracteres")
        
        # Formata prompt
        prompt = format_prompt(text, file_type)
        
        # Tenta fazer requisição com retry
        for attempt in range(self.max_retries):
            try:
                response_text = self.circuit_breaker.call(self._make_request, prompt)
                return self._parse_response(response_text, text)
                
            except Exception as e:
                logger.warning(f"Tentativa {attempt + 1}/{self.max_retries} falhou: {e}")
                
                if attempt < self.max_retries - 1:
                    # Rotaciona chave e tenta novamente
                    self._rotate_key()
                    
                    # Backoff exponencial
                    wait_time = 2 ** attempt
                    logger.info(f"Aguardando {wait_time}s antes da próxima tentativa")
                    time.sleep(wait_time)
                else:
                    # Última tentativa falhou, usa fallback
                    logger.error(f"Todas as tentativas falharam, usando análise local")
                    return self._fallback_analysis(text)
        
        # Não deveria chegar aqui
        return self._fallback_analysis(text)
    
    def _parse_response(self, response_text: str, original_text: str) -> ExtractData:
        """Converte resposta da API em ExtractData"""
        try:
            # Remove markdown se presente
            response_text = response_text.strip()
            if response_text.startswith('```json'):
                response_text = response_text[7:]
            if response_text.endswith('```'):
                response_text = response_text[:-3]
            
            # Parse JSON
            data = json.loads(response_text)
            
            # Converte datas
            data_inicio = None
            data_fim = None
            
            if data.get('data_inicio') and data['data_inicio'] != 'INDEFINIDO':
                try:
                    from datetime import datetime
                    data_inicio = datetime.strptime(data['data_inicio'], '%Y-%m-%d').date()
                except ValueError:
                    logger.warning(f"Data de início inválida: {data['data_inicio']}")
            
            if data.get('data_fim') and data['data_fim'] != 'INDEFINIDO':
                try:
                    from datetime import datetime
                    data_fim = datetime.strptime(data['data_fim'], '%Y-%m-%d').date()
                except ValueError:
                    logger.warning(f"Data de fim inválida: {data['data_fim']}")
            
            # Cria ExtractData
            extract_data = ExtractData(
                data_inicio=data_inicio,
                data_fim=data_fim,
                banco=data.get('banco', 'INDEFINIDO'),
                numero_conta=data.get('numero_conta', 'INDEFINIDO'),
                tipo_conta=data.get('tipo_conta', 'INDEFINIDO'),
                confianca=float(data.get('confianca', 0.0)),
                arquivo_original=""
            )
            
            logger.info(f"Análise concluída - Confiança: {extract_data.confianca:.2f}")
            return extract_data
            
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            logger.error(f"Erro ao parsear resposta da API: {e}")
            logger.debug(f"Resposta recebida: {response_text[:500]}...")
            return self._fallback_analysis(original_text)
    
    def _fallback_analysis(self, text: str) -> ExtractData:
        """Análise de fallback usando regex"""
        logger.info("Executando análise de fallback")
        
        import re
        from datetime import datetime
        
        # Padrões regex para extração
        patterns = {
            'banco': [
                r'BANCO DO BRASIL|BB',
                r'CAIXA ECONÔMICA|CEF',
                r'BRADESCO',
                r'ITAÚ|ITAU',
                r'SANTANDER',
                r'NUBANK',
                r'INTER'
            ],
            'conta': [
                r'Conta[:\s]+(\d+)',
                r'C/C[:\s]+(\d+)',
                r'Account[:\s]+(\d+)'
            ],
            'periodo': [
                r'(\d{2}/\d{2}/\d{4})\s*a\s*(\d{2}/\d{2}/\d{4})',
                r'de\s*(\d{2}/\d{2}/\d{4})\s*até\s*(\d{2}/\d{2}/\d{4})'
            ]
        }
        
        # Extrai banco
        banco = "INDEFINIDO"
        for pattern in patterns['banco']:
            if re.search(pattern, text, re.IGNORECASE):
                banco = config_manager.get_bank_name(pattern.split('|')[0])
                break
        
        # Extrai conta
        numero_conta = "INDEFINIDO"
        for pattern in patterns['conta']:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                numero_conta = match.group(1)
                break
        
        # Extrai período
        data_inicio = None
        data_fim = None
        for pattern in patterns['periodo']:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    data_inicio = datetime.strptime(match.group(1), '%d/%m/%Y').date()
                    data_fim = datetime.strptime(match.group(2), '%d/%m/%Y').date()
                    break
                except ValueError:
                    continue
        
        # Determina confiança
        confianca = 0.0
        if banco != "INDEFINIDO":
            confianca += 0.4
        if numero_conta != "INDEFINIDO":
            confianca += 0.3
        if data_inicio and data_fim:
            confianca += 0.3
        
        return ExtractData(
            data_inicio=data_inicio,
            data_fim=data_fim,
            banco=banco,
            numero_conta=numero_conta,
            tipo_conta="INDEFINIDO",
            confianca=confianca,
            arquivo_original=""
        )
    
    def get_api_status(self) -> Dict[str, Any]:
        """Retorna status das chaves de API"""
        status = {
            'total_keys': len(self.api_keys),
            'available_keys': sum(1 for key in self.api_keys if key.is_available()),
            'current_key': self.current_key_index + 1,
            'circuit_breaker_state': self.circuit_breaker.state,
            'keys': []
        }
        
        for i, key_info in enumerate(self.api_keys):
            key_status = {
                'index': i + 1,
                'status': key_info.status.value,
                'available': key_info.is_available(),
                'error_count': key_info.error_count,
                'daily_quota_used': key_info.daily_quota_used,
                'last_used': key_info.last_used.isoformat() if key_info.last_used else None
            }
            status['keys'].append(key_status)
        
        return status
    
    def reset_daily_quotas(self):
        """Reseta quotas diárias (chamado automaticamente à meia-noite)"""
        for key_info in self.api_keys:
            key_info.daily_quota_used = 0
            if key_info.status == APIStatus.QUOTA_EXCEEDED:
                key_info.status = APIStatus.ACTIVE
        
        logger.info("Quotas diárias resetadas")
    
    def add_api_key(self, api_key: str):
        """Adiciona nova chave de API"""
        if api_key not in [key.key for key in self.api_keys]:
            self.api_keys.append(APIKeyInfo(api_key))
            logger.info(f"Nova chave adicionada. Total: {len(self.api_keys)}")
    
    def remove_api_key(self, api_key: str):
        """Remove chave de API"""
        self.api_keys = [key for key in self.api_keys if key.key != api_key]
        if self.current_key_index >= len(self.api_keys):
            self.current_key_index = 0
        logger.info(f"Chave removida. Total: {len(self.api_keys)}")