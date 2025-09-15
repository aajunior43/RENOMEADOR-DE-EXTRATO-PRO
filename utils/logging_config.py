# -*- coding: utf-8 -*-
"""
Configuração de logging para o sistema organizador de extratos bancários
"""

import os
import sys
import logging
import logging.handlers
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime
import json
import traceback

class ColoredFormatter(logging.Formatter):
    """Formatter com cores para console"""
    
    # Códigos de cores ANSI
    COLORS = {
        'DEBUG': '\033[36m',     # Ciano
        'INFO': '\033[32m',      # Verde
        'WARNING': '\033[33m',   # Amarelo
        'ERROR': '\033[31m',     # Vermelho
        'CRITICAL': '\033[35m',  # Magenta
        'RESET': '\033[0m'       # Reset
    }
    
    def format(self, record):
        # Adiciona cor se suportado
        if hasattr(sys.stderr, 'isatty') and sys.stderr.isatty():
            color = self.COLORS.get(record.levelname, self.COLORS['RESET'])
            record.levelname = f"{color}{record.levelname}{self.COLORS['RESET']}"
        
        return super().format(record)

class JSONFormatter(logging.Formatter):
    """Formatter JSON para logs estruturados"""
    
    def format(self, record):
        log_entry = {
            'timestamp': datetime.fromtimestamp(record.created).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }
        
        # Adiciona informações extras
        if hasattr(record, 'extra_data'):
            log_entry['extra'] = record.extra_data
        
        # Adiciona informações de exceção
        if record.exc_info:
            log_entry['exception'] = {
                'type': record.exc_info[0].__name__,
                'message': str(record.exc_info[1]),
                'traceback': traceback.format_exception(*record.exc_info)
            }
        
        return json.dumps(log_entry, ensure_ascii=False)

class PerformanceFilter(logging.Filter):
    """Filtro para logs de performance"""
    
    def filter(self, record):
        # Adiciona informações de performance se disponível
        if hasattr(record, 'duration'):
            record.msg = f"{record.msg} [Duration: {record.duration:.3f}s]"
        
        return True

class SensitiveDataFilter(logging.Filter):
    """Filtro para remover dados sensíveis dos logs"""
    
    SENSITIVE_PATTERNS = [
        r'api[_-]?key["\']?\s*[:=]\s*["\']?([\w-]+)',
        r'password["\']?\s*[:=]\s*["\']?([\w@#$%^&*]+)',
        r'token["\']?\s*[:=]\s*["\']?([\w.-]+)',
        r'secret["\']?\s*[:=]\s*["\']?([\w.-]+)',
        r'\b\d{11}\b',  # CPF
        r'\b\d{14}\b',  # CNPJ
        r'\b\d{4}\s*\d{4}\s*\d{4}\s*\d{4}\b',  # Cartão de crédito
    ]
    
    def filter(self, record):
        import re
        
        # Sanitiza mensagem
        message = record.getMessage()
        
        for pattern in self.SENSITIVE_PATTERNS:
            message = re.sub(pattern, lambda m: m.group(0).replace(m.group(1), '*' * len(m.group(1))), message, flags=re.IGNORECASE)
        
        # Atualiza record
        record.msg = message
        record.args = ()
        
        return True

class LoggingManager:
    """Gerenciador de logging do sistema"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or self._get_default_config()
        self.loggers = {}
        self._setup_logging()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Configuração padrão de logging"""
        return {
            'version': 1,
            'disable_existing_loggers': False,
            'level': 'INFO',
            'console_level': 'INFO',
            'file_level': 'DEBUG',
            'log_dir': 'logs',
            'max_file_size': 10 * 1024 * 1024,  # 10MB
            'backup_count': 5,
            'format': {
                'console': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                'file': '%(asctime)s - %(name)s - %(levelname)s - %(module)s:%(funcName)s:%(lineno)d - %(message)s',
                'json': 'json'
            },
            'enable_colors': True,
            'enable_json': False,
            'enable_performance': True,
            'filter_sensitive': True,
            'separate_error_log': True
        }
    
    def _setup_logging(self):
        """Configura sistema de logging"""
        # Cria diretório de logs
        log_dir = Path(self.config['log_dir'])
        log_dir.mkdir(exist_ok=True)
        
        # Configura logger raiz
        root_logger = logging.getLogger()
        root_logger.setLevel(getattr(logging, self.config['level'].upper()))
        
        # Remove handlers existentes
        for handler in root_logger.handlers[:]:
            root_logger.removeHandler(handler)
        
        # Adiciona handlers
        self._add_console_handler(root_logger)
        self._add_file_handlers(root_logger, log_dir)
        
        # Configura loggers específicos
        self._setup_specific_loggers()
    
    def _add_console_handler(self, logger):
        """Adiciona handler para console"""
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, self.config['console_level'].upper()))
        
        # Formatter
        if self.config['enable_colors']:
            formatter = ColoredFormatter(self.config['format']['console'])
        else:
            formatter = logging.Formatter(self.config['format']['console'])
        
        console_handler.setFormatter(formatter)
        
        # Filtros
        if self.config['filter_sensitive']:
            console_handler.addFilter(SensitiveDataFilter())
        
        if self.config['enable_performance']:
            console_handler.addFilter(PerformanceFilter())
        
        logger.addHandler(console_handler)
    
    def _add_file_handlers(self, logger, log_dir: Path):
        """Adiciona handlers para arquivos"""
        # Handler principal
        main_log_file = log_dir / 'app.log'
        main_handler = logging.handlers.RotatingFileHandler(
            main_log_file,
            maxBytes=self.config['max_file_size'],
            backupCount=self.config['backup_count'],
            encoding='utf-8'
        )
        main_handler.setLevel(getattr(logging, self.config['file_level'].upper()))
        
        # Formatter
        if self.config['enable_json']:
            formatter = JSONFormatter()
        else:
            formatter = logging.Formatter(self.config['format']['file'])
        
        main_handler.setFormatter(formatter)
        
        # Filtros
        if self.config['filter_sensitive']:
            main_handler.addFilter(SensitiveDataFilter())
        
        logger.addHandler(main_handler)
        
        # Handler para erros separado
        if self.config['separate_error_log']:
            error_log_file = log_dir / 'errors.log'
            error_handler = logging.handlers.RotatingFileHandler(
                error_log_file,
                maxBytes=self.config['max_file_size'],
                backupCount=self.config['backup_count'],
                encoding='utf-8'
            )
            error_handler.setLevel(logging.ERROR)
            error_handler.setFormatter(formatter)
            
            if self.config['filter_sensitive']:
                error_handler.addFilter(SensitiveDataFilter())
            
            logger.addHandler(error_handler)
    
    def _setup_specific_loggers(self):
        """Configura loggers específicos"""
        # Logger para API
        api_logger = logging.getLogger('api')
        api_log_file = Path(self.config['log_dir']) / 'api.log'
        api_handler = logging.handlers.RotatingFileHandler(
            api_log_file,
            maxBytes=self.config['max_file_size'],
            backupCount=self.config['backup_count'],
            encoding='utf-8'
        )
        api_handler.setLevel(logging.DEBUG)
        api_handler.setFormatter(logging.Formatter(self.config['format']['file']))
        api_handler.addFilter(SensitiveDataFilter())
        api_logger.addHandler(api_handler)
        
        # Logger para performance
        perf_logger = logging.getLogger('performance')
        perf_log_file = Path(self.config['log_dir']) / 'performance.log'
        perf_handler = logging.handlers.RotatingFileHandler(
            perf_log_file,
            maxBytes=self.config['max_file_size'],
            backupCount=self.config['backup_count'],
            encoding='utf-8'
        )
        perf_handler.setLevel(logging.INFO)
        perf_handler.setFormatter(logging.Formatter(self.config['format']['file']))
        perf_logger.addHandler(perf_handler)
        
        # Logger para processamento
        processing_logger = logging.getLogger('processing')
        processing_log_file = Path(self.config['log_dir']) / 'processing.log'
        processing_handler = logging.handlers.RotatingFileHandler(
            processing_log_file,
            maxBytes=self.config['max_file_size'],
            backupCount=self.config['backup_count'],
            encoding='utf-8'
        )
        processing_handler.setLevel(logging.DEBUG)
        processing_handler.setFormatter(logging.Formatter(self.config['format']['file']))
        processing_logger.addHandler(processing_handler)
    
    def get_logger(self, name: str) -> logging.Logger:
        """Obtém logger por nome"""
        if name not in self.loggers:
            self.loggers[name] = logging.getLogger(name)
        
        return self.loggers[name]
    
    def log_performance(self, operation: str, duration: float, **kwargs):
        """Log de performance"""
        perf_logger = logging.getLogger('performance')
        
        extra_info = {
            'operation': operation,
            'duration': duration,
            **kwargs
        }
        
        perf_logger.info(
            f"Performance: {operation} completed in {duration:.3f}s",
            extra={'extra_data': extra_info, 'duration': duration}
        )
    
    def log_api_request(self, method: str, url: str, status_code: int, duration: float, **kwargs):
        """Log de requisição API"""
        api_logger = logging.getLogger('api')
        
        extra_info = {
            'method': method,
            'url': url,
            'status_code': status_code,
            'duration': duration,
            **kwargs
        }
        
        level = logging.INFO if 200 <= status_code < 400 else logging.WARNING
        
        api_logger.log(
            level,
            f"API {method} {url} -> {status_code} ({duration:.3f}s)",
            extra={'extra_data': extra_info, 'duration': duration}
        )
    
    def log_processing_step(self, step: str, file_path: str, status: str, **kwargs):
        """Log de etapa de processamento"""
        processing_logger = logging.getLogger('processing')
        
        extra_info = {
            'step': step,
            'file_path': file_path,
            'status': status,
            **kwargs
        }
        
        level = logging.INFO if status == 'success' else logging.WARNING
        
        processing_logger.log(
            level,
            f"Processing: {step} for {Path(file_path).name} -> {status}",
            extra={'extra_data': extra_info}
        )
    
    def log_error(self, error: Exception, context: str = "", **kwargs):
        """Log de erro com contexto"""
        logger = logging.getLogger('error')
        
        extra_info = {
            'error_type': type(error).__name__,
            'error_message': str(error),
            'context': context,
            **kwargs
        }
        
        logger.error(
            f"Error in {context}: {type(error).__name__}: {error}",
            exc_info=True,
            extra={'extra_data': extra_info}
        )
    
    def cleanup_old_logs(self, days: int = 30):
        """Remove logs antigos"""
        log_dir = Path(self.config['log_dir'])
        
        if not log_dir.exists():
            return
        
        cutoff_time = datetime.now().timestamp() - (days * 24 * 60 * 60)
        
        for log_file in log_dir.glob('*.log*'):
            try:
                if log_file.stat().st_mtime < cutoff_time:
                    log_file.unlink()
                    logging.info(f"Removed old log file: {log_file}")
            except OSError as e:
                logging.warning(f"Failed to remove log file {log_file}: {e}")
    
    def get_log_stats(self) -> Dict[str, Any]:
        """Retorna estatísticas dos logs"""
        log_dir = Path(self.config['log_dir'])
        
        if not log_dir.exists():
            return {'error': 'Log directory not found'}
        
        stats = {
            'log_directory': str(log_dir),
            'total_files': 0,
            'total_size': 0,
            'files': []
        }
        
        for log_file in log_dir.glob('*.log*'):
            try:
                file_stat = log_file.stat()
                file_info = {
                    'name': log_file.name,
                    'size': file_stat.st_size,
                    'modified': datetime.fromtimestamp(file_stat.st_mtime).isoformat()
                }
                
                stats['files'].append(file_info)
                stats['total_files'] += 1
                stats['total_size'] += file_stat.st_size
                
            except OSError:
                continue
        
        # Converte tamanho para formato legível
        stats['total_size_mb'] = stats['total_size'] / (1024 * 1024)
        
        return stats

class ContextLogger:
    """Logger com contexto automático"""
    
    def __init__(self, logger: logging.Logger, context: Dict[str, Any]):
        self.logger = logger
        self.context = context
    
    def _log_with_context(self, level, message, *args, **kwargs):
        """Log com contexto adicionado"""
        extra = kwargs.get('extra', {})
        extra.update({'context': self.context})
        kwargs['extra'] = extra
        
        self.logger.log(level, message, *args, **kwargs)
    
    def debug(self, message, *args, **kwargs):
        self._log_with_context(logging.DEBUG, message, *args, **kwargs)
    
    def info(self, message, *args, **kwargs):
        self._log_with_context(logging.INFO, message, *args, **kwargs)
    
    def warning(self, message, *args, **kwargs):
        self._log_with_context(logging.WARNING, message, *args, **kwargs)
    
    def error(self, message, *args, **kwargs):
        self._log_with_context(logging.ERROR, message, *args, **kwargs)
    
    def critical(self, message, *args, **kwargs):
        self._log_with_context(logging.CRITICAL, message, *args, **kwargs)

# Instância global
logging_manager = LoggingManager()

# Função de conveniência
def get_logger(name: str) -> logging.Logger:
    """Obtém logger configurado"""
    return logging_manager.get_logger(name)

def get_context_logger(name: str, context: Dict[str, Any]) -> ContextLogger:
    """Obtém logger com contexto"""
    logger = get_logger(name)
    return ContextLogger(logger, context)

# Configuração inicial
def setup_logging(config: Optional[Dict[str, Any]] = None):
    """Configura logging do sistema"""
    global logging_manager
    logging_manager = LoggingManager(config)
    
    # Log inicial
    logger = get_logger('system')
    logger.info("Sistema de logging inicializado")