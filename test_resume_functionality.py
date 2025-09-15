#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Teste para verificar funcionalidade de preservação de originais e retomada de processamento
"""

import os
import sys
import tempfile
import shutil
from pathlib import Path

# Adiciona o diretório raiz ao path
sys.path.insert(0, str(Path(__file__).parent))

from config.settings import config_manager
from core.progress_logger import progress_logger
from core.file_organizer import FileOrganizer
from core.data_models import ExtractData
from datetime import datetime

def create_test_file(content: str, filename: str, directory: Path) -> Path:
    """Cria um arquivo de teste"""
    file_path = directory / filename
    file_path.write_text(content, encoding='utf-8')
    return file_path

def test_preserve_originals():
    """Testa se os arquivos originais são preservados"""
    print("\n🧪 Testando preservação de arquivos originais...")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        
        # Cria diretórios de teste
        source_dir = temp_path / "source"
        output_dir = temp_path / "output"
        source_dir.mkdir()
        output_dir.mkdir()
        
        # Cria arquivo de teste
        test_file = create_test_file("Conteúdo de teste", "teste.txt", source_dir)
        
        # Configura para copiar em vez de mover
        original_setting = config_manager.get('organization_settings.copy_instead_of_move', False)
        config_manager.set('organization_settings.copy_instead_of_move', True)
        
        try:
            # Inicializa organizador
            organizer = FileOrganizer(output_dir)
            
            # Cria dados de teste
            extract_data = ExtractData(
                data_inicio=datetime(2024, 1, 1).date(),
                data_fim=datetime(2024, 1, 31).date(),
                banco="Banco Teste",
                numero_conta="12345",
                tipo_conta="corrente",
                confianca=0.95,
                arquivo_original=str(test_file)
            )
            
            # Organiza arquivo
            result = organizer.organize_file(test_file, extract_data)
            
            # Verifica se arquivo original ainda existe
            if test_file.exists():
                print("✅ Arquivo original preservado com sucesso")
                return True
            else:
                print("❌ Arquivo original foi removido (erro)")
                return False
                
        finally:
            # Restaura configuração original
            config_manager.set('organization_settings.copy_instead_of_move', original_setting)

def test_progress_logging():
    """Testa o sistema de log de progresso"""
    print("\n🧪 Testando sistema de log de progresso...")
    
    # Habilita logging temporariamente
    original_enabled = config_manager.get('organization_settings.progress_logging.enabled', False)
    config_manager.set('organization_settings.progress_logging.enabled', True)
    
    try:
        # Inicia nova sessão
        progress_logger.start_session(3)
        
        # Simula processamento de arquivos
        test_files = [
            Path("arquivo1.pdf"),
            Path("arquivo2.pdf"),
            Path("arquivo3.pdf")
        ]
        
        for file_path in test_files:
            progress_logger.log_file_start(file_path)
            progress_logger.log_file_completed(file_path, file_path.with_suffix('.organized'), 1.0)
        
        # Força salvamento dos checkpoints
        progress_logger._save_checkpoint()
        
        # Verifica arquivos processados
        processed_files = progress_logger.get_processed_files()
        
        # Filtrar apenas os arquivos do teste (arquivo1.pdf, arquivo2.pdf, arquivo3.pdf)
        test_files = [f for f in processed_files if f.startswith('arquivo') and f.endswith('.pdf')]
        expected_count = 3
        actual_count = len(test_files)
        
        if actual_count == expected_count:
            print("✅ Log de progresso funcionando corretamente")
            return True
        else:
            print(f"❌ Log de progresso com erro. Esperado: {expected_count}, Encontrado: {actual_count}")
            return False
            
    finally:
        # Restaura configuração original
        config_manager.set('organization_settings.progress_logging.enabled', original_enabled)

def test_resume_functionality():
    """Testa funcionalidade de retomada"""
    print("\n🧪 Testando funcionalidade de retomada...")
    
    # Habilita logging e retomada temporariamente
    original_enabled = config_manager.get('organization_settings.progress_logging.enabled', False)
    original_resume = config_manager.get('organization_settings.progress_logging.resume_on_restart', False)
    
    config_manager.set('organization_settings.progress_logging.enabled', True)
    config_manager.set('organization_settings.progress_logging.resume_on_restart', True)
    
    try:
        # Inicia nova sessão
        progress_logger.start_session(4)
        
        # Simula alguns arquivos já processados
        processed_files = [
            Path("arquivo1.pdf"),
            Path("arquivo2.pdf")
        ]
        
        for file_path in processed_files:
            progress_logger.log_file_start(file_path)
            progress_logger.log_file_completed(file_path, file_path.with_suffix('.organized'), 1.0)
        
        # Força salvamento dos checkpoints
        progress_logger._save_checkpoint()
        
        # Simula lista de arquivos para processar
        all_files = [
            "arquivo1.pdf",
            "arquivo2.pdf",
            "arquivo3.pdf",
            "arquivo4.pdf"
        ]
        
        # Simula filtro de retomada
        processed_set = progress_logger.get_processed_files()
        files_to_process = [f for f in all_files if Path(f).as_posix() not in processed_set]
        
        # Filtrar apenas arquivos do teste
        test_files_to_process = [f for f in files_to_process if f.startswith('arquivo') and f.endswith('.pdf')]
        
        # Simula processamento dos arquivos restantes
        for file_path in test_files_to_process:
            progress_logger.log_file_start(Path(file_path))
            progress_logger.log_file_completed(Path(file_path), Path(file_path).with_suffix('.organized'), 1.0)
        
        # Salvar checkpoint
        progress_logger._save_checkpoint()
        
        # Verificar se a retomada funcionou
        # Deve ter processado arquivo3.pdf e arquivo4.pdf, deixando apenas os originais
        processed_files_after = progress_logger.get_processed_files()
        test_files_processed = [f for f in processed_files_after if f.startswith('arquivo') and f.endswith('.pdf')]
        
        # Deve ter processado todos os 4 arquivos agora
        if len(test_files_processed) == 4:
            print("✅ Funcionalidade de retomada funcionando corretamente")
            return True
        else:
            print(f"❌ Funcionalidade de retomada com erro. Arquivos processados: {len(test_files_processed)}/4")
            return False
            
    finally:
        # Restaura configurações originais
        config_manager.set('organization_settings.progress_logging.enabled', original_enabled)
        config_manager.set('organization_settings.progress_logging.resume_on_restart', original_resume)

def main():
    """Executa todos os testes"""
    print("🚀 Iniciando testes do sistema de preservação e retomada...")
    
    # Limpar log anterior para garantir ambiente limpo
    log_file = Path("logs/processing_progress.log")
    if log_file.exists():
        log_file.unlink()
    
    tests = [
        ("Preservação de Originais", test_preserve_originals),
        ("Log de Progresso", test_progress_logging),
        ("Funcionalidade de Retomada", test_resume_functionality)
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ Erro no teste {test_name}: {e}")
            results.append((test_name, False))
    
    # Mostra resumo
    print("\n📊 Resumo dos Testes:")
    print("=" * 50)
    
    passed = 0
    for test_name, result in results:
        status = "✅ PASSOU" if result else "❌ FALHOU"
        print(f"{test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\n🎯 Resultado: {passed}/{len(results)} testes passaram")
    
    if passed == len(results):
        print("🎉 Todos os testes passaram! Sistema funcionando corretamente.")
        return True
    else:
        print("⚠️  Alguns testes falharam. Verifique a implementação.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)