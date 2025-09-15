#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para executar testes do Bank Statement Organizer

Este script fornece uma interface conveniente para executar diferentes
tipos de testes com configurações apropriadas.
"""

import sys
import os
import argparse
import subprocess
from pathlib import Path
from typing import List, Optional

# Adicionar o diretório raiz ao path
ROOT_DIR = Path(__file__).parent
sys.path.insert(0, str(ROOT_DIR))

def run_command(cmd: List[str], cwd: Optional[Path] = None) -> int:
    """Executa comando e retorna código de saída"""
    try:
        print(f"Executando: {' '.join(cmd)}")
        result = subprocess.run(
            cmd,
            cwd=cwd or ROOT_DIR,
            capture_output=False,
            text=True
        )
        return result.returncode
    except Exception as e:
        print(f"Erro ao executar comando: {e}")
        return 1

def install_dependencies() -> int:
    """Instala dependências de teste"""
    print("\n=== Instalando dependências de teste ===")
    
    # Instalar dependências principais
    cmd = [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"]
    if run_command(cmd) != 0:
        return 1
    
    # Instalar dependências de desenvolvimento
    dev_deps = [
        "pytest>=7.0.0",
        "pytest-cov>=4.0.0",
        "pytest-mock>=3.10.0",
        "pytest-timeout>=2.1.0",
        "pytest-xdist>=3.0.0",
        "pytest-html>=3.1.0",
        "coverage>=7.0.0",
        "black>=23.0.0",
        "flake8>=6.0.0",
        "mypy>=1.0.0",
        "bandit>=1.7.0"
    ]
    
    cmd = [sys.executable, "-m", "pip", "install"] + dev_deps
    return run_command(cmd)

def run_unit_tests(verbose: bool = False, coverage: bool = True) -> int:
    """Executa testes unitários"""
    print("\n=== Executando testes unitários ===")
    
    cmd = [sys.executable, "-m", "pytest", "tests/", "-m", "unit"]
    
    if verbose:
        cmd.append("-v")
    
    if coverage:
        cmd.extend([
            "--cov=core",
            "--cov=gui",
            "--cov=cli",
            "--cov=config",
            "--cov=utils",
            "--cov-report=html:htmlcov",
            "--cov-report=term-missing",
            "--cov-fail-under=80"
        ])
    
    return run_command(cmd)

def run_integration_tests(verbose: bool = False) -> int:
    """Executa testes de integração"""
    print("\n=== Executando testes de integração ===")
    
    cmd = [sys.executable, "-m", "pytest", "tests/", "-m", "integration"]
    
    if verbose:
        cmd.append("-v")
    
    cmd.extend(["--timeout=300"])  # 5 minutos timeout para integração
    
    return run_command(cmd)

def run_all_tests(verbose: bool = False, coverage: bool = True, parallel: bool = False) -> int:
    """Executa todos os testes"""
    print("\n=== Executando todos os testes ===")
    
    cmd = [sys.executable, "-m", "pytest", "tests/"]
    
    if verbose:
        cmd.append("-v")
    
    if parallel:
        cmd.extend(["-n", "auto"])  # Execução paralela
    
    if coverage:
        cmd.extend([
            "--cov=core",
            "--cov=gui",
            "--cov=cli",
            "--cov=config",
            "--cov=utils",
            "--cov-report=html:htmlcov",
            "--cov-report=term-missing",
            "--cov-report=xml:coverage.xml",
            "--cov-fail-under=75"
        ])
    
    cmd.extend([
        "--html=reports/test_report.html",
        "--self-contained-html",
        "--timeout=600"  # 10 minutos timeout total
    ])
    
    return run_command(cmd)

def run_performance_tests(verbose: bool = False) -> int:
    """Executa testes de performance"""
    print("\n=== Executando testes de performance ===")
    
    cmd = [sys.executable, "-m", "pytest", "tests/", "-m", "slow"]
    
    if verbose:
        cmd.append("-v")
    
    cmd.extend(["--timeout=1800"])  # 30 minutos timeout para performance
    
    return run_command(cmd)

def run_api_tests(verbose: bool = False) -> int:
    """Executa testes de API (requer chaves válidas)"""
    print("\n=== Executando testes de API ===")
    print("AVISO: Estes testes fazem chamadas reais para a API Gemini")
    print("Certifique-se de ter chaves de API válidas configuradas")
    
    # Verificar se há chaves de API configuradas
    if not os.getenv('GEMINI_API_KEY'):
        print("ERRO: Variável GEMINI_API_KEY não encontrada")
        print("Configure uma chave de API válida antes de executar testes de API")
        return 1
    
    cmd = [sys.executable, "-m", "pytest", "tests/", "-m", "api"]
    
    if verbose:
        cmd.append("-v")
    
    cmd.extend(["--timeout=300"])  # 5 minutos timeout para API
    
    return run_command(cmd)

def run_linting() -> int:
    """Executa verificações de código"""
    print("\n=== Executando verificações de código ===")
    
    # Black - formatação
    print("\nVerificando formatação com Black...")
    cmd = [sys.executable, "-m", "black", "--check", "--diff", "."]
    black_result = run_command(cmd)
    
    # Flake8 - style guide
    print("\nVerificando style guide com Flake8...")
    cmd = [sys.executable, "-m", "flake8", "core/", "gui/", "cli/", "config/", "utils/", "tests/"]
    flake8_result = run_command(cmd)
    
    # MyPy - type checking
    print("\nVerificando tipos com MyPy...")
    cmd = [sys.executable, "-m", "mypy", "core/", "gui/", "cli/", "config/", "utils/"]
    mypy_result = run_command(cmd)
    
    # Bandit - security
    print("\nVerificando segurança com Bandit...")
    cmd = [sys.executable, "-m", "bandit", "-r", "core/", "gui/", "cli/", "config/", "utils/"]
    bandit_result = run_command(cmd)
    
    # Retornar erro se alguma verificação falhou
    if any([black_result, flake8_result, mypy_result, bandit_result]):
        return 1
    
    print("\n✅ Todas as verificações de código passaram!")
    return 0

def format_code() -> int:
    """Formata código automaticamente"""
    print("\n=== Formatando código ===")
    
    cmd = [sys.executable, "-m", "black", "."]
    return run_command(cmd)

def generate_coverage_report() -> int:
    """Gera relatório de cobertura detalhado"""
    print("\n=== Gerando relatório de cobertura ===")
    
    # Executar testes com cobertura
    cmd = [
        sys.executable, "-m", "pytest", "tests/",
        "--cov=core", "--cov=gui", "--cov=cli", "--cov=config", "--cov=utils",
        "--cov-report=html:htmlcov",
        "--cov-report=term-missing",
        "--cov-report=xml:coverage.xml",
        "--cov-report=json:coverage.json"
    ]
    
    result = run_command(cmd)
    
    if result == 0:
        print("\n✅ Relatório de cobertura gerado em htmlcov/index.html")
    
    return result

def setup_test_environment() -> int:
    """Configura ambiente de teste"""
    print("\n=== Configurando ambiente de teste ===")
    
    # Criar diretórios necessários
    dirs_to_create = [
        "reports",
        "htmlcov",
        "test_data",
        "test_output"
    ]
    
    for dir_name in dirs_to_create:
        dir_path = ROOT_DIR / dir_name
        dir_path.mkdir(exist_ok=True)
        print(f"Diretório criado: {dir_path}")
    
    # Instalar dependências
    return install_dependencies()

def clean_test_artifacts() -> int:
    """Remove arquivos gerados pelos testes"""
    print("\n=== Limpando artefatos de teste ===")
    
    import shutil
    
    artifacts_to_remove = [
        "htmlcov",
        "reports",
        "test_output",
        ".coverage",
        "coverage.xml",
        "coverage.json",
        ".pytest_cache",
        "__pycache__"
    ]
    
    for artifact in artifacts_to_remove:
        artifact_path = ROOT_DIR / artifact
        if artifact_path.exists():
            if artifact_path.is_dir():
                shutil.rmtree(artifact_path)
                print(f"Diretório removido: {artifact_path}")
            else:
                artifact_path.unlink()
                print(f"Arquivo removido: {artifact_path}")
    
    # Remover __pycache__ recursivamente
    for pycache in ROOT_DIR.rglob("__pycache__"):
        if pycache.is_dir():
            shutil.rmtree(pycache)
            print(f"Cache removido: {pycache}")
    
    print("\n✅ Limpeza concluída!")
    return 0

def main():
    """Função principal"""
    parser = argparse.ArgumentParser(
        description="Script para executar testes do Bank Statement Organizer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos de uso:
  python run_tests.py --setup              # Configurar ambiente
  python run_tests.py --unit               # Testes unitários
  python run_tests.py --integration        # Testes de integração
  python run_tests.py --all                # Todos os testes
  python run_tests.py --performance        # Testes de performance
  python run_tests.py --api                # Testes de API
  python run_tests.py --lint               # Verificações de código
  python run_tests.py --format             # Formatar código
  python run_tests.py --coverage           # Relatório de cobertura
  python run_tests.py --clean              # Limpar artefatos
        """
    )
    
    # Tipos de teste
    test_group = parser.add_mutually_exclusive_group()
    test_group.add_argument("--setup", action="store_true", help="Configurar ambiente de teste")
    test_group.add_argument("--unit", action="store_true", help="Executar testes unitários")
    test_group.add_argument("--integration", action="store_true", help="Executar testes de integração")
    test_group.add_argument("--all", action="store_true", help="Executar todos os testes")
    test_group.add_argument("--performance", action="store_true", help="Executar testes de performance")
    test_group.add_argument("--api", action="store_true", help="Executar testes de API")
    test_group.add_argument("--lint", action="store_true", help="Executar verificações de código")
    test_group.add_argument("--format", action="store_true", help="Formatar código")
    test_group.add_argument("--coverage", action="store_true", help="Gerar relatório de cobertura")
    test_group.add_argument("--clean", action="store_true", help="Limpar artefatos de teste")
    
    # Opções
    parser.add_argument("-v", "--verbose", action="store_true", help="Saída verbosa")
    parser.add_argument("--no-coverage", action="store_true", help="Desabilitar cobertura")
    parser.add_argument("--parallel", action="store_true", help="Execução paralela")
    
    args = parser.parse_args()
    
    # Se nenhuma opção foi especificada, mostrar ajuda
    if not any([
        args.setup, args.unit, args.integration, args.all,
        args.performance, args.api, args.lint, args.format,
        args.coverage, args.clean
    ]):
        parser.print_help()
        return 0
    
    # Executar ação solicitada
    try:
        if args.setup:
            return setup_test_environment()
        elif args.unit:
            return run_unit_tests(args.verbose, not args.no_coverage)
        elif args.integration:
            return run_integration_tests(args.verbose)
        elif args.all:
            return run_all_tests(args.verbose, not args.no_coverage, args.parallel)
        elif args.performance:
            return run_performance_tests(args.verbose)
        elif args.api:
            return run_api_tests(args.verbose)
        elif args.lint:
            return run_linting()
        elif args.format:
            return format_code()
        elif args.coverage:
            return generate_coverage_report()
        elif args.clean:
            return clean_test_artifacts()
    
    except KeyboardInterrupt:
        print("\n\n❌ Execução interrompida pelo usuário")
        return 1
    except Exception as e:
        print(f"\n\n❌ Erro inesperado: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())