#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bank Statement Organizer - Ponto de entrada principal

Este módulo serve como ponto de entrada para a aplicação Bank Statement Organizer,
fornecendo interfaces tanto gráfica (GUI) quanto de linha de comando (CLI).

Usage:
    # Interface gráfica (padrão)
    python main.py
    
    # Interface de linha de comando
    python main.py --cli [argumentos]
    
    # Ajuda
    python main.py --help

Author: Bank Statement Organizer Team
Version: 1.0.0
"""

import sys
import os
import argparse
import logging
from pathlib import Path
from typing import Optional, List

# Adicionar o diretório raiz ao Python path
ROOT_DIR = Path(__file__).parent
sys.path.insert(0, str(ROOT_DIR))

# Configurar logging básico
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def check_dependencies() -> bool:
    """
    Verifica se todas as dependências necessárias estão instaladas.
    
    Returns:
        True se todas as dependências estão disponíveis, False caso contrário
    """
    required_packages = [
        'tkinter',
        'requests',
        'pandas',
        'openpyxl',
        'PyPDF2',
        'chardet',
        'cryptography'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            if package == 'tkinter':
                import tkinter
            elif package == 'requests':
                import requests
            elif package == 'pandas':
                import pandas
            elif package == 'openpyxl':
                import openpyxl
            elif package == 'PyPDF2':
                import PyPDF2
            elif package == 'chardet':
                import chardet
            elif package == 'cryptography':
                import cryptography
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print(f"❌ Dependências faltando: {', '.join(missing_packages)}")
        print("\nPara instalar as dependências, execute:")
        print("pip install -r requirements.txt")
        return False
    
    return True

def setup_environment():
    """
    Configura o ambiente da aplicação.
    """
    # Criar diretórios necessários
    directories = [
        ROOT_DIR / "logs",
        ROOT_DIR / "config" / "user",
        ROOT_DIR / "data" / "temp",
        ROOT_DIR / "data" / "backup"
    ]
    
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)
    
    # Configurar logging avançado
    try:
        from utils.logging_config import setup_logging
        setup_logging()
        logger.info("Sistema de logging configurado")
    except ImportError:
        logger.warning("Sistema de logging avançado não disponível")

def run_gui():
    """
    Executa a interface gráfica da aplicação.
    """
    try:
        logger.info("Iniciando interface gráfica")
        
        from gui.main_window import MainWindow
        import tkinter as tk
        
        # Inicializar aplicação
        app = MainWindow()
        
        # Mostrar janela principal
        app.root.deiconify()
        
        # Iniciar loop principal
        logger.info("Interface gráfica iniciada com sucesso")
        app.root.mainloop()
        
    except ImportError as e:
        logger.error(f"Erro ao importar módulos GUI: {e}")
        print("❌ Erro: Não foi possível iniciar a interface gráfica")
        print("Verifique se todas as dependências estão instaladas")
        sys.exit(1)
    except Exception as e:
        logger.exception("Erro inesperado na interface gráfica")
        print(f"❌ Erro inesperado: {e}")
        sys.exit(1)

def run_cli(args: List[str]):
    """
    Executa a interface de linha de comando.
    
    Args:
        args: Argumentos da linha de comando
    """
    try:
        logger.info("Iniciando interface de linha de comando")
        
        from cli.cli_processor import CLIProcessor
        
        # Inicializar processador CLI
        cli = CLIProcessor()
        
        # Executar comando
        result = cli.run(args)
        
        logger.info("Interface CLI executada com sucesso")
        sys.exit(result)
        
    except ImportError as e:
        logger.error(f"Erro ao importar módulos CLI: {e}")
        print("❌ Erro: Não foi possível iniciar a interface CLI")
        print("Verifique se todas as dependências estão instaladas")
        sys.exit(1)
    except Exception as e:
        logger.exception("Erro inesperado na interface CLI")
        print(f"❌ Erro inesperado: {e}")
        sys.exit(1)

def show_version():
    """
    Mostra informações de versão da aplicação.
    """
    try:
        from config import __version__, __author__
        print(f"Bank Statement Organizer v{__version__}")
        print(f"Autor: {__author__}")
        print(f"Python: {sys.version}")
        print(f"Plataforma: {sys.platform}")
    except ImportError:
        print("Bank Statement Organizer v1.0.0")
        print("Autor: Bank Statement Organizer Team")

def show_system_info():
    """
    Mostra informações detalhadas do sistema.
    """
    import platform
    
    print("=== Informações do Sistema ===")
    print(f"Sistema Operacional: {platform.system()} {platform.release()}")
    print(f"Arquitetura: {platform.machine()}")
    print(f"Python: {sys.version}")
    print(f"Diretório de trabalho: {os.getcwd()}")
    print(f"Diretório da aplicação: {ROOT_DIR}")
    
    # Verificar dependências
    print("\n=== Status das Dependências ===")
    if check_dependencies():
        print("✅ Todas as dependências estão instaladas")
    else:
        print("❌ Algumas dependências estão faltando")

def create_parser() -> argparse.ArgumentParser:
    """
    Cria e configura o parser de argumentos da linha de comando.
    
    Returns:
        Parser configurado
    """
    parser = argparse.ArgumentParser(
        prog="Bank Statement Organizer",
        description="Organizador inteligente de extratos bancários usando IA",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos de uso:
  python main.py                           # Interface gráfica
  python main.py --cli process arquivo.pdf # Processar arquivo via CLI
  python main.py --version                 # Mostrar versão
  python main.py --system-info             # Informações do sistema
  
Para mais opções da CLI:
  python main.py --cli --help
        """
    )
    
    # Argumentos principais
    parser.add_argument(
        "--cli",
        action="store_true",
        help="Usar interface de linha de comando"
    )
    
    parser.add_argument(
        "--version",
        action="store_true",
        help="Mostrar versão da aplicação"
    )
    
    parser.add_argument(
        "--system-info",
        action="store_true",
        help="Mostrar informações detalhadas do sistema"
    )
    
    parser.add_argument(
        "--check-deps",
        action="store_true",
        help="Verificar dependências instaladas"
    )
    
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Ativar modo debug (logging detalhado)"
    )
    
    parser.add_argument(
        "--log-file",
        type=str,
        help="Arquivo para salvar logs"
    )
    
    return parser

def main():
    """
    Função principal da aplicação.
    """
    # Criar parser de argumentos
    parser = create_parser()
    
    # Se argumentos CLI foram fornecidos, separar argumentos do main dos argumentos CLI
    if "--cli" in sys.argv:
        cli_index = sys.argv.index("--cli")
        main_args = sys.argv[1:cli_index + 1]
        cli_args = sys.argv[cli_index + 1:]
    else:
        main_args = sys.argv[1:]
        cli_args = []
    
    # Parse dos argumentos principais
    args = parser.parse_args(main_args)
    
    # Configurar logging se debug estiver ativo
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("Modo debug ativado")
    
    # Configurar arquivo de log se especificado
    if args.log_file:
        file_handler = logging.FileHandler(args.log_file)
        file_handler.setFormatter(
            logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        )
        logging.getLogger().addHandler(file_handler)
        logger.info(f"Logs sendo salvos em: {args.log_file}")
    
    # Processar argumentos
    try:
        if args.version:
            show_version()
            return 0
        
        if args.system_info:
            show_system_info()
            return 0
        
        if args.check_deps:
            if check_dependencies():
                print("✅ Todas as dependências estão instaladas")
                return 0
            else:
                return 1
        
        # Verificar dependências antes de continuar
        if not check_dependencies():
            return 1
        
        # Configurar ambiente
        setup_environment()
        
        if args.cli:
            # Executar CLI
            run_cli(cli_args)
        else:
            # Executar GUI (padrão)
            run_gui()
        
        return 0
        
    except KeyboardInterrupt:
        logger.info("Aplicação interrompida pelo usuário")
        print("\n\n👋 Aplicação encerrada pelo usuário")
        return 0
    except Exception as e:
        logger.exception("Erro inesperado na aplicação")
        print(f"\n❌ Erro inesperado: {e}")
        print("\nPara mais informações, execute com --debug")
        return 1

if __name__ == "__main__":
    # Verificar versão do Python
    if sys.version_info < (3, 8):
        print("❌ Erro: Python 3.8 ou superior é necessário")
        print(f"Versão atual: {sys.version}")
        sys.exit(1)
    
    # Executar aplicação
    exit_code = main()
    sys.exit(exit_code)
# -*- coding: utf-8 -*-
"""
Sistema Organizador de Extratos Bancários com IA
Ponto de entrada principal da aplicação
"""

import sys
import os
import argparse
from pathlib import Path

# Adiciona o diretório raiz ao path para imports
sys.path.insert(0, str(Path(__file__).parent))

def setup_environment():
    """Configura o ambiente da aplicação"""
    # Cria diretórios necessários se não existirem
    dirs_to_create = ['logs', 'config', 'temp']
    for dir_name in dirs_to_create:
        Path(dir_name).mkdir(exist_ok=True)

def main():
    """Função principal da aplicação"""
    parser = argparse.ArgumentParser(
        description='Organizador de Extratos Bancários com IA',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        '--input', '-i',
        type=str,
        help='Pasta de origem com os extratos'
    )
    
    parser.add_argument(
        '--output', '-o', 
        type=str,
        help='Pasta de destino para organização'
    )
    
    parser.add_argument(
        '--api-key', '-k',
        type=str,
        help='Chave da API do Google Gemini'
    )
    
    parser.add_argument(
        '--batch-size', '-b',
        type=int,
        default=10,
        help='Número de arquivos a processar por lote (padrão: 10)'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Modo verboso'
    )
    
    parser.add_argument(
        '--gui',
        action='store_true',
        default=True,
        help='Executar interface gráfica (padrão)'
    )
    
    parser.add_argument(
        '--cli',
        action='store_true',
        help='Executar em modo linha de comando'
    )
    
    args = parser.parse_args()
    
    # Configura ambiente
    setup_environment()
    
    try:
        if args.cli:
            # Modo CLI
            from core.cli_processor import CLIProcessor
            processor = CLIProcessor(
                input_path=args.input,
                output_path=args.output,
                api_key=args.api_key,
                batch_size=args.batch_size,
                verbose=args.verbose
            )
            processor.run()
        else:
            # Modo GUI (padrão)
            from gui.main_window import MainWindow
            import tkinter as tk
            
            root = tk.Tk()
            app = MainWindow(root)
            
            # Se argumentos foram fornecidos, pré-preenche a interface
            if args.input:
                app.set_input_path(args.input)
            if args.output:
                app.set_output_path(args.output)
            if args.api_key:
                app.set_api_key(args.api_key)
                
            root.mainloop()
            
    except KeyboardInterrupt:
        print("\n⚠️  Operação cancelada pelo usuário")
        sys.exit(0)
    except Exception as e:
        print(f"❌ Erro fatal: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()