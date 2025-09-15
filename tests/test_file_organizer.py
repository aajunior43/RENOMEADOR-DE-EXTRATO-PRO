# -*- coding: utf-8 -*-
"""
Testes para o módulo FileOrganizer
"""

import pytest
import tempfile
import shutil
import json
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from core.file_organizer import FileOrganizer
from core.data_models import ExtractedData, Transaction, BankInfo, FileMetadata
from exceptions import FileOrganizationError

class TestFileOrganizer:
    """Testes para a classe FileOrganizer"""
    
    def setup_method(self):
        """Configuração para cada teste"""
        self.temp_dir = tempfile.mkdtemp()
        self.output_dir = Path(self.temp_dir) / "organized"
        self.backup_dir = Path(self.temp_dir) / "backup"
        
        self.organizer = FileOrganizer(
            output_directory=str(self.output_dir),
            backup_directory=str(self.backup_dir)
        )
        
        # Dados de teste
        self.sample_data = ExtractedData(
            bank_info=BankInfo(
                name="Banco do Brasil",
                agency="1234-5",
                account="67890-1"
            ),
            transactions=[
                Transaction(
                    date=datetime(2024, 1, 15),
                    description="PIX Recebido",
                    amount=100.00,
                    transaction_type="credit",
                    category="Transferência"
                ),
                Transaction(
                    date=datetime(2024, 1, 16),
                    description="Compra Débito",
                    amount=-50.00,
                    transaction_type="debit",
                    category="Compras"
                )
            ],
            period="Janeiro 2024",
            balance_initial=1000.00,
            balance_final=1050.00
        )
        
        self.sample_metadata = FileMetadata(
            file_path=Path(self.temp_dir) / "extrato.pdf",
            file_size=1024,
            file_type=".pdf",
            encoding="utf-8",
            created_date=datetime.now(),
            modified_date=datetime.now()
        )
    
    def teardown_method(self):
        """Limpeza após cada teste"""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def create_test_file(self, content: str, filename: str) -> Path:
        """Cria arquivo de teste"""
        file_path = Path(self.temp_dir) / filename
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return file_path
    
    # Testes de inicialização
    def test_init_creates_directories(self):
        """Testa se inicialização cria diretórios"""
        assert self.output_dir.exists()
        assert self.backup_dir.exists()
    
    def test_init_with_existing_directories(self):
        """Testa inicialização com diretórios existentes"""
        # Cria diretórios manualmente
        existing_output = Path(self.temp_dir) / "existing_output"
        existing_backup = Path(self.temp_dir) / "existing_backup"
        existing_output.mkdir()
        existing_backup.mkdir()
        
        organizer = FileOrganizer(
            output_directory=str(existing_output),
            backup_directory=str(existing_backup)
        )
        
        assert organizer.output_directory == existing_output
        assert organizer.backup_directory == existing_backup
    
    # Testes de organização de arquivos
    def test_organize_file_success(self):
        """Testa organização bem-sucedida de arquivo"""
        # Cria arquivo de teste
        test_file = self.create_test_file("conteúdo do extrato", "extrato.pdf")
        self.sample_metadata.file_path = test_file
        
        result = self.organizer.organize_file(
            file_path=test_file,
            extracted_data=self.sample_data,
            metadata=self.sample_metadata
        )
        
        assert result is not None
        assert 'organized_path' in result
        assert 'backup_path' in result
        
        # Verifica se arquivo foi organizado
        organized_path = Path(result['organized_path'])
        assert organized_path.exists()
        assert "Banco_do_Brasil" in str(organized_path)
        assert "2024" in str(organized_path)
    
    def test_organize_file_creates_hierarchy(self):
        """Testa criação de hierarquia de pastas"""
        test_file = self.create_test_file("conteúdo", "extrato.pdf")
        self.sample_metadata.file_path = test_file
        
        result = self.organizer.organize_file(
            file_path=test_file,
            extracted_data=self.sample_data,
            metadata=self.sample_metadata
        )
        
        organized_path = Path(result['organized_path'])
        
        # Verifica hierarquia: Banco/Ano/Mês/arquivo
        path_parts = organized_path.parts
        assert "Banco_do_Brasil" in path_parts
        assert "2024" in path_parts
        assert "01_Janeiro" in path_parts
    
    def test_organize_file_handles_duplicates(self):
        """Testa tratamento de arquivos duplicados"""
        test_file = self.create_test_file("conteúdo", "extrato.pdf")
        self.sample_metadata.file_path = test_file
        
        # Organiza arquivo pela primeira vez
        result1 = self.organizer.organize_file(
            file_path=test_file,
            extracted_data=self.sample_data,
            metadata=self.sample_metadata
        )
        
        # Cria outro arquivo com mesmo nome
        test_file2 = self.create_test_file("conteúdo diferente", "extrato.pdf")
        self.sample_metadata.file_path = test_file2
        
        # Organiza novamente
        result2 = self.organizer.organize_file(
            file_path=test_file2,
            extracted_data=self.sample_data,
            metadata=self.sample_metadata
        )
        
        # Deve ter nomes diferentes
        assert result1['organized_path'] != result2['organized_path']
        assert Path(result1['organized_path']).exists()
        assert Path(result2['organized_path']).exists()
    
    def test_organize_file_with_special_characters(self):
        """Testa organização com caracteres especiais"""
        # Dados com caracteres especiais
        special_data = ExtractedData(
            bank_info=BankInfo(
                name="Banco C&A S/A",
                agency="1234-5",
                account="67890-1"
            ),
            transactions=[],
            period="Janeiro/2024"
        )
        
        test_file = self.create_test_file("conteúdo", "extrato.pdf")
        self.sample_metadata.file_path = test_file
        
        result = self.organizer.organize_file(
            file_path=test_file,
            extracted_data=special_data,
            metadata=self.sample_metadata
        )
        
        organized_path = Path(result['organized_path'])
        
        # Caracteres especiais devem ser sanitizados
        assert "Banco_C_A_S_A" in str(organized_path)
        assert organized_path.exists()
    
    # Testes de backup
    def test_create_backup_success(self):
        """Testa criação bem-sucedida de backup"""
        test_file = self.create_test_file("conteúdo original", "teste.pdf")
        
        backup_path = self.organizer.create_backup(test_file)
        
        assert backup_path.exists()
        assert backup_path.parent == self.backup_dir
        
        # Verifica conteúdo
        with open(backup_path, 'r', encoding='utf-8') as f:
            content = f.read()
        assert content == "conteúdo original"
    
    def test_create_backup_with_timestamp(self):
        """Testa backup com timestamp"""
        test_file = self.create_test_file("conteúdo", "teste.pdf")
        
        backup_path = self.organizer.create_backup(test_file, add_timestamp=True)
        
        assert backup_path.exists()
        # Nome deve conter timestamp
        assert "_" in backup_path.stem
        assert len(backup_path.stem) > len("teste")
    
    def test_create_backup_file_not_exists(self):
        """Testa backup de arquivo inexistente"""
        non_existent = Path(self.temp_dir) / "inexistente.pdf"
        
        with pytest.raises(FileOrganizationError):
            self.organizer.create_backup(non_existent)
    
    # Testes de geração de nomes
    def test_generate_organized_filename(self):
        """Testa geração de nome organizado"""
        filename = self.organizer.generate_organized_filename(
            self.sample_data,
            self.sample_metadata
        )
        
        assert "Banco_do_Brasil" in filename
        assert "2024-01" in filename
        assert "extrato" in filename.lower()
        assert filename.endswith(".pdf")
    
    def test_generate_organized_filename_with_account(self):
        """Testa geração de nome com informações da conta"""
        filename = self.organizer.generate_organized_filename(
            self.sample_data,
            self.sample_metadata,
            include_account=True
        )
        
        assert "1234-5" in filename
        assert "67890-1" in filename
    
    def test_sanitize_filename(self):
        """Testa sanitização de nome de arquivo"""
        dirty_name = "Banco C&A S/A: Extrato <Janeiro> 2024*.pdf"
        clean_name = self.organizer.sanitize_filename(dirty_name)
        
        assert "&" not in clean_name
        assert "/" not in clean_name
        assert "<" not in clean_name
        assert ">" not in clean_name
        assert "*" not in clean_name
        assert ":" not in clean_name
    
    # Testes de estrutura de diretórios
    def test_create_directory_structure(self):
        """Testa criação de estrutura de diretórios"""
        target_dir = self.organizer.create_directory_structure(
            self.sample_data,
            self.sample_metadata
        )
        
        assert target_dir.exists()
        assert target_dir.is_dir()
        
        # Verifica hierarquia
        path_parts = target_dir.relative_to(self.output_dir).parts
        assert "Banco_do_Brasil" in path_parts
        assert "2024" in path_parts
        assert "01_Janeiro" in path_parts
    
    def test_create_directory_structure_custom_pattern(self):
        """Testa criação com padrão customizado"""
        custom_config = {
            'organization': {
                'folder_structure': '{bank}/{year}/{account}'
            }
        }
        
        organizer = FileOrganizer(
            output_directory=str(self.output_dir),
            backup_directory=str(self.backup_dir),
            config=custom_config
        )
        
        target_dir = organizer.create_directory_structure(
            self.sample_data,
            self.sample_metadata
        )
        
        path_parts = target_dir.relative_to(self.output_dir).parts
        assert "Banco_do_Brasil" in path_parts
        assert "2024" in path_parts
        assert "67890-1" in path_parts
    
    # Testes de verificação de espaço
    @patch('shutil.disk_usage')
    def test_check_disk_space_sufficient(self, mock_disk_usage):
        """Testa verificação com espaço suficiente"""
        # Mock: 10GB livres
        mock_disk_usage.return_value = (100_000_000_000, 90_000_000_000, 10_000_000_000)
        
        file_size = 1_000_000  # 1MB
        assert self.organizer.check_disk_space(file_size) == True
    
    @patch('shutil.disk_usage')
    def test_check_disk_space_insufficient(self, mock_disk_usage):
        """Testa verificação com espaço insuficiente"""
        # Mock: 100MB livres
        mock_disk_usage.return_value = (100_000_000_000, 99_900_000_000, 100_000_000)
        
        file_size = 200_000_000  # 200MB
        assert self.organizer.check_disk_space(file_size) == False
    
    # Testes de limpeza
    def test_cleanup_empty_folders(self):
        """Testa limpeza de pastas vazias"""
        # Cria estrutura com pastas vazias
        empty_dir1 = self.output_dir / "empty1"
        empty_dir2 = self.output_dir / "empty2" / "nested_empty"
        non_empty_dir = self.output_dir / "non_empty"
        
        empty_dir1.mkdir()
        empty_dir2.mkdir(parents=True)
        non_empty_dir.mkdir()
        
        # Adiciona arquivo em pasta não vazia
        (non_empty_dir / "file.txt").write_text("content")
        
        removed = self.organizer.cleanup_empty_folders()
        
        assert not empty_dir1.exists()
        assert not empty_dir2.exists()
        assert non_empty_dir.exists()
        assert len(removed) >= 2
    
    def test_cleanup_old_backups(self):
        """Testa limpeza de backups antigos"""
        # Cria backups de teste
        old_backup = self.backup_dir / "old_backup.pdf"
        recent_backup = self.backup_dir / "recent_backup.pdf"
        
        old_backup.write_text("old content")
        recent_backup.write_text("recent content")
        
        # Simula backup antigo
        import os
        import time
        old_time = time.time() - (31 * 24 * 60 * 60)  # 31 dias atrás
        os.utime(old_backup, (old_time, old_time))
        
        removed = self.organizer.cleanup_old_backups(days=30)
        
        assert not old_backup.exists()
        assert recent_backup.exists()
        assert len(removed) >= 1
    
    # Testes de relatórios
    def test_generate_organization_report(self):
        """Testa geração de relatório de organização"""
        # Organiza alguns arquivos
        test_file1 = self.create_test_file("conteúdo1", "extrato1.pdf")
        test_file2 = self.create_test_file("conteúdo2", "extrato2.pdf")
        
        self.sample_metadata.file_path = test_file1
        result1 = self.organizer.organize_file(test_file1, self.sample_data, self.sample_metadata)
        
        self.sample_metadata.file_path = test_file2
        result2 = self.organizer.organize_file(test_file2, self.sample_data, self.sample_metadata)
        
        # Gera relatório
        report = self.organizer.generate_organization_report()
        
        assert 'summary' in report
        assert 'files_organized' in report['summary']
        assert 'total_size' in report['summary']
        assert 'banks' in report
        assert 'folders_created' in report
        
        assert report['summary']['files_organized'] >= 2
        assert 'Banco do Brasil' in report['banks']
    
    def test_save_organization_report(self):
        """Testa salvamento de relatório"""
        # Organiza arquivo
        test_file = self.create_test_file("conteúdo", "extrato.pdf")
        self.sample_metadata.file_path = test_file
        self.organizer.organize_file(test_file, self.sample_data, self.sample_metadata)
        
        # Salva relatório
        report_path = self.organizer.save_organization_report()
        
        assert report_path.exists()
        assert report_path.suffix == '.json'
        
        # Verifica conteúdo
        with open(report_path, 'r', encoding='utf-8') as f:
            report_data = json.load(f)
        
        assert 'summary' in report_data
        assert 'timestamp' in report_data
    
    # Testes de detecção de duplicatas
    def test_find_duplicate_files(self):
        """Testa detecção de arquivos duplicados"""
        # Cria arquivos com mesmo conteúdo
        content = "conteúdo idêntico"
        file1 = self.create_test_file(content, "file1.pdf")
        file2 = self.create_test_file(content, "file2.pdf")
        file3 = self.create_test_file("conteúdo diferente", "file3.pdf")
        
        # Organiza arquivos
        files = [file1, file2, file3]
        for i, file_path in enumerate(files):
            self.sample_metadata.file_path = file_path
            self.organizer.organize_file(file_path, self.sample_data, self.sample_metadata)
        
        # Busca duplicatas
        duplicates = self.organizer.find_duplicate_files()
        
        # Deve encontrar file1 e file2 como duplicatas
        assert len(duplicates) >= 1
        duplicate_group = duplicates[0]
        assert len(duplicate_group) == 2
    
    def test_handle_duplicate_file_skip(self):
        """Testa tratamento de duplicata com skip"""
        test_file = self.create_test_file("conteúdo", "extrato.pdf")
        
        # Organiza arquivo
        self.sample_metadata.file_path = test_file
        result1 = self.organizer.organize_file(test_file, self.sample_data, self.sample_metadata)
        
        # Tenta organizar novamente com estratégia skip
        config = {'organization': {'duplicate_strategy': 'skip'}}
        organizer = FileOrganizer(
            output_directory=str(self.output_dir),
            backup_directory=str(self.backup_dir),
            config=config
        )
        
        result2 = organizer.handle_duplicate_file(
            Path(result1['organized_path']),
            test_file
        )
        
        assert result2 == Path(result1['organized_path'])
    
    # Testes de configuração
    def test_organizer_with_custom_config(self):
        """Testa organizador com configuração customizada"""
        custom_config = {
            'organization': {
                'folder_structure': '{bank}/{year}',
                'filename_pattern': '{bank}_{period}_{original}',
                'duplicate_strategy': 'rename',
                'create_backups': False
            }
        }
        
        organizer = FileOrganizer(
            output_directory=str(self.output_dir),
            backup_directory=str(self.backup_dir),
            config=custom_config
        )
        
        assert organizer.config['organization']['duplicate_strategy'] == 'rename'
        assert organizer.config['organization']['create_backups'] == False
    
    # Testes de tratamento de erros
    def test_organize_file_permission_error(self):
        """Testa erro de permissão durante organização"""
        test_file = self.create_test_file("conteúdo", "extrato.pdf")
        self.sample_metadata.file_path = test_file
        
        # Mock para simular erro de permissão
        with patch('shutil.copy2', side_effect=PermissionError("Permission denied")):
            with pytest.raises(FileOrganizationError):
                self.organizer.organize_file(test_file, self.sample_data, self.sample_metadata)
    
    def test_organize_file_disk_full(self):
        """Testa erro de disco cheio"""
        test_file = self.create_test_file("conteúdo", "extrato.pdf")
        self.sample_metadata.file_path = test_file
        
        # Mock para simular disco cheio
        with patch.object(self.organizer, 'check_disk_space', return_value=False):
            with pytest.raises(FileOrganizationError, match="Espaço insuficiente"):
                self.organizer.organize_file(test_file, self.sample_data, self.sample_metadata)
    
    def test_create_backup_io_error(self):
        """Testa erro de I/O durante backup"""
        test_file = self.create_test_file("conteúdo", "teste.pdf")
        
        # Mock para simular erro de I/O
        with patch('shutil.copy2', side_effect=IOError("I/O error")):
            with pytest.raises(FileOrganizationError):
                self.organizer.create_backup(test_file)
    
    # Testes de integração
    def test_full_organization_workflow(self):
        """Testa fluxo completo de organização"""
        # Cria múltiplos arquivos de teste
        files_data = [
            ("extrato_bb_jan.pdf", "Banco do Brasil", "Janeiro 2024"),
            ("extrato_bb_fev.pdf", "Banco do Brasil", "Fevereiro 2024"),
            ("extrato_caixa_jan.pdf", "Caixa Econômica", "Janeiro 2024")
        ]
        
        organized_files = []
        
        for filename, bank, period in files_data:
            # Cria arquivo
            test_file = self.create_test_file(f"Conteúdo de {filename}", filename)
            
            # Cria dados específicos
            data = ExtractedData(
                bank_info=BankInfo(name=bank, agency="1234-5", account="67890-1"),
                transactions=[],
                period=period
            )
            
            metadata = FileMetadata(
                file_path=test_file,
                file_size=test_file.stat().st_size,
                file_type=test_file.suffix,
                encoding="utf-8",
                created_date=datetime.now(),
                modified_date=datetime.now()
            )
            
            # Organiza arquivo
            result = self.organizer.organize_file(test_file, data, metadata)
            organized_files.append(result)
        
        # Verifica resultados
        assert len(organized_files) == 3
        
        # Verifica estrutura criada
        bb_dir = self.output_dir / "Banco_do_Brasil"
        caixa_dir = self.output_dir / "Caixa_Economica"
        
        assert bb_dir.exists()
        assert caixa_dir.exists()
        
        # Verifica arquivos organizados
        for result in organized_files:
            organized_path = Path(result['organized_path'])
            backup_path = Path(result['backup_path'])
            
            assert organized_path.exists()
            assert backup_path.exists()
        
        # Gera relatório final
        report = self.organizer.generate_organization_report()
        
        assert report['summary']['files_organized'] == 3
        assert len(report['banks']) == 2
        assert 'Banco do Brasil' in report['banks']
        assert 'Caixa Econômica' in report['banks']

if __name__ == "__main__":
    pytest.main([__file__, "-v"])