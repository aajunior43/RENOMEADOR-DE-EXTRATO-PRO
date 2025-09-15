# -*- coding: utf-8 -*-
"""
Organizador de arquivos com estrutura hierárquica de pastas
"""

import os
import shutil
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import date, datetime

from .data_models import ExtractData, ProcessingResult, ProcessingStatus
from .progress_logger import progress_logger
from config.settings import config_manager

logger = logging.getLogger(__name__)

class FileOrganizer:
    """Organizador de arquivos de extratos bancários"""
    
    def __init__(self, output_base_path: Path, backup_enabled: bool = True):
        self.output_base_path = Path(output_base_path)
        self.backup_enabled = backup_enabled
        self.backup_path = self.output_base_path / "_backup"
        
        # Configurações
        self.max_filename_length = config_manager.get('organization_settings.max_filename_length', 255)
        self.duplicate_handling = config_manager.get('organization_settings.duplicate_handling', 'increment')
        self.sanitize_filenames = config_manager.get('organization_settings.sanitize_filenames', True)
        self.preserve_originals = config_manager.get('organization_settings.preserve_originals', True)
        self.copy_instead_of_move = config_manager.get('organization_settings.copy_instead_of_move', True)
        
        # Estatísticas
        self.stats = {
            'files_organized': 0,
            'folders_created': 0,
            'duplicates_handled': 0,
            'errors': 0
        }
        
        logger.info(f"FileOrganizer inicializado - Destino: {self.output_base_path}")
    
    def organize_file(self, file_path: Path, extract_data: ExtractData) -> ProcessingResult:
        """Organiza um arquivo baseado nos dados extraídos"""
        start_time = datetime.now()
        
        # Log início do processamento
        progress_logger.log_file_start(file_path)
        
        try:
            # Valida dados extraídos
            is_valid, errors = extract_data.validate()
            if not is_valid:
                logger.warning(f"Dados inválidos para {file_path}: {errors}")
            
            # Determina pasta de destino
            target_folder = self._get_target_folder(extract_data)
            
            # Cria pasta se não existir
            self._ensure_folder_exists(target_folder)
            
            # Determina nome do arquivo
            target_filename = self._get_target_filename(file_path, extract_data, target_folder)
            target_path = target_folder / target_filename
            
            # Faz backup se habilitado
            if self.backup_enabled:
                self._create_backup(file_path)
            
            # Move/copia arquivo baseado na configuração
            if self.copy_instead_of_move:
                self._copy_file(file_path, target_path)
            else:
                self._move_file(file_path, target_path)
            
            # Atualiza estatísticas
            self.stats['files_organized'] += 1
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # Log conclusão do processamento
            progress_logger.log_file_completed(file_path, target_path, processing_time)
            
            logger.info(f"Arquivo organizado: {file_path.name} -> {target_path}")
            
            return ProcessingResult(
                file_path=file_path,
                status=ProcessingStatus.COMPLETED,
                extract_data=extract_data,
                processing_time=processing_time,
                output_path=target_path
            )
            
        except Exception as e:
            self.stats['errors'] += 1
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # Log falha no processamento
            progress_logger.log_file_failed(file_path, str(e), processing_time)
            
            logger.error(f"Erro ao organizar {file_path}: {e}")
            
            return ProcessingResult(
                file_path=file_path,
                status=ProcessingStatus.FAILED,
                error_message=str(e),
                processing_time=processing_time
            )
    
    def _get_target_folder(self, extract_data: ExtractData) -> Path:
        """Determina pasta de destino baseada nos dados extraídos"""
        base_path = self.output_base_path
        
        # Se não há data, usa pasta especial
        if not extract_data.data_inicio:
            return base_path / "SEM_DATA" / "EXTRATOS_INDEFINIDOS"
        
        # Estrutura hierárquica: ANO/NUMERO_CONTA/MES
        year = extract_data.data_inicio.year
        month = extract_data.data_inicio.month
        
        # Nome do mês
        month_names = [
            "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
            "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"
        ]
        month_name = month_names[month - 1]
        
        # Pasta do ano
        year_folder = f"{year}"
        
        # Pasta do número da conta
        account_number = extract_data.numero_conta if extract_data.numero_conta != "INDEFINIDO" else "CONTA_INDEFINIDA"
        account_folder = f"CONTA_{account_number}"
        
        # Pasta do mês
        month_folder = f"{month:02d}_{month_name}"
        
        return base_path / year_folder / account_folder / month_folder
    
    def _get_account_folder_name(self, extract_data: ExtractData) -> str:
        """Gera nome da pasta da conta"""
        # Componentes do nome
        tipo = extract_data.tipo_conta.upper() if extract_data.tipo_conta != "INDEFINIDO" else "EXTRATO"
        banco = extract_data.banco if extract_data.banco != "INDEFINIDO" else "BANCO_INDEFINIDO"
        conta = extract_data.numero_conta if extract_data.numero_conta != "INDEFINIDO" else "CONTA_INDEFINIDA"
        
        # Formato: TIPO_BANCO_CONTA
        folder_name = f"{tipo}_{banco}_{conta}"
        
        # Sanitiza nome
        if self.sanitize_filenames:
            folder_name = self._sanitize_name(folder_name)
        
        return folder_name
    
    def _get_target_filename(self, original_path: Path, extract_data: ExtractData, target_folder: Path) -> str:
        """Determina nome do arquivo de destino"""
        # Extensão original
        extension = original_path.suffix.lower()
        
        # Determina o tipo de arquivo baseado na extensão e tipo de conta
        file_type_prefix = self._get_file_type_prefix(extension, extract_data.tipo_conta)
        
        # Componentes do nome
        year = extract_data.data_inicio.year if extract_data.data_inicio else "XXXX"
        month = extract_data.data_inicio.month if extract_data.data_inicio else "XX"
        account = extract_data.numero_conta if extract_data.numero_conta != "INDEFINIDO" else "CONTA_INDEFINIDA"
        
        # Nome base: ANO-MES_TIPO_CONTA_EXTRATO
        base_name = f"{year}-{month:02d}_{file_type_prefix}_{account}_EXTRATO"
        
        # Verifica duplicatas e incrementa se necessário
        sequence = 1
        while True:
            if sequence == 1:
                filename = f"{base_name}{extension}"
            else:
                filename = f"{base_name}_{sequence:03d}{extension}"
            
            target_path = target_folder / filename
            
            if not target_path.exists():
                break
            
            sequence += 1
            
            if sequence > 999:
                # Fallback para timestamp
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"{base_name}_{timestamp}{extension}"
                break
        
        if sequence > 1:
            self.stats['duplicates_handled'] += 1
            logger.info(f"Duplicata detectada, usando sequência {sequence:03d}")
        
        return filename
    
    def _get_file_type_prefix(self, extension: str, tipo_conta: str) -> str:
        """Determina o prefixo do tipo de arquivo"""
        if extension == ".ofx":
            return "OFX"
        elif extension == ".pdf":
            if tipo_conta.lower() in ["corrente", "conta_corrente"]:
                return "PDF_CONTA_CORRENTE"
            elif tipo_conta.lower() in ["aplicacao", "aplicação", "investimento"]:
                return "PDF_CONTA_APLICACAO"
            else:
                return "PDF_CONTA_CORRENTE"  # Default para PDF
        else:
            return "ARQUIVO"
    
    def _sanitize_name(self, name: str) -> str:
        """Remove caracteres inválidos do nome"""
        import re
        
        # Remove caracteres não permitidos no Windows
        invalid_chars = r'[<>:"/\\|?*]'
        name = re.sub(invalid_chars, '_', name)
        
        # Remove espaços extras e underscores duplos
        name = re.sub(r'[\s_]+', '_', name)
        
        # Remove pontos no final (problemático no Windows)
        name = name.rstrip('.')
        
        # Limita tamanho
        if len(name) > self.max_filename_length:
            name = name[:self.max_filename_length]
        
        return name.strip('_')
    
    def _ensure_folder_exists(self, folder_path: Path) -> None:
        """Garante que a pasta existe"""
        if not folder_path.exists():
            folder_path.mkdir(parents=True, exist_ok=True)
            self.stats['folders_created'] += 1
            logger.debug(f"Pasta criada: {folder_path}")
    
    def _create_backup(self, file_path: Path) -> None:
        """Cria backup do arquivo original"""
        if not self.backup_enabled:
            return
        
        try:
            # Estrutura de backup mantém hierarquia original
            relative_path = file_path.relative_to(file_path.anchor)
            backup_target = self.backup_path / relative_path
            
            # Cria pasta de backup
            backup_target.parent.mkdir(parents=True, exist_ok=True)
            
            # Copia arquivo
            shutil.copy2(file_path, backup_target)
            logger.debug(f"Backup criado: {backup_target}")
            
        except Exception as e:
            logger.warning(f"Erro ao criar backup de {file_path}: {e}")
    
    def _copy_file(self, source: Path, target: Path) -> None:
        """Copia arquivo para destino (preservando original)"""
        try:
            # Verifica se target já existe
            if target.exists():
                if self.duplicate_handling == 'skip':
                    logger.info(f"Arquivo já existe, pulando: {target}")
                    return
                elif self.duplicate_handling == 'overwrite':
                    logger.warning(f"Sobrescrevendo arquivo existente: {target}")
                    target.unlink()
                # 'increment' é tratado em _get_target_filename
            
            # Copia arquivo preservando metadados
            shutil.copy2(str(source), str(target))
            logger.info(f"Arquivo copiado: {source} -> {target}")
                
        except Exception as e:
            logger.error(f"Erro ao copiar {source} para {target}: {e}")
            raise
    
    def _move_file(self, source: Path, target: Path) -> None:
        """Move arquivo para destino (remove original)"""
        try:
            # Verifica se target já existe
            if target.exists():
                if self.duplicate_handling == 'skip':
                    logger.info(f"Arquivo já existe, pulando: {target}")
                    return
                elif self.duplicate_handling == 'overwrite':
                    logger.warning(f"Sobrescrevendo arquivo existente: {target}")
                    target.unlink()
                # 'increment' é tratado em _get_target_filename
            
            # Move arquivo
            shutil.move(str(source), str(target))
            logger.info(f"Arquivo movido: {source} -> {target}")
                
        except Exception as e:
            logger.error(f"Erro ao mover {source} para {target}: {e}")
            raise
    
    def get_organization_preview(self, files_data: List[Tuple[Path, ExtractData]]) -> Dict[str, List[str]]:
        """Gera preview da organização sem mover arquivos"""
        preview = {}
        
        for file_path, extract_data in files_data:
            try:
                target_folder = self._get_target_folder(extract_data)
                target_filename = self._get_target_filename(file_path, extract_data, target_folder)
                target_path = target_folder / target_filename
                
                folder_key = str(target_folder.relative_to(self.output_base_path))
                
                if folder_key not in preview:
                    preview[folder_key] = []
                
                preview[folder_key].append(f"{file_path.name} -> {target_filename}")
                
            except Exception as e:
                error_key = "ERROS"
                if error_key not in preview:
                    preview[error_key] = []
                preview[error_key].append(f"{file_path.name}: {e}")
        
        return preview
    
    def check_disk_space(self, files: List[Path]) -> Tuple[bool, int, int]:
        """Verifica se há espaço suficiente no disco"""
        try:
            # Calcula tamanho total dos arquivos
            total_size = sum(f.stat().st_size for f in files if f.exists())
            
            # Verifica espaço disponível
            statvfs = os.statvfs(self.output_base_path) if hasattr(os, 'statvfs') else None
            
            if statvfs:
                available_space = statvfs.f_frsize * statvfs.f_bavail
            else:
                # Windows
                import shutil
                _, _, available_space = shutil.disk_usage(self.output_base_path)
            
            # Margem de segurança (100MB)
            safety_margin = 100 * 1024 * 1024
            required_space = total_size + safety_margin
            
            has_space = available_space >= required_space
            
            return has_space, total_size, available_space
            
        except Exception as e:
            logger.error(f"Erro ao verificar espaço em disco: {e}")
            return True, 0, 0  # Assume que há espaço em caso de erro
    
    def cleanup_empty_folders(self) -> int:
        """Remove pastas vazias da estrutura organizada"""
        removed_count = 0
        
        try:
            # Percorre estrutura de baixo para cima
            for root, dirs, files in os.walk(self.output_base_path, topdown=False):
                root_path = Path(root)
                
                # Pula pasta de backup
                if self.backup_path in root_path.parents or root_path == self.backup_path:
                    continue
                
                # Remove se estiver vazia
                if not files and not dirs:
                    try:
                        root_path.rmdir()
                        removed_count += 1
                        logger.debug(f"Pasta vazia removida: {root_path}")
                    except OSError:
                        pass  # Pasta não está realmente vazia
        
        except Exception as e:
            logger.error(f"Erro ao limpar pastas vazias: {e}")
        
        if removed_count > 0:
            logger.info(f"Removidas {removed_count} pastas vazias")
        
        return removed_count
    
    def generate_report(self) -> Dict[str, any]:
        """Gera relatório da organização"""
        report = {
            'timestamp': datetime.now().isoformat(),
            'output_path': str(self.output_base_path),
            'backup_enabled': self.backup_enabled,
            'statistics': self.stats.copy(),
            'folder_structure': self._analyze_folder_structure()
        }
        
        return report
    
    def _analyze_folder_structure(self) -> Dict[str, any]:
        """Analisa estrutura de pastas criada"""
        structure = {
            'total_folders': 0,
            'total_files': 0,
            'years': {},
            'banks': {},
            'account_types': {}
        }
        
        try:
            for root, dirs, files in os.walk(self.output_base_path):
                root_path = Path(root)
                
                # Pula backup
                if self.backup_path in root_path.parents or root_path == self.backup_path:
                    continue
                
                structure['total_folders'] += len(dirs)
                structure['total_files'] += len(files)
                
                # Analisa estrutura por ano
                relative_path = root_path.relative_to(self.output_base_path)
                parts = relative_path.parts
                
                if len(parts) >= 1 and parts[0].isdigit():
                    year = parts[0]
                    if year not in structure['years']:
                        structure['years'][year] = {'months': 0, 'files': 0}
                    
                    if len(parts) >= 2:
                        structure['years'][year]['months'] += 1
                    
                    structure['years'][year]['files'] += len(files)
                
                # Analisa por banco e tipo de conta
                if len(parts) >= 3:
                    account_folder = parts[2]
                    parts_account = account_folder.split('_')
                    
                    if len(parts_account) >= 2:
                        account_type = parts_account[0]
                        bank = parts_account[1]
                        
                        structure['account_types'][account_type] = structure['account_types'].get(account_type, 0) + len(files)
                        structure['banks'][bank] = structure['banks'].get(bank, 0) + len(files)
        
        except Exception as e:
            logger.error(f"Erro ao analisar estrutura: {e}")
        
        return structure
    
    def get_stats(self) -> Dict[str, int]:
        """Retorna estatísticas atuais"""
        return self.stats.copy()
    
    def reset_stats(self) -> None:
        """Reseta estatísticas"""
        self.stats = {
            'files_organized': 0,
            'folders_created': 0,
            'duplicates_handled': 0,
            'errors': 0
        }