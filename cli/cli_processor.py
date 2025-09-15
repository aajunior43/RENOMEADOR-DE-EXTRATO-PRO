# -*- coding: utf-8 -*-
"""
Processador CLI - Interface de linha de comando
"""

import argparse
import sys
import os
from pathlib import Path
from typing import List, Optional, Dict, Any
import json
import logging
from datetime import datetime

from config.settings import config_manager
from core.file_processor import FileProcessor
from core.gemini_client import GeminiClient
from core.file_organizer import FileOrganizer
from core.api_manager import api_manager
from core.data_models import ProcessingResult, BatchProcessingStats
from utils.logging_config import setup_logging, get_logger
from utils.validation import data_validator, file_validator
from exceptions import (
    BankStatementOrganizerError,
    FileProcessingError,
    APIError,
    ConfigurationError
)

class CLIProcessor:
    """Processador de linha de comando"""
    
    def __init__(self):
        self.config = config_manager.get_config()
        self.logger = None
        self.file_processor = None
        self.gemini_client = None
        self.file_organizer = None
        
        # Estatísticas
        self.stats = BatchProcessingStats()
    
    def setup_logging(self, verbose: bool = False, quiet: bool = False):
        """Configura logging para CLI"""
        if quiet:
            level = logging.ERROR
        elif verbose:
            level = logging.DEBUG
        else:
            level = logging.INFO
        
        # Configura logging
        setup_logging(console_level=level, file_enabled=True)
        self.logger = get_logger(__name__)
    
    def initialize_components(self):
        """Inicializa componentes do sistema"""
        try:
            self.file_processor = FileProcessor()
            self.gemini_client = GeminiClient()
            self.file_organizer = FileOrganizer()
            
            self.logger.info("Componentes inicializados com sucesso")
            
        except Exception as e:
            self.logger.error(f"Erro ao inicializar componentes: {e}")
            raise ConfigurationError(f"Falha na inicialização: {e}")
    
    def validate_api_keys(self) -> bool:
        """Valida chaves de API"""
        try:
            stats = api_manager.get_key_stats()
            
            if stats['total_keys'] == 0:
                self.logger.error("Nenhuma chave de API configurada")
                print("❌ Erro: Nenhuma chave de API configurada.")
                print("Use o comando 'add-key' para adicionar uma chave.")
                return False
            
            if stats['active_keys'] == 0:
                self.logger.error("Nenhuma chave de API ativa")
                print("❌ Erro: Nenhuma chave de API ativa.")
                print("Verifique suas chaves com o comando 'list-keys'.")
                return False
            
            self.logger.info(f"API validada: {stats['active_keys']} chaves ativas")
            return True
            
        except Exception as e:
            self.logger.error(f"Erro ao validar API: {e}")
            print(f"❌ Erro ao validar chaves de API: {e}")
            return False
    
    def process_files(self, input_paths: List[str], output_dir: str, 
                     bank_hint: Optional[str] = None, 
                     dry_run: bool = False,
                     force: bool = False) -> bool:
        """Processa arquivos de extrato"""
        try:
            # Valida entrada
            if not input_paths:
                print("❌ Erro: Nenhum arquivo especificado")
                return False
            
            # Encontra arquivos
            files_to_process = []
            for path_str in input_paths:
                path = Path(path_str)
                
                if path.is_file():
                    if file_validator.validate_file_type(path):
                        files_to_process.append(path)
                    else:
                        self.logger.warning(f"Arquivo não suportado: {path}")
                        print(f"⚠️  Arquivo não suportado: {path}")
                
                elif path.is_dir():
                    found_files = self.file_processor.find_supported_files(path)
                    files_to_process.extend(found_files)
                    print(f"📁 Encontrados {len(found_files)} arquivos em {path}")
                
                else:
                    self.logger.error(f"Caminho não encontrado: {path}")
                    print(f"❌ Caminho não encontrado: {path}")
            
            if not files_to_process:
                print("❌ Nenhum arquivo válido encontrado")
                return False
            
            print(f"📄 Total de arquivos para processar: {len(files_to_process)}")
            
            # Valida diretório de saída
            output_path = Path(output_dir)
            if not output_path.exists():
                if dry_run:
                    print(f"🔍 [DRY RUN] Criaria diretório: {output_path}")
                else:
                    output_path.mkdir(parents=True, exist_ok=True)
                    print(f"📁 Diretório criado: {output_path}")
            
            # Estima tempo de processamento
            estimated_time = self.file_processor.estimate_processing_time(files_to_process)
            print(f"⏱️  Tempo estimado: {estimated_time:.1f} segundos")
            
            # Confirma processamento
            if not force and not dry_run:
                response = input("\n🤔 Deseja continuar? (s/N): ").strip().lower()
                if response not in ['s', 'sim', 'y', 'yes']:
                    print("❌ Processamento cancelado")
                    return False
            
            # Verifica se deve retomar processamento
            from core.progress_logger import progress_logger
            processed_files_set = set()
            
            if config_manager.get('organization_settings.progress_logging.resume_on_restart', False):
                processed_files_set = progress_logger.get_processed_files()
                if processed_files_set:
                    print(f"🔄 Retomando processamento. {len(processed_files_set)} arquivos já processados.")
            
            # Filtra arquivos já processados
            files_remaining = [f for f in files_to_process if f.as_posix() not in processed_files_set]
            already_processed = len(files_to_process) - len(files_remaining)
            
            if already_processed > 0:
                print(f"⏭️  Pulando {already_processed} arquivos já processados.")
            
            # Processa arquivos
            print("\n🚀 Iniciando processamento...")
            self.stats.start_time = datetime.now()
            
            results = []
            for i, file_path in enumerate(files_remaining, 1):
                current_index = already_processed + i
                print(f"\n📄 [{current_index}/{len(files_to_process)}] Processando: {file_path.name}")
                
                try:
                    result = self.process_single_file(file_path, output_path, bank_hint, dry_run)
                    results.append(result)
                    
                    if result.success:
                        self.stats.successful_files += 1
                        print(f"✅ Sucesso: {result.extracted_data.bank_name if result.extracted_data else 'N/A'}")
                    else:
                        self.stats.failed_files += 1
                        print(f"❌ Falha: {result.error_message}")
                
                except Exception as e:
                    self.logger.error(f"Erro ao processar {file_path}: {e}")
                    print(f"❌ Erro: {e}")
                    self.stats.failed_files += 1
            
            # Finaliza estatísticas
            self.stats.end_time = datetime.now()
            self.stats.total_files = len(files_to_process)
            
            # Mostra resumo
            self.show_processing_summary(results, dry_run)
            
            return self.stats.successful_files > 0
            
        except Exception as e:
            self.logger.error(f"Erro no processamento: {e}")
            print(f"❌ Erro no processamento: {e}")
            return False
    
    def process_single_file(self, file_path: Path, output_dir: Path, 
                           bank_hint: Optional[str], dry_run: bool) -> ProcessingResult:
        """Processa um único arquivo"""
        try:
            # Extrai texto
            print(f"  📖 Extraindo texto...")
            text_content = self.file_processor.extract_text(file_path)
            
            if not text_content.strip():
                return ProcessingResult(
                    file_path=file_path,
                    success=False,
                    error_message="Arquivo vazio ou sem texto extraível"
                )
            
            # Processa com Gemini
            print(f"  🤖 Analisando com IA...")
            extracted_data = self.gemini_client.extract_bank_data(text_content, bank_hint)
            
            if not extracted_data:
                return ProcessingResult(
                    file_path=file_path,
                    success=False,
                    error_message="Falha na extração de dados"
                )
            
            # Valida dados
            print(f"  ✅ Validando dados...")
            if not data_validator.validate_extracted_data(extracted_data):
                return ProcessingResult(
                    file_path=file_path,
                    success=False,
                    error_message="Dados extraídos inválidos"
                )
            
            # Organiza arquivo
            if not dry_run:
                print(f"  📁 Organizando arquivo...")
                organized_path = self.file_organizer.organize_file(file_path, extracted_data, output_dir)
            else:
                organized_path = self.file_organizer.get_target_path(file_path, extracted_data, output_dir)
                print(f"  🔍 [DRY RUN] Moveria para: {organized_path}")
            
            return ProcessingResult(
                file_path=file_path,
                success=True,
                extracted_data=extracted_data,
                organized_path=organized_path
            )
            
        except Exception as e:
            self.logger.error(f"Erro ao processar {file_path}: {e}")
            return ProcessingResult(
                file_path=file_path,
                success=False,
                error_message=str(e)
            )
    
    def show_processing_summary(self, results: List[ProcessingResult], dry_run: bool):
        """Mostra resumo do processamento"""
        print("\n" + "="*60)
        print("📊 RESUMO DO PROCESSAMENTO")
        print("="*60)
        
        if dry_run:
            print("🔍 MODO DRY RUN - Nenhum arquivo foi movido")
        
        print(f"📄 Total de arquivos: {self.stats.total_files}")
        print(f"✅ Sucessos: {self.stats.successful_files}")
        print(f"❌ Falhas: {self.stats.failed_files}")
        
        if self.stats.start_time and self.stats.end_time:
            duration = self.stats.end_time - self.stats.start_time
            print(f"⏱️  Tempo total: {duration.total_seconds():.1f} segundos")
        
        # Mostra sucessos por banco
        if self.stats.successful_files > 0:
            banks = {}
            for result in results:
                if result.success and result.extracted_data:
                    bank = result.extracted_data.bank_name
                    banks[bank] = banks.get(bank, 0) + 1
            
            print("\n🏦 Arquivos por banco:")
            for bank, count in sorted(banks.items()):
                print(f"  • {bank}: {count} arquivo(s)")
        
        # Mostra falhas
        if self.stats.failed_files > 0:
            print("\n❌ Arquivos com falha:")
            for result in results:
                if not result.success:
                    print(f"  • {result.file_path.name}: {result.error_message}")
        
        print("="*60)
    
    def add_api_key(self, api_key: str, description: str = "") -> bool:
        """Adiciona chave de API"""
        try:
            if api_manager.add_key(api_key, description):
                print("✅ Chave de API adicionada com sucesso")
                return True
            else:
                print("❌ Erro ao adicionar chave de API")
                return False
                
        except Exception as e:
            self.logger.error(f"Erro ao adicionar chave: {e}")
            print(f"❌ Erro ao adicionar chave: {e}")
            return False
    
    def list_api_keys(self) -> bool:
        """Lista chaves de API"""
        try:
            stats = api_manager.get_key_stats()
            
            print("🔑 CHAVES DE API")
            print("="*50)
            print(f"Total: {stats['total_keys']}")
            print(f"Ativas: {stats['active_keys']}")
            print(f"Inativas: {stats['inactive_keys']}")
            
            if stats['keys_info']:
                print("\nDetalhes:")
                for key_info in stats['keys_info']:
                    status_icon = "✅" if key_info['status'] == 'active' else "❌"
                    print(f"  {status_icon} {key_info['key_masked']} - {key_info['description']} (Uso: {key_info['usage_count']})")
            else:
                print("\nNenhuma chave configurada.")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Erro ao listar chaves: {e}")
            print(f"❌ Erro ao listar chaves: {e}")
            return False
    
    def test_api_key(self, key_id: Optional[str] = None) -> bool:
        """Testa chave de API"""
        try:
            print("🧪 Testando conexão com API...")
            
            # Testa com texto simples
            test_text = "Banco do Brasil - Extrato de Conta Corrente - Janeiro 2024"
            
            result = self.gemini_client.extract_bank_data(test_text)
            
            if result:
                print("✅ API funcionando corretamente")
                print(f"   Banco detectado: {result.bank_name}")
                return True
            else:
                print("❌ Falha no teste da API")
                return False
                
        except Exception as e:
            self.logger.error(f"Erro no teste da API: {e}")
            print(f"❌ Erro no teste: {e}")
            return False
    
    def show_config(self) -> bool:
        """Mostra configuração atual"""
        try:
            print("⚙️  CONFIGURAÇÃO ATUAL")
            print("="*50)
            
            # API
            api_config = self.config.get('api', {})
            print(f"🔑 API:")
            print(f"   Timeout: {api_config.get('timeout', 30)}s")
            print(f"   Max retries: {api_config.get('max_retries', 3)}")
            print(f"   Rate limit: {api_config.get('rate_limit_delay', 1.0)}s")
            
            # Arquivos
            files_config = self.config.get('files', {})
            print(f"\n📄 Arquivos:")
            print(f"   Tamanho máximo: {files_config.get('max_size_mb', 100)}MB")
            print(f"   Criar backup: {files_config.get('create_backup', True)}")
            print(f"   Validar antes: {files_config.get('validate_before_processing', True)}")
            
            # Organização
            org_config = self.config.get('organization', {})
            print(f"\n📁 Organização:")
            print(f"   Por banco: {org_config.get('by_bank', True)}")
            print(f"   Por data: {org_config.get('by_date', True)}")
            print(f"   Por tipo de conta: {org_config.get('by_account_type', False)}")
            print(f"   Criar resumo: {org_config.get('create_summary', True)}")
            
            # Performance
            perf_config = self.config.get('performance', {})
            print(f"\n⚡ Performance:")
            print(f"   Max workers: {perf_config.get('max_workers', 4)}")
            print(f"   Chunk size: {perf_config.get('chunk_size_mb', 10)}MB")
            print(f"   Cache habilitado: {perf_config.get('enable_cache', True)}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Erro ao mostrar configuração: {e}")
            print(f"❌ Erro ao mostrar configuração: {e}")
            return False
    
    def export_config(self, output_file: str) -> bool:
        """Exporta configuração"""
        try:
            config_manager.export_config(output_file)
            print(f"✅ Configuração exportada para: {output_file}")
            return True
            
        except Exception as e:
            self.logger.error(f"Erro ao exportar configuração: {e}")
            print(f"❌ Erro ao exportar: {e}")
            return False
    
    def import_config(self, input_file: str) -> bool:
        """Importa configuração"""
        try:
            config_manager.import_config(input_file)
            print(f"✅ Configuração importada de: {input_file}")
            return True
            
        except Exception as e:
            self.logger.error(f"Erro ao importar configuração: {e}")
            print(f"❌ Erro ao importar: {e}")
            return False

def create_parser() -> argparse.ArgumentParser:
    """Cria parser de argumentos"""
    parser = argparse.ArgumentParser(
        prog="bank-organizer",
        description="Organizador de Extratos Bancários com IA",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos de uso:
  %(prog)s process extratos/ -o organizados/
  %(prog)s process extrato.pdf -o saida/ --bank "Banco do Brasil"
  %(prog)s add-key AIzaSyC... --description "Chave principal"
  %(prog)s list-keys
  %(prog)s test-api
  %(prog)s config show
        """
    )
    
    # Argumentos globais
    parser.add_argument("-v", "--verbose", action="store_true", help="Modo verboso")
    parser.add_argument("-q", "--quiet", action="store_true", help="Modo silencioso")
    parser.add_argument("--config", help="Arquivo de configuração personalizado")
    
    # Subcomandos
    subparsers = parser.add_subparsers(dest="command", help="Comandos disponíveis")
    
    # Comando process
    process_parser = subparsers.add_parser("process", help="Processa arquivos de extrato")
    process_parser.add_argument("input", nargs="+", help="Arquivos ou diretórios de entrada")
    process_parser.add_argument("-o", "--output", required=True, help="Diretório de saída")
    process_parser.add_argument("--bank", help="Dica do banco (opcional)")
    process_parser.add_argument("--dry-run", action="store_true", help="Simula processamento sem mover arquivos")
    process_parser.add_argument("-f", "--force", action="store_true", help="Força processamento sem confirmação")
    
    # Comando add-key
    addkey_parser = subparsers.add_parser("add-key", help="Adiciona chave de API")
    addkey_parser.add_argument("api_key", help="Chave de API do Google Gemini")
    addkey_parser.add_argument("-d", "--description", default="", help="Descrição da chave")
    
    # Comando list-keys
    subparsers.add_parser("list-keys", help="Lista chaves de API")
    
    # Comando test-api
    test_parser = subparsers.add_parser("test-api", help="Testa conexão com API")
    test_parser.add_argument("--key-id", help="ID da chave específica para testar")
    
    # Comando config
    config_parser = subparsers.add_parser("config", help="Gerencia configurações")
    config_subparsers = config_parser.add_subparsers(dest="config_action", help="Ações de configuração")
    
    config_subparsers.add_parser("show", help="Mostra configuração atual")
    
    export_parser = config_subparsers.add_parser("export", help="Exporta configuração")
    export_parser.add_argument("output_file", help="Arquivo de saída")
    
    import_parser = config_subparsers.add_parser("import", help="Importa configuração")
    import_parser.add_argument("input_file", help="Arquivo de entrada")
    
    return parser

def main():
    """Função principal do CLI"""
    parser = create_parser()
    args = parser.parse_args()
    
    # Verifica se comando foi especificado
    if not args.command:
        parser.print_help()
        return 1
    
    # Cria processador
    processor = CLIProcessor()
    
    # Configura logging
    processor.setup_logging(args.verbose, args.quiet)
    
    try:
        # Carrega configuração personalizada
        if args.config:
            config_manager.load_config(args.config)
        
        # Inicializa componentes (exceto para comandos de configuração)
        if args.command not in ['config']:
            processor.initialize_components()
        
        # Executa comando
        success = False
        
        if args.command == "process":
            if processor.validate_api_keys():
                success = processor.process_files(
                    args.input, args.output, args.bank, args.dry_run, args.force
                )
        
        elif args.command == "add-key":
            success = processor.add_api_key(args.api_key, args.description)
        
        elif args.command == "list-keys":
            success = processor.list_api_keys()
        
        elif args.command == "test-api":
            if processor.validate_api_keys():
                success = processor.test_api_key(args.key_id)
        
        elif args.command == "config":
            if args.config_action == "show":
                success = processor.show_config()
            elif args.config_action == "export":
                success = processor.export_config(args.output_file)
            elif args.config_action == "import":
                success = processor.import_config(args.input_file)
            else:
                print("❌ Ação de configuração inválida")
                return 1
        
        else:
            print(f"❌ Comando desconhecido: {args.command}")
            return 1
        
        return 0 if success else 1
        
    except KeyboardInterrupt:
        print("\n❌ Operação cancelada pelo usuário")
        return 1
    
    except BankStatementOrganizerError as e:
        print(f"❌ Erro: {e}")
        return 1
    
    except Exception as e:
        processor.logger.error(f"Erro inesperado: {e}", exc_info=True)
        print(f"❌ Erro inesperado: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())