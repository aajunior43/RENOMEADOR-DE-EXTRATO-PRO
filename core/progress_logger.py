# -*- coding: utf-8 -*-
"""
Sistema de log de progresso para rastreamento de processamento
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict

from config.settings import config_manager

logger = logging.getLogger(__name__)

@dataclass
class ProcessingCheckpoint:
    """Checkpoint de processamento"""
    timestamp: str
    file_path: str
    status: str  # 'processing', 'completed', 'failed'
    target_path: Optional[str] = None
    error_message: Optional[str] = None
    processing_time: Optional[float] = None

class ProgressLogger:
    """Gerenciador de log de progresso"""
    
    def __init__(self):
        self.enabled = config_manager.get('organization_settings.progress_logging.enabled', True)
        self.log_file = Path(config_manager.get('organization_settings.progress_logging.log_file', 'logs/processing_progress.log'))
        self.checkpoint_interval = config_manager.get('organization_settings.progress_logging.checkpoint_interval', 10)
        self.resume_on_restart = config_manager.get('organization_settings.progress_logging.resume_on_restart', True)
        
        # Contadores
        self.processed_count = 0
        self.session_id = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Cache de checkpoints
        self.checkpoints: List[ProcessingCheckpoint] = []
        
        # Garante que o diretório existe
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"ProgressLogger inicializado - Sessão: {self.session_id}")
    
    def start_session(self, total_files: int) -> None:
        """Inicia uma nova sessão de processamento"""
        if not self.enabled:
            return
        
        session_data = {
            'session_id': self.session_id,
            'start_time': datetime.now().isoformat(),
            'total_files': total_files,
            'status': 'started'
        }
        
        self._write_log_entry('SESSION_START', session_data)
        logger.info(f"Sessão iniciada: {total_files} arquivos para processar")
    
    def log_file_start(self, file_path: Path) -> None:
        """Registra início do processamento de um arquivo"""
        if not self.enabled:
            return
        
        checkpoint = ProcessingCheckpoint(
            timestamp=datetime.now().isoformat(),
            file_path=str(file_path),
            status='processing'
        )
        
        self.checkpoints.append(checkpoint)
        self._write_checkpoint(checkpoint)
        
        logger.debug(f"Iniciando processamento: {file_path}")
    
    def log_file_completed(self, file_path: Path, target_path: Path, processing_time: float) -> None:
        """Registra conclusão do processamento de um arquivo"""
        if not self.enabled:
            return
        
        # Atualiza checkpoint existente
        for checkpoint in self.checkpoints:
            if checkpoint.file_path == str(file_path) and checkpoint.status == 'processing':
                checkpoint.status = 'completed'
                checkpoint.target_path = str(target_path)
                checkpoint.processing_time = processing_time
                break
        
        self.processed_count += 1
        
        # Salva checkpoint se atingiu o intervalo
        if self.processed_count % self.checkpoint_interval == 0:
            self._save_checkpoint()
        
        logger.debug(f"Arquivo processado: {file_path} -> {target_path}")
    
    def log_file_failed(self, file_path: Path, error_message: str, processing_time: float) -> None:
        """Registra falha no processamento de um arquivo"""
        if not self.enabled:
            return
        
        # Atualiza checkpoint existente
        for checkpoint in self.checkpoints:
            if checkpoint.file_path == str(file_path) and checkpoint.status == 'processing':
                checkpoint.status = 'failed'
                checkpoint.error_message = error_message
                checkpoint.processing_time = processing_time
                break
        
        self.processed_count += 1
        
        # Salva checkpoint se atingiu o intervalo
        if self.processed_count % self.checkpoint_interval == 0:
            self._save_checkpoint()
        
        logger.warning(f"Falha no processamento: {file_path} - {error_message}")
    
    def end_session(self, completed: int, failed: int) -> None:
        """Finaliza a sessão de processamento"""
        if not self.enabled:
            return
        
        # Salva checkpoint final
        self._save_checkpoint()
        
        session_data = {
            'session_id': self.session_id,
            'end_time': datetime.now().isoformat(),
            'completed': completed,
            'failed': failed,
            'total_processed': self.processed_count,
            'status': 'completed'
        }
        
        self._write_log_entry('SESSION_END', session_data)
        logger.info(f"Sessão finalizada: {completed} sucessos, {failed} falhas")
    
    def get_processed_files(self) -> List[str]:
        """Retorna lista de arquivos já processados"""
        if not self.enabled or not self.resume_on_restart:
            return []
        
        processed_files = set()  # Usar set para evitar duplicatas
        
        try:
            if self.log_file.exists():
                with open(self.log_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        try:
                            entry = json.loads(line.strip())
                            # Verifica entradas CHECKPOINT individuais
                            if entry.get('type') == 'CHECKPOINT':
                                checkpoint_data = entry.get('data', {})
                                if checkpoint_data.get('status') == 'completed':
                                    file_path = checkpoint_data.get('file_path')
                                    if file_path:
                                        # Usar apenas o nome do arquivo, não o caminho completo
                                        processed_files.add(Path(file_path).name)
                            # Verifica entradas CHECKPOINT_BATCH
                            elif entry.get('type') == 'CHECKPOINT_BATCH':
                                batch_data = entry.get('data', {})
                                checkpoints = batch_data.get('checkpoints', [])
                                for checkpoint in checkpoints:
                                    if checkpoint.get('status') == 'completed':
                                        file_path = checkpoint.get('file_path')
                                        if file_path:
                                            # Usar apenas o nome do arquivo, não o caminho completo
                                            processed_files.add(Path(file_path).name)
                        except json.JSONDecodeError:
                            continue
        except Exception as e:
            logger.warning(f"Erro ao ler log de progresso: {e}")
        
        return list(processed_files)
    
    def _write_log_entry(self, entry_type: str, data: Dict[str, Any]) -> None:
        """Escreve entrada no log"""
        try:
            log_entry = {
                'timestamp': datetime.now().isoformat(),
                'type': entry_type,
                'data': data
            }
            
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
        
        except Exception as e:
            logger.error(f"Erro ao escrever log de progresso: {e}")
    
    def _write_checkpoint(self, checkpoint: ProcessingCheckpoint) -> None:
        """Escreve checkpoint no log"""
        self._write_log_entry('CHECKPOINT', asdict(checkpoint))
    
    def _save_checkpoint(self) -> None:
        """Salva checkpoint consolidado"""
        checkpoint_data = {
            'session_id': self.session_id,
            'processed_count': self.processed_count,
            'checkpoints': [asdict(cp) for cp in self.checkpoints[-self.checkpoint_interval:]]
        }
        
        self._write_log_entry('CHECKPOINT_BATCH', checkpoint_data)
        logger.debug(f"Checkpoint salvo: {self.processed_count} arquivos processados")

# Instância global
progress_logger = ProgressLogger()