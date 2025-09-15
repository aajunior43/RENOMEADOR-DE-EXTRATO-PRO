# -*- coding: utf-8 -*-
"""
Setup script para o Organizador de Extratos Bancários
"""

from setuptools import setup, find_packages
from pathlib import Path
import re

# Lê o README
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text(encoding='utf-8') if (this_directory / "README.md").exists() else ""

# Lê a versão do __init__.py
def get_version():
    """Extrai versão do arquivo __init__.py"""
    try:
        with open('config/__init__.py', 'r', encoding='utf-8') as f:
            content = f.read()
            version_match = re.search(r'^__version__ = ["\']([^"\']*)["\']', content, re.M)
            if version_match:
                return version_match.group(1)
    except FileNotFoundError:
        pass
    return "1.0.0"

# Lê os requirements
def get_requirements():
    """Lê requirements do arquivo requirements.txt"""
    try:
        with open('requirements.txt', 'r', encoding='utf-8') as f:
            return [line.strip() for line in f if line.strip() and not line.startswith('#')]
    except FileNotFoundError:
        return [
            'google-generativeai>=0.3.0',
            'PyPDF2>=3.0.0',
            'pdfplumber>=0.9.0',
            'openpyxl>=3.1.0',
            'pandas>=2.0.0',
            'ofxparse>=0.21',
            'cryptography>=41.0.0',
            'psutil>=5.9.0',
            'requests>=2.31.0',
            'chardet>=5.2.0'
        ]

# Configuração do pacote
setup(
    name="bank-statement-organizer",
    version=get_version(),
    author="Bank Statement Organizer Team",
    author_email="contact@bankorganizer.com",
    description="Sistema inteligente para organização de extratos bancários usando IA",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/bankorganizer/bank-statement-organizer",
    project_urls={
        "Bug Reports": "https://github.com/bankorganizer/bank-statement-organizer/issues",
        "Source": "https://github.com/bankorganizer/bank-statement-organizer",
        "Documentation": "https://bankorganizer.readthedocs.io/",
    },
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: End Users/Desktop",
        "Intended Audience :: Financial and Insurance Industry",
        "Topic :: Office/Business :: Financial :: Accounting",
        "Topic :: Utilities",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Operating System :: OS Independent",
        "Environment :: Win32 (MS Windows)",
        "Environment :: X11 Applications",
        "Environment :: MacOS X",
        "Natural Language :: Portuguese (Brazilian)",
        "Natural Language :: English",
    ],
    keywords=[
        "bank", "statement", "organizer", "ai", "gemini", 
        "pdf", "excel", "finance", "automation", "extrato", 
        "bancario", "organizador", "inteligencia artificial"
    ],
    python_requires=">=3.8",
    install_requires=get_requirements(),
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
            "pytest-mock>=3.10.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
            "mypy>=1.0.0",
            "pre-commit>=3.0.0",
        ],
        "gui": [
            "tkinter",  # Geralmente incluído no Python
        ],
        "advanced": [
            "tabula-py>=2.7.0",  # Para PDFs com tabelas complexas
            "camelot-py[cv]>=0.11.0",  # Para extração avançada de tabelas
            "pytesseract>=0.3.10",  # Para OCR
            "Pillow>=10.0.0",  # Para processamento de imagens
        ],
        "performance": [
            "numba>=0.58.0",  # Para aceleração numérica
            "cython>=3.0.0",  # Para compilação
        ],
        "all": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
            "pytest-mock>=3.10.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
            "mypy>=1.0.0",
            "pre-commit>=3.0.0",
            "tabula-py>=2.7.0",
            "camelot-py[cv]>=0.11.0",
            "pytesseract>=0.3.10",
            "Pillow>=10.0.0",
            "numba>=0.58.0",
            "cython>=3.0.0",
        ]
    },
    entry_points={
        "console_scripts": [
            "bank-organizer=cli.cli_processor:main",
            "bank-organizer-gui=main:main",
        ],
    },
    include_package_data=True,
    package_data={
        "config": ["*.json", "*.yaml", "*.yml"],
        "gui": ["*.ico", "*.png", "*.gif"],
        "": ["*.md", "*.txt", "*.rst"],
    },
    data_files=[
        ("share/bank-organizer/config", ["config/default_settings.json"]) if Path("config/default_settings.json").exists() else None,
        ("share/bank-organizer/docs", ["README.md"]) if Path("README.md").exists() else None,
    ],
    zip_safe=False,
    platforms=["any"],
    license="MIT",
    
    # Metadados adicionais
    download_url="https://github.com/bankorganizer/bank-statement-organizer/archive/v{}.tar.gz".format(get_version()),
    
    # Configurações de build
    options={
        "build_exe": {
            "packages": [
                "tkinter", "google.generativeai", "PyPDF2", "pdfplumber",
                "openpyxl", "pandas", "ofxparse", "cryptography", "psutil"
            ],
            "include_files": [
                ("config/", "config/"),
                ("README.md", "README.md") if Path("README.md").exists() else None,
            ],
            "excludes": ["test", "tests", "pytest"],
        }
    },
    
    # Comandos personalizados
    cmdclass={},
)

# Informações pós-instalação
print("""
🎉 Instalação do Organizador de Extratos Bancários concluída!

📋 Próximos passos:

1. Configure uma chave de API do Google Gemini:
   bank-organizer add-key SUA_CHAVE_AQUI --description "Chave principal"

2. Teste a configuração:
   bank-organizer test-api

3. Processe seus extratos:
   bank-organizer process /caminho/para/extratos -o /caminho/de/saida

4. Ou use a interface gráfica:
   bank-organizer-gui

📚 Documentação: https://bankorganizer.readthedocs.io/
🐛 Reportar bugs: https://github.com/bankorganizer/bank-statement-organizer/issues
💬 Suporte: contact@bankorganizer.com

✨ Obrigado por usar o Organizador de Extratos Bancários!
""")