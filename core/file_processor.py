# -*- coding: utf-8 -*-
"""
Processador de arquivos para extração de texto de diferentes formatos
"""

import os
import csv
import chardet
import logging
from pathlib import Path
from typing import Optional, Dict, Any, List
from io import StringIO

try:
    import PyPDF2
    import pdfplumber
except ImportError:
    PyPDF2 = None
    pdfplumber = None

try:
    import pandas as pd
    import openpyxl
except ImportError:
    pd = None
    openpyxl = None

try:
    from ofxtools.Parser import OFXTree
except ImportError:
    OFXTree = None

from .data_models import FileMetadata
from config.settings import config_manager

logger = logging.getLogger(__name__)

class FileProcessor:
    """Processador de arquivos para extração de texto"""
    
    def __init__(self):
        self.supported_extensions = config_manager.get_supported_extensions()
        self.max_file_size = config_manager.get('file_settings.max_file_size_mb', 50) * 1024 * 1024
        self.fallback_encodings = config_manager.get('file_settings.fallback_encodings', 
                                                   ['utf-8', 'iso-8859-1', 'windows-1252', 'cp1252'])
    
    def extract_text(self, file_path: Path) -> str:
        """Extrai texto do arquivo baseado na extensão"""
        if not self.validate_file(file_path):
            raise ValueError(f"Arquivo inválido ou não suportado: {file_path}")
        
        file_path = Path(file_path)
        extension = file_path.suffix.lower()
        
        logger.info(f"Extraindo texto de {file_path} (tipo: {extension})")
        
        try:
            if extension == '.pdf':
                return self._extract_pdf(file_path)
            elif extension in ['.xlsx', '.xls']:
                return self._extract_excel(file_path)
            elif extension == '.csv':
                return self._extract_csv(file_path)
            elif extension in ['.ofx', '.qif']:
                return self._extract_ofx(file_path)
            elif extension == '.txt':
                return self._extract_txt(file_path)
            else:
                raise ValueError(f"Extensão não suportada: {extension}")
                
        except Exception as e:
            logger.error(f"Erro ao extrair texto de {file_path}: {e}")
            raise
    
    def _extract_pdf(self, file_path: Path) -> str:
        """Extrai texto de arquivo PDF"""
        if not PyPDF2 or not pdfplumber:
            raise ImportError("Bibliotecas PDF não instaladas (PyPDF2, pdfplumber)")
        
        text = ""
        
        # Tenta primeiro com PyPDF2
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        except Exception as e:
            logger.warning(f"PyPDF2 falhou para {file_path}: {e}")
            text = ""
        
        # Se PyPDF2 não funcionou, tenta pdfplumber
        if not text.strip():
            try:
                with pdfplumber.open(file_path) as pdf:
                    for page in pdf.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n"
            except Exception as e:
                logger.error(f"pdfplumber também falhou para {file_path}: {e}")
                raise
        
        if not text.strip():
            raise ValueError("Não foi possível extrair texto do PDF")
        
        return text.strip()
    
    def _extract_excel(self, file_path: Path) -> str:
        """Extrai texto de arquivo Excel"""
        if not pd or not openpyxl:
            raise ImportError("Bibliotecas Excel não instaladas (pandas, openpyxl)")
        
        try:
            # Lê todas as planilhas
            excel_file = pd.ExcelFile(file_path)
            all_text = []
            
            for sheet_name in excel_file.sheet_names:
                df = pd.read_excel(file_path, sheet_name=sheet_name, header=None)
                
                # Converte DataFrame para texto
                sheet_text = f"=== PLANILHA: {sheet_name} ===\n"
                
                for index, row in df.iterrows():
                    row_text = " | ".join([str(cell) if pd.notna(cell) else "" for cell in row])
                    if row_text.strip():
                        sheet_text += row_text + "\n"
                
                all_text.append(sheet_text)
            
            return "\n\n".join(all_text)
            
        except Exception as e:
            logger.error(f"Erro ao processar Excel {file_path}: {e}")
            raise
    
    def _extract_csv(self, file_path: Path) -> str:
        """Extrai texto de arquivo CSV"""
        encoding = self.detect_encoding(file_path)
        
        try:
            with open(file_path, 'r', encoding=encoding, newline='') as file:
                # Detecta delimitador
                sample = file.read(1024)
                file.seek(0)
                
                sniffer = csv.Sniffer()
                try:
                    delimiter = sniffer.sniff(sample).delimiter
                except:
                    delimiter = ','
                
                # Lê CSV
                csv_reader = csv.reader(file, delimiter=delimiter)
                rows = []
                
                for row in csv_reader:
                    row_text = " | ".join(row)
                    if row_text.strip():
                        rows.append(row_text)
                
                return "\n".join(rows)
                
        except Exception as e:
            logger.error(f"Erro ao processar CSV {file_path}: {e}")
            raise
    
    def _extract_ofx(self, file_path: Path) -> str:
        """Extrai texto de arquivo OFX/QIF"""
        if not OFXTree:
            # Fallback para leitura como texto
            logger.warning("ofxtools não disponível, lendo OFX como texto")
            return self._extract_txt(file_path)
        
        try:
            with open(file_path, 'rb') as file:
                ofx_parser = OFXTree()
                ofx_parser.parse(file)
                
                # Extrai informações principais
                text_parts = []
                
                # Informações da instituição
                if hasattr(ofx_parser, 'sonrs'):
                    for sonrs in ofx_parser.sonrs:
                        if hasattr(sonrs, 'fi'):
                            text_parts.append(f"Instituição: {sonrs.fi.org}")
                            text_parts.append(f"FID: {sonrs.fi.fid}")
                
                # Informações da conta
                if hasattr(ofx_parser, 'stmtrs'):
                    for stmt in ofx_parser.stmtrs:
                        if hasattr(stmt, 'bankacctfrom'):
                            acct = stmt.bankacctfrom
                            text_parts.append(f"Banco ID: {acct.bankid}")
                            text_parts.append(f"Conta: {acct.acctid}")
                            text_parts.append(f"Tipo: {acct.accttype}")
                        
                        if hasattr(stmt, 'banktranlist'):
                            tranlist = stmt.banktranlist
                            text_parts.append(f"Período: {tranlist.dtstart} a {tranlist.dtend}")
                
                return "\n".join(text_parts)
                
        except Exception as e:
            logger.warning(f"Erro ao processar OFX {file_path}: {e}, tentando como texto")
            return self._extract_txt(file_path)
    
    def _extract_txt(self, file_path: Path) -> str:
        """Extrai texto de arquivo TXT"""
        encoding = self.detect_encoding(file_path)
        
        try:
            with open(file_path, 'r', encoding=encoding) as file:
                return file.read()
        except Exception as e:
            logger.error(f"Erro ao processar TXT {file_path}: {e}")
            raise
    
    def detect_encoding(self, file_path: Path) -> str:
        """Detecta encoding do arquivo"""
        try:
            with open(file_path, 'rb') as file:
                raw_data = file.read(10000)  # Lê primeiros 10KB
                result = chardet.detect(raw_data)
                
                if result['encoding'] and result['confidence'] > 0.7:
                    return result['encoding']
        except Exception as e:
            logger.warning(f"Erro na detecção de encoding para {file_path}: {e}")
        
        # Tenta encodings comuns
        for encoding in self.fallback_encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as file:
                    file.read(1000)  # Testa leitura
                    return encoding
            except (UnicodeDecodeError, UnicodeError):
                continue
        
        # Fallback final
        return 'utf-8'
    
    def validate_file(self, file_path: Path) -> bool:
        """Valida se arquivo pode ser processado"""
        file_path = Path(file_path)
        
        # Verifica se arquivo existe
        if not file_path.exists():
            logger.error(f"Arquivo não encontrado: {file_path}")
            return False
        
        # Verifica se é arquivo (não diretório)
        if not file_path.is_file():
            logger.error(f"Caminho não é um arquivo: {file_path}")
            return False
        
        # Verifica extensão
        if file_path.suffix.lower() not in self.supported_extensions:
            logger.error(f"Extensão não suportada: {file_path.suffix}")
            return False
        
        # Verifica tamanho
        try:
            file_size = file_path.stat().st_size
            if file_size > self.max_file_size:
                logger.error(f"Arquivo muito grande: {file_size / 1024 / 1024:.1f}MB > {self.max_file_size / 1024 / 1024}MB")
                return False
            
            if file_size == 0:
                logger.error(f"Arquivo vazio: {file_path}")
                return False
                
        except Exception as e:
            logger.error(f"Erro ao verificar tamanho do arquivo {file_path}: {e}")
            return False
        
        # Verifica permissões de leitura
        if not os.access(file_path, os.R_OK):
            logger.error(f"Sem permissão de leitura: {file_path}")
            return False
        
        return True
    
    def get_file_metadata(self, file_path: Path) -> FileMetadata:
        """Obtém metadados do arquivo"""
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"Arquivo não encontrado: {file_path}")
        
        stat = file_path.stat()
        
        return FileMetadata(
            file_path=file_path,
            file_size=stat.st_size,
            file_extension=file_path.suffix.lower(),
            encoding=self.detect_encoding(file_path) if file_path.suffix.lower() in ['.txt', '.csv'] else None
        )
    
    def get_supported_files(self, directory: Path, recursive: bool = True) -> List[Path]:
        """Encontra todos os arquivos suportados em um diretório"""
        directory = Path(directory)
        
        if not directory.exists() or not directory.is_dir():
            raise ValueError(f"Diretório inválido: {directory}")
        
        supported_files = []
        
        # Padrão de busca
        pattern = "**/*" if recursive else "*"
        
        for file_path in directory.glob(pattern):
            if file_path.is_file() and self.validate_file(file_path):
                supported_files.append(file_path)
        
        # Ordena por nome
        supported_files.sort(key=lambda x: x.name.lower())
        
        logger.info(f"Encontrados {len(supported_files)} arquivos suportados em {directory}")
        
        return supported_files
    
    def estimate_processing_time(self, files: List[Path]) -> float:
        """Estima tempo de processamento baseado no tamanho dos arquivos"""
        total_size = sum(f.stat().st_size for f in files if f.exists())
        
        # Estimativa baseada em experiência: ~1MB por segundo
        base_time = total_size / (1024 * 1024)  # segundos
        
        # Adiciona overhead por arquivo
        overhead_per_file = 2.0  # segundos
        total_overhead = len(files) * overhead_per_file
        
        return base_time + total_overhead
    
    @staticmethod
    def check_dependencies() -> Dict[str, bool]:
        """Verifica quais dependências estão disponíveis"""
        return {
            'pdf': PyPDF2 is not None and pdfplumber is not None,
            'excel': pd is not None and openpyxl is not None,
            'ofx': OFXTree is not None,
            'csv': True,  # Sempre disponível
            'txt': True   # Sempre disponível
        }
    
    @staticmethod
    def get_missing_dependencies() -> List[str]:
        """Retorna lista de dependências em falta"""
        deps = FileProcessor.check_dependencies()
        missing = []
        
        if not deps['pdf']:
            missing.extend(['PyPDF2', 'pdfplumber'])
        if not deps['excel']:
            missing.extend(['pandas', 'openpyxl'])
        if not deps['ofx']:
            missing.append('ofxtools')
        
        return missing