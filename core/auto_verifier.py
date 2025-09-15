# -*- coding: utf-8 -*-
"""
Verificador automático de organização de arquivos
Verifica a cada 10 arquivos processados se a organização está correta
"""

import os
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime

from .data_models import ExtractData, ProcessingResult
from .gemini_client import GeminiClient
from .file_processor import FileProcessor
from config.settings import config_manager
from utils.logging_config import get_logger

logger = get_logger(__name__)

class AutoVerifier:
    """Verificador automático de organização de arquivos"""
    
    def __init__(self, gemini_client: GeminiClient):
        self.gemini_client = gemini_client
        self.file_processor = FileProcessor()
        self.verification_count = 0
        self.verification_interval = config_manager.get('verification_settings.interval', 10)
        self.verification_enabled = config_manager.get('verification_settings.enabled', True)
        
        # Estatísticas de verificação
        self.verification_stats = {
            'total_verifications': 0,
            'successful_verifications': 0,
            'failed_verifications': 0,
            'corrections_made': 0,
            'last_verification': None
        }
        
        logger.info(f"AutoVerifier inicializado - Intervalo: {self.verification_interval} arquivos")
    
    def should_verify(self, processed_count: int) -> bool:
        """Verifica se deve executar verificação baseado no contador"""
        if not self.verification_enabled:
            return False
            
        return processed_count > 0 and processed_count % self.verification_interval == 0
    
    def verify_organization(self, recent_results: List[ProcessingResult], output_base_path: Path) -> Dict[str, Any]:
        """Verifica se os últimos arquivos foram organizados corretamente"""
        verification_start = datetime.now()
        self.verification_stats['total_verifications'] += 1
        
        logger.info(f"Iniciando verificação automática de {len(recent_results)} arquivos")
        
        verification_report = {
            'timestamp': verification_start.isoformat(),
            'files_verified': len(recent_results),
            'correct_organizations': 0,
            'incorrect_organizations': 0,
            'issues_found': [],
            'corrections_made': [],
            'verification_success': True
        }
        
        try:
            for result in recent_results:
                if result.status.name == 'COMPLETED' and result.output_path:
                    issue_found = self._verify_single_file(result, output_base_path)
                    
                    if issue_found:
                        verification_report['incorrect_organizations'] += 1
                        verification_report['issues_found'].append(issue_found)
                        
                        # Tenta corrigir automaticamente
                        correction = self._attempt_correction(result, issue_found, output_base_path)
                        if correction:
                            verification_report['corrections_made'].append(correction)
                            self.verification_stats['corrections_made'] += 1
                    else:
                        verification_report['correct_organizations'] += 1
            
            # Determina se a verificação foi bem-sucedida
            success_rate = verification_report['correct_organizations'] / len(recent_results)
            verification_report['success_rate'] = success_rate
            verification_report['verification_success'] = success_rate >= 0.8  # 80% de sucesso
            
            if verification_report['verification_success']:
                self.verification_stats['successful_verifications'] += 1
                logger.info(f"Verificação concluída com sucesso - Taxa: {success_rate:.1%}")
            else:
                self.verification_stats['failed_verifications'] += 1
                logger.warning(f"Verificação falhou - Taxa: {success_rate:.1%}")
            
            self.verification_stats['last_verification'] = verification_start.isoformat()
            
        except Exception as e:
            verification_report['verification_success'] = False
            verification_report['error'] = str(e)
            self.verification_stats['failed_verifications'] += 1
            logger.error(f"Erro durante verificação automática: {e}", exc_info=True)
        
        verification_time = (datetime.now() - verification_start).total_seconds()
        verification_report['verification_time'] = verification_time
        
        return verification_report
    
    def _verify_single_file(self, result: ProcessingResult, output_base_path: Path) -> Optional[Dict[str, Any]]:
        """Verifica se um único arquivo foi organizado corretamente"""
        try:
            output_path = Path(result.output_path)
            
            # Verifica se o arquivo existe no local esperado
            if not output_path.exists():
                return {
                    'type': 'file_not_found',
                    'file': str(result.file_path),
                    'expected_path': str(output_path),
                    'description': 'Arquivo não encontrado no local esperado'
                }
            
            # Verifica se a estrutura de pastas está correta
            folder_issue = self._verify_folder_structure(output_path, result.extract_data)
            if folder_issue:
                return folder_issue
            
            # Verifica se o nome do arquivo está correto
            filename_issue = self._verify_filename(output_path, result.extract_data)
            if filename_issue:
                return filename_issue
            
            # Verifica se o conteúdo do arquivo não foi corrompido
            content_issue = self._verify_file_content(result.file_path, output_path)
            if content_issue:
                return content_issue
            
            return None  # Nenhum problema encontrado
            
        except Exception as e:
            return {
                'type': 'verification_error',
                'file': str(result.file_path),
                'error': str(e),
                'description': f'Erro durante verificação: {e}'
            }
    
    def _verify_folder_structure(self, output_path: Path, extract_data: ExtractData) -> Optional[Dict[str, Any]]:
        """Verifica se a estrutura de pastas está correta"""
        try:
            # Verifica se está organizado por banco (se habilitado)
            if config_manager.get('organization_settings.organize_by_bank', True):
                if extract_data.banco and extract_data.banco not in str(output_path.parent):
                    return {
                        'type': 'incorrect_bank_folder',
                        'file': str(output_path),
                        'expected_bank': extract_data.banco,
                        'actual_path': str(output_path.parent),
                        'description': f'Arquivo não está na pasta do banco {extract_data.banco}'
                    }
            
            # Verifica se está organizado por data (se habilitado)
            if config_manager.get('organization_settings.organize_by_date', True):
                if extract_data.data_inicio:
                    expected_year = str(extract_data.data_inicio.year)
                    expected_month = f"{extract_data.data_inicio.month:02d}"
                    
                    path_str = str(output_path.parent)
                    if expected_year not in path_str or expected_month not in path_str:
                        return {
                            'type': 'incorrect_date_folder',
                            'file': str(output_path),
                            'expected_date': f'{expected_year}/{expected_month}',
                            'actual_path': str(output_path.parent),
                            'description': f'Arquivo não está na pasta de data {expected_year}/{expected_month}'
                        }
            
            return None
            
        except Exception as e:
            return {
                'type': 'folder_verification_error',
                'file': str(output_path),
                'error': str(e),
                'description': f'Erro ao verificar estrutura de pastas: {e}'
            }
    
    def _verify_filename(self, output_path: Path, extract_data: ExtractData) -> Optional[Dict[str, Any]]:
        """Verifica se o nome do arquivo está correto"""
        try:
            filename = output_path.name
            
            # Verifica se contém informações esperadas
            expected_elements = []
            
            if extract_data.banco:
                expected_elements.append(extract_data.banco.lower())
            
            if extract_data.data_inicio:
                expected_elements.append(extract_data.data_inicio.strftime('%Y%m'))
            
            if extract_data.tipo_conta:
                expected_elements.append(extract_data.tipo_conta.lower())
            
            filename_lower = filename.lower()
            missing_elements = [elem for elem in expected_elements if elem not in filename_lower]
            
            if missing_elements:
                return {
                    'type': 'incomplete_filename',
                    'file': str(output_path),
                    'missing_elements': missing_elements,
                    'actual_filename': filename,
                    'description': f'Nome do arquivo não contém: {", ".join(missing_elements)}'
                }
            
            return None
            
        except Exception as e:
            return {
                'type': 'filename_verification_error',
                'file': str(output_path),
                'error': str(e),
                'description': f'Erro ao verificar nome do arquivo: {e}'
            }
    
    def _verify_file_content(self, original_path: Path, output_path: Path) -> Optional[Dict[str, Any]]:
        """Verifica se o conteúdo do arquivo não foi corrompido"""
        try:
            # Compara tamanhos dos arquivos
            original_size = original_path.stat().st_size if original_path.exists() else 0
            output_size = output_path.stat().st_size
            
            if abs(original_size - output_size) > 1024:  # Diferença maior que 1KB
                return {
                    'type': 'file_size_mismatch',
                    'file': str(output_path),
                    'original_size': original_size,
                    'output_size': output_size,
                    'description': f'Tamanho do arquivo difere significativamente (original: {original_size}, atual: {output_size})'
                }
            
            return None
            
        except Exception as e:
            return {
                'type': 'content_verification_error',
                'file': str(output_path),
                'error': str(e),
                'description': f'Erro ao verificar conteúdo: {e}'
            }
    
    def _attempt_correction(self, result: ProcessingResult, issue: Dict[str, Any], output_base_path: Path) -> Optional[Dict[str, Any]]:
        """Tenta corrigir automaticamente problemas encontrados"""
        try:
            issue_type = issue.get('type')
            
            if issue_type == 'file_not_found':
                # Tenta localizar o arquivo em outros locais
                return self._relocate_missing_file(result, output_base_path)
            
            elif issue_type in ['incorrect_bank_folder', 'incorrect_date_folder']:
                # Tenta mover para a pasta correta
                return self._move_to_correct_folder(result, output_base_path)
            
            elif issue_type == 'incomplete_filename':
                # Tenta renomear o arquivo
                return self._rename_file(result)
            
            return None
            
        except Exception as e:
            logger.error(f"Erro ao tentar correção automática: {e}", exc_info=True)
            return None
    
    def _relocate_missing_file(self, result: ProcessingResult, output_base_path: Path) -> Optional[Dict[str, Any]]:
        """Tenta localizar arquivo perdido"""
        # Implementação simplificada - busca por nome similar
        original_name = Path(result.file_path).name
        
        for root, dirs, files in os.walk(output_base_path):
            for file in files:
                if file == original_name or file.startswith(original_name.split('.')[0]):
                    found_path = Path(root) / file
                    logger.info(f"Arquivo encontrado em local alternativo: {found_path}")
                    return {
                        'type': 'file_relocated',
                        'original_expected': str(result.output_path),
                        'found_at': str(found_path),
                        'description': 'Arquivo encontrado em local alternativo'
                    }
        
        return None
    
    def _move_to_correct_folder(self, result: ProcessingResult, output_base_path: Path) -> Optional[Dict[str, Any]]:
        """Move arquivo para pasta correta"""
        # Esta seria uma operação mais complexa que requer recálculo da estrutura
        # Por segurança, apenas registra a necessidade de correção
        return {
            'type': 'correction_needed',
            'file': str(result.output_path),
            'description': 'Arquivo precisa ser movido para pasta correta (correção manual recomendada)'
        }
    
    def _rename_file(self, result: ProcessingResult) -> Optional[Dict[str, Any]]:
        """Renomeia arquivo com informações corretas"""
        # Por segurança, apenas registra a necessidade de renomeação
        return {
            'type': 'rename_needed',
            'file': str(result.output_path),
            'description': 'Arquivo precisa ser renomeado com informações completas (correção manual recomendada)'
        }
    
    def get_verification_stats(self) -> Dict[str, Any]:
        """Retorna estatísticas de verificação"""
        return self.verification_stats.copy()
    
    def reset_stats(self) -> None:
        """Reseta estatísticas de verificação"""
        self.verification_stats = {
            'total_verifications': 0,
            'successful_verifications': 0,
            'failed_verifications': 0,
            'corrections_made': 0,
            'last_verification': None
        }
        logger.info("Estatísticas de verificação resetadas")
    
    def generate_verification_prompt(self, files_info: List[Dict[str, Any]]) -> str:
        """Gera prompt para IA verificar organização"""
        prompt = """
Você é um assistente especializado em verificação de organização de arquivos bancários.

Analise os seguintes arquivos organizados e verifique se:
1. Estão nas pastas corretas baseado no banco e data
2. Os nomes dos arquivos contêm as informações necessárias
3. A estrutura de organização está consistente

Arquivos para verificação:
"""
        
        for i, file_info in enumerate(files_info, 1):
            prompt += f"""
{i}. Arquivo: {file_info.get('filename', 'N/A')}
   Caminho: {file_info.get('path', 'N/A')}
   Banco: {file_info.get('banco', 'N/A')}
   Data: {file_info.get('data', 'N/A')}
   Tipo de Conta: {file_info.get('tipo_conta', 'N/A')}
"""
        
        prompt += """

Por favor, analise cada arquivo e indique:
- Se está organizado corretamente (SIM/NÃO)
- Problemas encontrados (se houver)
- Sugestões de correção (se necessário)

Responda em formato estruturado para cada arquivo.
"""
        
        return prompt