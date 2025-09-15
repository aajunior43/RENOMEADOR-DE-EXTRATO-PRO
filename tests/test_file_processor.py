# -*- coding: utf-8 -*-
"""
Testes para o módulo FileProcessor
"""

import pytest
import tempfile
import os
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import pandas as pd
from io import BytesIO

from core.file_processor import FileProcessor
from core.data_models import FileMetadata
from exceptions import FileProcessingError

class TestFileProcessor:
    """Testes para a classe FileProcessor"""
    
    def setup_method(self):
        """Configuração para cada teste"""
        self.processor = FileProcessor()
        self.temp_dir = tempfile.mkdtemp()
    
    def teardown_method(self):
        """Limpeza após cada teste"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def create_temp_file(self, content: str, extension: str) -> Path:
        """Cria arquivo temporário para teste"""
        temp_file = Path(self.temp_dir) / f"test{extension}"
        with open(temp_file, 'w', encoding='utf-8') as f:
            f.write(content)
        return temp_file
    
    def create_temp_binary_file(self, content: bytes, extension: str) -> Path:
        """Cria arquivo binário temporário para teste"""
        temp_file = Path(self.temp_dir) / f"test{extension}"
        with open(temp_file, 'wb') as f:
            f.write(content)
        return temp_file
    
    # Testes de validação de arquivo
    def test_validate_file_exists(self):
        """Testa validação de arquivo existente"""
        temp_file = self.create_temp_file("test content", ".txt")
        assert self.processor.validate_file(temp_file) == True
    
    def test_validate_file_not_exists(self):
        """Testa validação de arquivo inexistente"""
        non_existent = Path(self.temp_dir) / "non_existent.txt"
        assert self.processor.validate_file(non_existent) == False
    
    def test_validate_file_too_large(self):
        """Testa validação de arquivo muito grande"""
        temp_file = self.create_temp_file("x" * 1000, ".txt")
        
        # Mock config para tamanho máximo pequeno
        with patch.object(self.processor, 'config', {'files': {'max_size_mb': 0.0001}}):
            assert self.processor.validate_file(temp_file) == False
    
    def test_validate_file_unsupported_type(self):
        """Testa validação de tipo não suportado"""
        temp_file = self.create_temp_file("test", ".unsupported")
        assert self.processor.validate_file(temp_file) == False
    
    # Testes de extração de texto
    def test_extract_text_txt(self):
        """Testa extração de texto de arquivo TXT"""
        content = "Banco do Brasil\nExtrato de Conta Corrente\nJaneiro 2024"
        temp_file = self.create_temp_file(content, ".txt")
        
        result = self.processor.extract_text(temp_file)
        assert result == content
    
    def test_extract_text_csv(self):
        """Testa extração de texto de arquivo CSV"""
        content = "Data,Descrição,Valor\n2024-01-15,PIX Recebido,100.00\n2024-01-16,Compra Débito,-50.00"
        temp_file = self.create_temp_file(content, ".csv")
        
        result = self.processor.extract_text(temp_file)
        assert "PIX Recebido" in result
        assert "100.00" in result
    
    @patch('core.file_processor.PyPDF2.PdfReader')
    def test_extract_text_pdf_success(self, mock_pdf_reader):
        """Testa extração bem-sucedida de PDF"""
        # Mock do PDF reader
        mock_page = Mock()
        mock_page.extract_text.return_value = "Banco do Brasil - Extrato"
        
        mock_reader = Mock()
        mock_reader.pages = [mock_page]
        mock_pdf_reader.return_value = mock_reader
        
        temp_file = self.create_temp_binary_file(b"fake pdf content", ".pdf")
        
        result = self.processor.extract_text(temp_file)
        assert "Banco do Brasil - Extrato" in result
    
    @patch('core.file_processor.pdfplumber.open')
    def test_extract_text_pdf_fallback(self, mock_pdfplumber):
        """Testa fallback para pdfplumber quando PyPDF2 falha"""
        # Mock pdfplumber
        mock_page = Mock()
        mock_page.extract_text.return_value = "Texto extraído com pdfplumber"
        
        mock_pdf = Mock()
        mock_pdf.pages = [mock_page]
        mock_pdf.__enter__ = Mock(return_value=mock_pdf)
        mock_pdf.__exit__ = Mock(return_value=None)
        mock_pdfplumber.return_value = mock_pdf
        
        temp_file = self.create_temp_binary_file(b"fake pdf content", ".pdf")
        
        # Mock PyPDF2 para falhar
        with patch('core.file_processor.PyPDF2.PdfReader', side_effect=Exception("PyPDF2 failed")):
            result = self.processor.extract_text(temp_file)
            assert "Texto extraído com pdfplumber" in result
    
    @patch('core.file_processor.pd.read_excel')
    def test_extract_text_excel(self, mock_read_excel):
        """Testa extração de texto de Excel"""
        # Mock DataFrame
        mock_df = pd.DataFrame({
            'Data': ['2024-01-15', '2024-01-16'],
            'Descrição': ['PIX Recebido', 'Compra Débito'],
            'Valor': [100.00, -50.00]
        })
        mock_read_excel.return_value = mock_df
        
        temp_file = self.create_temp_binary_file(b"fake excel content", ".xlsx")
        
        result = self.processor.extract_text(temp_file)
        assert "PIX Recebido" in result
        assert "100.0" in result
    
    @patch('core.file_processor.ofxparse.OfxParser.parse')
    def test_extract_text_ofx(self, mock_ofx_parse):
        """Testa extração de texto de OFX"""
        # Mock OFX data
        mock_transaction = Mock()
        mock_transaction.payee = "PIX Recebido"
        mock_transaction.amount = 100.00
        mock_transaction.date = "2024-01-15"
        mock_transaction.memo = "Transferência PIX"
        
        mock_account = Mock()
        mock_account.statement.transactions = [mock_transaction]
        mock_account.account_id = "12345-6"
        mock_account.routing_number = "001"
        
        mock_ofx = Mock()
        mock_ofx.accounts = [mock_account]
        mock_ofx_parse.return_value = mock_ofx
        
        temp_file = self.create_temp_file("fake ofx content", ".ofx")
        
        result = self.processor.extract_text(temp_file)
        assert "PIX Recebido" in result
        assert "100.0" in result
    
    def test_extract_text_unsupported_format(self):
        """Testa extração de formato não suportado"""
        temp_file = self.create_temp_file("content", ".unsupported")
        
        with pytest.raises(FileProcessingError):
            self.processor.extract_text(temp_file)
    
    def test_extract_text_empty_file(self):
        """Testa extração de arquivo vazio"""
        temp_file = self.create_temp_file("", ".txt")
        
        result = self.processor.extract_text(temp_file)
        assert result == ""
    
    # Testes de detecção de encoding
    @patch('core.file_processor.chardet.detect')
    def test_detect_encoding_success(self, mock_detect):
        """Testa detecção bem-sucedida de encoding"""
        mock_detect.return_value = {'encoding': 'utf-8', 'confidence': 0.99}
        
        temp_file = self.create_temp_file("test content", ".txt")
        
        encoding = self.processor.detect_encoding(temp_file)
        assert encoding == 'utf-8'
    
    @patch('core.file_processor.chardet.detect')
    def test_detect_encoding_fallback(self, mock_detect):
        """Testa fallback para utf-8 quando detecção falha"""
        mock_detect.return_value = {'encoding': None, 'confidence': 0.1}
        
        temp_file = self.create_temp_file("test content", ".txt")
        
        encoding = self.processor.detect_encoding(temp_file)
        assert encoding == 'utf-8'
    
    # Testes de metadados
    def test_get_file_metadata(self):
        """Testa obtenção de metadados do arquivo"""
        content = "test content"
        temp_file = self.create_temp_file(content, ".txt")
        
        metadata = self.processor.get_file_metadata(temp_file)
        
        assert isinstance(metadata, FileMetadata)
        assert metadata.file_path == temp_file
        assert metadata.file_size > 0
        assert metadata.file_type == ".txt"
        assert metadata.encoding == "utf-8"
        assert metadata.created_date is not None
        assert metadata.modified_date is not None
    
    # Testes de busca de arquivos
    def test_find_supported_files(self):
        """Testa busca de arquivos suportados"""
        # Cria arquivos de teste
        self.create_temp_file("content1", ".pdf")
        self.create_temp_file("content2", ".xlsx")
        self.create_temp_file("content3", ".txt")
        self.create_temp_file("content4", ".unsupported")
        
        # Cria subdiretório
        sub_dir = Path(self.temp_dir) / "subdir"
        sub_dir.mkdir()
        self.create_temp_file("content5", ".csv")
        
        files = self.processor.find_supported_files(Path(self.temp_dir))
        
        # Deve encontrar apenas arquivos suportados
        extensions = [f.suffix for f in files]
        assert ".pdf" in extensions
        assert ".xlsx" in extensions
        assert ".txt" in extensions
        assert ".unsupported" not in extensions
        assert len(files) >= 3
    
    def test_find_supported_files_empty_directory(self):
        """Testa busca em diretório vazio"""
        empty_dir = Path(self.temp_dir) / "empty"
        empty_dir.mkdir()
        
        files = self.processor.find_supported_files(empty_dir)
        assert len(files) == 0
    
    # Testes de estimativa de tempo
    def test_estimate_processing_time(self):
        """Testa estimativa de tempo de processamento"""
        files = [
            self.create_temp_file("content1", ".txt"),
            self.create_temp_file("content2", ".csv"),
            self.create_temp_file("content3", ".pdf")
        ]
        
        estimated_time = self.processor.estimate_processing_time(files)
        
        assert isinstance(estimated_time, (int, float))
        assert estimated_time > 0
    
    def test_estimate_processing_time_empty_list(self):
        """Testa estimativa para lista vazia"""
        estimated_time = self.processor.estimate_processing_time([])
        assert estimated_time == 0
    
    # Testes de verificação de dependências
    def test_check_dependencies(self):
        """Testa verificação de dependências"""
        missing = self.processor.check_dependencies()
        
        # Deve retornar lista (pode estar vazia se todas as dependências estão instaladas)
        assert isinstance(missing, list)
    
    # Testes de tratamento de erros
    def test_extract_text_file_not_found(self):
        """Testa extração de arquivo inexistente"""
        non_existent = Path(self.temp_dir) / "non_existent.txt"
        
        with pytest.raises(FileProcessingError):
            self.processor.extract_text(non_existent)
    
    def test_extract_text_permission_denied(self):
        """Testa extração com erro de permissão"""
        temp_file = self.create_temp_file("content", ".txt")
        
        # Mock para simular erro de permissão
        with patch('builtins.open', side_effect=PermissionError("Permission denied")):
            with pytest.raises(FileProcessingError):
                self.processor.extract_text(temp_file)
    
    @patch('core.file_processor.PyPDF2.PdfReader')
    @patch('core.file_processor.pdfplumber.open')
    def test_extract_text_pdf_both_fail(self, mock_pdfplumber, mock_pypdf2):
        """Testa quando ambos PyPDF2 e pdfplumber falham"""
        mock_pypdf2.side_effect = Exception("PyPDF2 failed")
        mock_pdfplumber.side_effect = Exception("pdfplumber failed")
        
        temp_file = self.create_temp_binary_file(b"fake pdf", ".pdf")
        
        with pytest.raises(FileProcessingError):
            self.processor.extract_text(temp_file)
    
    # Testes de configuração
    def test_processor_with_custom_config(self):
        """Testa processador com configuração customizada"""
        custom_config = {
            'files': {
                'max_size_mb': 50,
                'supported_extensions': ['.txt', '.pdf']
            }
        }
        
        processor = FileProcessor(custom_config)
        assert processor.config['files']['max_size_mb'] == 50
    
    # Testes de performance
    def test_extract_text_large_file_performance(self):
        """Testa performance com arquivo grande"""
        # Cria arquivo de texto grande
        large_content = "Linha de teste\n" * 10000
        temp_file = self.create_temp_file(large_content, ".txt")
        
        import time
        start_time = time.time()
        result = self.processor.extract_text(temp_file)
        end_time = time.time()
        
        # Deve processar em tempo razoável (menos de 5 segundos)
        assert (end_time - start_time) < 5.0
        assert len(result) > 100000  # Deve ter extraído o conteúdo
    
    # Testes de integração
    def test_full_processing_workflow(self):
        """Testa fluxo completo de processamento"""
        # Cria arquivo de teste com conteúdo bancário
        content = """
        Banco do Brasil
        Extrato de Conta Corrente
        Período: Janeiro 2024
        Agência: 1234-5
        Conta: 67890-1
        
        Data        Descrição           Valor
        15/01/2024  PIX Recebido        +100,00
        16/01/2024  Compra Débito       -50,00
        """
        temp_file = self.create_temp_file(content, ".txt")
        
        # Valida arquivo
        assert self.processor.validate_file(temp_file) == True
        
        # Obtém metadados
        metadata = self.processor.get_file_metadata(temp_file)
        assert metadata.file_size > 0
        
        # Extrai texto
        extracted_text = self.processor.extract_text(temp_file)
        assert "Banco do Brasil" in extracted_text
        assert "PIX Recebido" in extracted_text
        assert "100,00" in extracted_text

if __name__ == "__main__":
    pytest.main([__file__, "-v"])