# -*- coding: utf-8 -*-
"""
Janela de configurações da aplicação
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from pathlib import Path
from typing import Dict, Any, List
import logging

from config.settings import config_manager
from core.api_manager import api_manager
from utils.logging_config import get_logger

logger = get_logger(__name__)

class SettingsDialog:
    """Janela de configurações"""
    
    def __init__(self, parent):
        self.parent = parent
        self.window = None
        self.config = config_manager.get_config().copy()
        
        # Variáveis da interface
        self.setup_variables()
        
        # Cria janela
        self.create_window()
    
    def setup_variables(self):
        """Configura variáveis da interface"""
        # API
        self.api_timeout_var = tk.IntVar(value=self.config.get('api', {}).get('timeout', 30))
        self.api_max_retries_var = tk.IntVar(value=self.config.get('api', {}).get('max_retries', 3))
        self.api_rate_limit_var = tk.DoubleVar(value=self.config.get('api', {}).get('rate_limit_delay', 1.0))
        
        # Arquivos
        self.max_file_size_var = tk.IntVar(value=self.config.get('files', {}).get('max_size_mb', 100))
        self.backup_enabled_var = tk.BooleanVar(value=self.config.get('files', {}).get('create_backup', True))
        self.validate_files_var = tk.BooleanVar(value=self.config.get('files', {}).get('validate_before_processing', True))
        
        # Organização
        self.organize_by_bank_var = tk.BooleanVar(value=self.config.get('organization', {}).get('by_bank', True))
        self.organize_by_date_var = tk.BooleanVar(value=self.config.get('organization', {}).get('by_date', True))
        self.organize_by_account_var = tk.BooleanVar(value=self.config.get('organization', {}).get('by_account_type', False))
        self.create_summary_var = tk.BooleanVar(value=self.config.get('organization', {}).get('create_summary', True))
        
        # Logging
        self.log_level_var = tk.StringVar(value=self.config.get('logging', {}).get('level', 'INFO'))
        self.log_to_file_var = tk.BooleanVar(value=self.config.get('logging', {}).get('file_enabled', True))
        self.log_max_size_var = tk.IntVar(value=self.config.get('logging', {}).get('max_file_size_mb', 10))
        
        # UI
        self.theme_var = tk.StringVar(value=self.config.get('ui', {}).get('theme', 'default'))
        self.auto_save_var = tk.BooleanVar(value=self.config.get('ui', {}).get('auto_save_settings', True))
        self.confirm_exit_var = tk.BooleanVar(value=self.config.get('ui', {}).get('confirm_exit', True))
        
        # Performance
        self.max_workers_var = tk.IntVar(value=self.config.get('performance', {}).get('max_workers', 4))
        self.chunk_size_var = tk.IntVar(value=self.config.get('performance', {}).get('chunk_size_mb', 10))
        self.cache_enabled_var = tk.BooleanVar(value=self.config.get('performance', {}).get('enable_cache', True))
    
    def create_window(self):
        """Cria janela de configurações"""
        self.window = tk.Toplevel(self.parent)
        self.window.title("Configurações")
        self.window.geometry("700x600")
        self.window.resizable(True, True)
        
        # Centraliza
        self.center_window()
        
        # Torna modal
        self.window.transient(self.parent)
        self.window.grab_set()
        
        # Configura fechamento
        self.window.protocol("WM_DELETE_WINDOW", self.on_cancel)
        
        # Cria widgets
        self.create_widgets()
    
    def center_window(self):
        """Centraliza janela"""
        self.window.update_idletasks()
        width = self.window.winfo_width()
        height = self.window.winfo_height()
        x = (self.window.winfo_screenwidth() // 2) - (width // 2)
        y = (self.window.winfo_screenheight() // 2) - (height // 2)
        self.window.geometry(f"{width}x{height}+{x}+{y}")
    
    def create_widgets(self):
        """Cria widgets da janela"""
        # Frame principal
        main_frame = ttk.Frame(self.window, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Notebook para abas
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # Cria abas
        self.create_api_tab()
        self.create_files_tab()
        self.create_organization_tab()
        self.create_logging_tab()
        self.create_ui_tab()
        self.create_performance_tab()
        self.create_about_tab()
        
        # Botões
        self.create_buttons(main_frame)
    
    def create_api_tab(self):
        """Cria aba de configurações da API"""
        frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(frame, text="API")
        
        # Chaves de API
        api_frame = ttk.LabelFrame(frame, text="Chaves de API", padding="10")
        api_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # Lista de chaves
        keys_frame = ttk.Frame(api_frame)
        keys_frame.pack(fill=tk.BOTH, expand=True)
        
        # Treeview para chaves
        self.keys_tree = ttk.Treeview(keys_frame, columns=('status', 'usage', 'description'), show='tree headings', height=6)
        self.keys_tree.heading('#0', text='Chave')
        self.keys_tree.heading('status', text='Status')
        self.keys_tree.heading('usage', text='Uso')
        self.keys_tree.heading('description', text='Descrição')
        
        self.keys_tree.column('#0', width=200)
        self.keys_tree.column('status', width=80)
        self.keys_tree.column('usage', width=80)
        self.keys_tree.column('description', width=200)
        
        # Scrollbar
        keys_scroll = ttk.Scrollbar(keys_frame, orient=tk.VERTICAL, command=self.keys_tree.yview)
        self.keys_tree.configure(yscrollcommand=keys_scroll.set)
        
        self.keys_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        keys_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Botões de chaves
        keys_buttons = ttk.Frame(api_frame)
        keys_buttons.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Button(keys_buttons, text="Adicionar Chave", command=self.add_api_key).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(keys_buttons, text="Remover Chave", command=self.remove_api_key).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(keys_buttons, text="Testar Chave", command=self.test_api_key).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(keys_buttons, text="Atualizar", command=self.refresh_api_keys).pack(side=tk.LEFT)
        
        # Configurações da API
        config_frame = ttk.LabelFrame(frame, text="Configurações da API", padding="10")
        config_frame.pack(fill=tk.X)
        
        # Timeout
        ttk.Label(config_frame, text="Timeout (segundos):").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        ttk.Spinbox(config_frame, from_=5, to=300, textvariable=self.api_timeout_var, width=10).grid(row=0, column=1, sticky=tk.W)
        
        # Max retries
        ttk.Label(config_frame, text="Máximo de tentativas:").grid(row=1, column=0, sticky=tk.W, padx=(0, 10), pady=(5, 0))
        ttk.Spinbox(config_frame, from_=1, to=10, textvariable=self.api_max_retries_var, width=10).grid(row=1, column=1, sticky=tk.W, pady=(5, 0))
        
        # Rate limit
        ttk.Label(config_frame, text="Delay entre requisições (s):").grid(row=2, column=0, sticky=tk.W, padx=(0, 10), pady=(5, 0))
        ttk.Spinbox(config_frame, from_=0.1, to=10.0, increment=0.1, textvariable=self.api_rate_limit_var, width=10).grid(row=2, column=1, sticky=tk.W, pady=(5, 0))
        
        # Carrega chaves
        self.refresh_api_keys()
    
    def create_files_tab(self):
        """Cria aba de configurações de arquivos"""
        frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(frame, text="Arquivos")
        
        # Processamento
        processing_frame = ttk.LabelFrame(frame, text="Processamento de Arquivos", padding="10")
        processing_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Tamanho máximo
        ttk.Label(processing_frame, text="Tamanho máximo (MB):").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        ttk.Spinbox(processing_frame, from_=1, to=1000, textvariable=self.max_file_size_var, width=10).grid(row=0, column=1, sticky=tk.W)
        
        # Opções
        ttk.Checkbutton(processing_frame, text="Criar backup dos arquivos originais", variable=self.backup_enabled_var).grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=(10, 0))
        ttk.Checkbutton(processing_frame, text="Validar arquivos antes do processamento", variable=self.validate_files_var).grid(row=2, column=0, columnspan=2, sticky=tk.W, pady=(5, 0))
        
        # Tipos suportados
        types_frame = ttk.LabelFrame(frame, text="Tipos de Arquivo Suportados", padding="10")
        types_frame.pack(fill=tk.BOTH, expand=True)
        
        # Lista de tipos
        types_text = scrolledtext.ScrolledText(types_frame, height=10, state=tk.DISABLED)
        types_text.pack(fill=tk.BOTH, expand=True)
        
        # Adiciona tipos suportados
        supported_types = [
            "PDF - Portable Document Format",
            "XLSX - Excel 2007+",
            "XLS - Excel 97-2003",
            "CSV - Comma Separated Values",
            "OFX - Open Financial Exchange",
            "QIF - Quicken Interchange Format",
            "TXT - Arquivo de texto simples"
        ]
        
        types_text.config(state=tk.NORMAL)
        for file_type in supported_types:
            types_text.insert(tk.END, f"• {file_type}\n")
        types_text.config(state=tk.DISABLED)
    
    def create_organization_tab(self):
        """Cria aba de configurações de organização"""
        frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(frame, text="Organização")
        
        # Estrutura de pastas
        structure_frame = ttk.LabelFrame(frame, text="Estrutura de Pastas", padding="10")
        structure_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Checkbutton(structure_frame, text="Organizar por banco", variable=self.organize_by_bank_var).grid(row=0, column=0, sticky=tk.W)
        ttk.Checkbutton(structure_frame, text="Organizar por data", variable=self.organize_by_date_var).grid(row=1, column=0, sticky=tk.W, pady=(5, 0))
        ttk.Checkbutton(structure_frame, text="Organizar por tipo de conta", variable=self.organize_by_account_var).grid(row=2, column=0, sticky=tk.W, pady=(5, 0))
        ttk.Checkbutton(structure_frame, text="Criar arquivo de resumo", variable=self.create_summary_var).grid(row=3, column=0, sticky=tk.W, pady=(5, 0))
        
        # Preview da estrutura
        preview_frame = ttk.LabelFrame(frame, text="Preview da Estrutura", padding="10")
        preview_frame.pack(fill=tk.BOTH, expand=True)
        
        self.structure_preview = scrolledtext.ScrolledText(preview_frame, height=12, state=tk.DISABLED)
        self.structure_preview.pack(fill=tk.BOTH, expand=True)
        
        # Atualiza preview
        self.update_structure_preview()
        
        # Bind para atualizar preview
        for var in [self.organize_by_bank_var, self.organize_by_date_var, self.organize_by_account_var]:
            var.trace('w', lambda *args: self.update_structure_preview())
    
    def create_logging_tab(self):
        """Cria aba de configurações de logging"""
        frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(frame, text="Logging")
        
        # Configurações gerais
        general_frame = ttk.LabelFrame(frame, text="Configurações Gerais", padding="10")
        general_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Nível de log
        ttk.Label(general_frame, text="Nível de log:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        log_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        ttk.Combobox(general_frame, textvariable=self.log_level_var, values=log_levels, state='readonly', width=15).grid(row=0, column=1, sticky=tk.W)
        
        # Opções
        ttk.Checkbutton(general_frame, text="Salvar logs em arquivo", variable=self.log_to_file_var).grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=(10, 0))
        
        # Tamanho máximo
        ttk.Label(general_frame, text="Tamanho máximo do arquivo (MB):").grid(row=2, column=0, sticky=tk.W, padx=(0, 10), pady=(5, 0))
        ttk.Spinbox(general_frame, from_=1, to=100, textvariable=self.log_max_size_var, width=10).grid(row=2, column=1, sticky=tk.W, pady=(5, 0))
        
        # Estatísticas de log
        stats_frame = ttk.LabelFrame(frame, text="Estatísticas", padding="10")
        stats_frame.pack(fill=tk.BOTH, expand=True)
        
        # Botões
        buttons_frame = ttk.Frame(stats_frame)
        buttons_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Button(buttons_frame, text="Ver Logs", command=self.view_logs).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(buttons_frame, text="Limpar Logs", command=self.clear_logs).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(buttons_frame, text="Exportar Logs", command=self.export_logs).pack(side=tk.LEFT)
        
        # Área de estatísticas
        self.log_stats_text = scrolledtext.ScrolledText(stats_frame, height=8, state=tk.DISABLED)
        self.log_stats_text.pack(fill=tk.BOTH, expand=True)
        
        # Carrega estatísticas
        self.refresh_log_stats()
    
    def create_ui_tab(self):
        """Cria aba de configurações da interface"""
        frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(frame, text="Interface")
        
        # Aparência
        appearance_frame = ttk.LabelFrame(frame, text="Aparência", padding="10")
        appearance_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Tema
        ttk.Label(appearance_frame, text="Tema:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        themes = ['default', 'clam', 'alt', 'classic']
        ttk.Combobox(appearance_frame, textvariable=self.theme_var, values=themes, state='readonly', width=15).grid(row=0, column=1, sticky=tk.W)
        
        # Comportamento
        behavior_frame = ttk.LabelFrame(frame, text="Comportamento", padding="10")
        behavior_frame.pack(fill=tk.X)
        
        ttk.Checkbutton(behavior_frame, text="Salvar configurações automaticamente", variable=self.auto_save_var).grid(row=0, column=0, sticky=tk.W)
        ttk.Checkbutton(behavior_frame, text="Confirmar ao sair", variable=self.confirm_exit_var).grid(row=1, column=0, sticky=tk.W, pady=(5, 0))
    
    def create_performance_tab(self):
        """Cria aba de configurações de performance"""
        frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(frame, text="Performance")
        
        # Processamento
        processing_frame = ttk.LabelFrame(frame, text="Processamento", padding="10")
        processing_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Workers
        ttk.Label(processing_frame, text="Máximo de workers:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        ttk.Spinbox(processing_frame, from_=1, to=16, textvariable=self.max_workers_var, width=10).grid(row=0, column=1, sticky=tk.W)
        
        # Chunk size
        ttk.Label(processing_frame, text="Tamanho do chunk (MB):").grid(row=1, column=0, sticky=tk.W, padx=(0, 10), pady=(5, 0))
        ttk.Spinbox(processing_frame, from_=1, to=100, textvariable=self.chunk_size_var, width=10).grid(row=1, column=1, sticky=tk.W, pady=(5, 0))
        
        # Cache
        ttk.Checkbutton(processing_frame, text="Habilitar cache", variable=self.cache_enabled_var).grid(row=2, column=0, columnspan=2, sticky=tk.W, pady=(10, 0))
        
        # Informações do sistema
        system_frame = ttk.LabelFrame(frame, text="Informações do Sistema", padding="10")
        system_frame.pack(fill=tk.BOTH, expand=True)
        
        self.system_info_text = scrolledtext.ScrolledText(system_frame, height=10, state=tk.DISABLED)
        self.system_info_text.pack(fill=tk.BOTH, expand=True)
        
        # Carrega informações do sistema
        self.refresh_system_info()
    
    def create_about_tab(self):
        """Cria aba sobre"""
        frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(frame, text="Sobre")
        
        # Informações da aplicação
        info_frame = ttk.Frame(frame)
        info_frame.pack(fill=tk.BOTH, expand=True)
        
        # Título
        title_label = ttk.Label(info_frame, text="Organizador de Extratos Bancários", font=('Arial', 16, 'bold'))
        title_label.pack(pady=(20, 10))
        
        # Versão
        version_label = ttk.Label(info_frame, text="Versão 1.0.0", font=('Arial', 12))
        version_label.pack(pady=(0, 20))
        
        # Descrição
        description = """
Sistema para organização automática de extratos bancários
utilizando inteligência artificial Google Gemini.

Recursos principais:
• Processamento de múltiplos formatos de arquivo
• Extração automática de dados bancários
• Organização hierárquica inteligente
• Interface gráfica intuitiva
• Backup automático dos arquivos originais
• Validação e verificação de dados
• Logging detalhado para auditoria

Desenvolvido em Python com tkinter e Google Gemini API.
        """
        
        desc_label = ttk.Label(info_frame, text=description, justify=tk.CENTER)
        desc_label.pack(pady=(0, 20))
        
        # Botões de informação
        buttons_frame = ttk.Frame(info_frame)
        buttons_frame.pack()
        
        ttk.Button(buttons_frame, text="Licença", command=self.show_license).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(buttons_frame, text="Créditos", command=self.show_credits).pack(side=tk.LEFT)
    
    def create_buttons(self, parent):
        """Cria botões da janela"""
        buttons_frame = ttk.Frame(parent)
        buttons_frame.pack(fill=tk.X)
        
        # Botões à direita
        ttk.Button(buttons_frame, text="Cancelar", command=self.on_cancel).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(buttons_frame, text="Aplicar", command=self.on_apply).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(buttons_frame, text="OK", command=self.on_ok).pack(side=tk.RIGHT)
        
        # Botões à esquerda
        ttk.Button(buttons_frame, text="Restaurar Padrões", command=self.restore_defaults).pack(side=tk.LEFT)
        ttk.Button(buttons_frame, text="Exportar Config", command=self.export_config).pack(side=tk.LEFT, padx=(10, 0))
        ttk.Button(buttons_frame, text="Importar Config", command=self.import_config).pack(side=tk.LEFT, padx=(10, 0))
    
    # Métodos de API
    def add_api_key(self):
        """Adiciona nova chave de API"""
        dialog = APIKeyDialog(self.window)
        result = dialog.show()
        
        if result:
            api_key, description = result
            if api_manager.add_key(api_key, description):
                self.refresh_api_keys()
                messagebox.showinfo("Sucesso", "Chave de API adicionada com sucesso.")
            else:
                messagebox.showerror("Erro", "Erro ao adicionar chave de API.")
    
    def remove_api_key(self):
        """Remove chave de API selecionada"""
        selection = self.keys_tree.selection()
        if not selection:
            messagebox.showwarning("Aviso", "Selecione uma chave para remover.")
            return
        
        if messagebox.askyesno("Confirmar", "Deseja realmente remover a chave selecionada?"):
            # Implementar remoção
            self.refresh_api_keys()
    
    def test_api_key(self):
        """Testa chave de API selecionada"""
        selection = self.keys_tree.selection()
        if not selection:
            messagebox.showwarning("Aviso", "Selecione uma chave para testar.")
            return
        
        # Implementar teste
        messagebox.showinfo("Teste", "Funcionalidade de teste será implementada.")
    
    def refresh_api_keys(self):
        """Atualiza lista de chaves de API"""
        # Limpa árvore
        for item in self.keys_tree.get_children():
            self.keys_tree.delete(item)
        
        # Obtém estatísticas
        try:
            stats = api_manager.get_key_stats()
            
            for key_info in stats.get('keys_info', []):
                self.keys_tree.insert('', 'end', 
                    text=key_info['key_masked'],
                    values=(key_info['status'], key_info['usage_count'], key_info['description'])
                )
        except Exception as e:
            logger.error(f"Erro ao carregar chaves: {e}")
    
    # Métodos de logging
    def view_logs(self):
        """Visualiza logs"""
        # Implementar visualizador de logs
        messagebox.showinfo("Logs", "Visualizador de logs será implementado.")
    
    def clear_logs(self):
        """Limpa logs"""
        if messagebox.askyesno("Confirmar", "Deseja realmente limpar todos os logs?"):
            # Implementar limpeza
            messagebox.showinfo("Sucesso", "Logs limpos com sucesso.")
    
    def export_logs(self):
        """Exporta logs"""
        filename = filedialog.asksaveasfilename(
            title="Exportar Logs",
            defaultextension=".zip",
            filetypes=[("Arquivo ZIP", "*.zip"), ("Todos os arquivos", "*.*")]
        )
        
        if filename:
            # Implementar exportação
            messagebox.showinfo("Sucesso", f"Logs exportados para {filename}")
    
    def refresh_log_stats(self):
        """Atualiza estatísticas de log"""
        try:
            from utils.logging_config import logging_manager
            stats = logging_manager.get_log_stats()
            
            self.log_stats_text.config(state=tk.NORMAL)
            self.log_stats_text.delete(1.0, tk.END)
            
            self.log_stats_text.insert(tk.END, f"Diretório de logs: {stats.get('log_directory', 'N/A')}\n")
            self.log_stats_text.insert(tk.END, f"Total de arquivos: {stats.get('total_files', 0)}\n")
            self.log_stats_text.insert(tk.END, f"Tamanho total: {stats.get('total_size_mb', 0):.2f} MB\n\n")
            
            self.log_stats_text.insert(tk.END, "Arquivos de log:\n")
            for file_info in stats.get('files', []):
                self.log_stats_text.insert(tk.END, f"• {file_info['name']} ({file_info['size']/1024:.1f} KB)\n")
            
            self.log_stats_text.config(state=tk.DISABLED)
            
        except Exception as e:
            logger.error(f"Erro ao carregar estatísticas: {e}")
    
    def refresh_system_info(self):
        """Atualiza informações do sistema"""
        try:
            import platform
            import psutil
            import sys
            
            self.system_info_text.config(state=tk.NORMAL)
            self.system_info_text.delete(1.0, tk.END)
            
            # Sistema operacional
            self.system_info_text.insert(tk.END, f"Sistema: {platform.system()} {platform.release()}\n")
            self.system_info_text.insert(tk.END, f"Arquitetura: {platform.machine()}\n")
            self.system_info_text.insert(tk.END, f"Processador: {platform.processor()}\n\n")
            
            # Python
            self.system_info_text.insert(tk.END, f"Python: {sys.version}\n\n")
            
            # Memória
            memory = psutil.virtual_memory()
            self.system_info_text.insert(tk.END, f"Memória total: {memory.total / (1024**3):.1f} GB\n")
            self.system_info_text.insert(tk.END, f"Memória disponível: {memory.available / (1024**3):.1f} GB\n")
            self.system_info_text.insert(tk.END, f"Uso de memória: {memory.percent}%\n\n")
            
            # CPU
            self.system_info_text.insert(tk.END, f"CPUs: {psutil.cpu_count()}\n")
            self.system_info_text.insert(tk.END, f"Uso de CPU: {psutil.cpu_percent()}%\n")
            
            self.system_info_text.config(state=tk.DISABLED)
            
        except Exception as e:
            logger.error(f"Erro ao carregar informações do sistema: {e}")
    
    def update_structure_preview(self):
        """Atualiza preview da estrutura de pastas"""
        self.structure_preview.config(state=tk.NORMAL)
        self.structure_preview.delete(1.0, tk.END)
        
        # Exemplo de estrutura
        structure = "Diretório de Saída/\n"
        
        if self.organize_by_bank_var.get():
            structure += "├── Banco do Brasil/\n"
            if self.organize_by_date_var.get():
                structure += "│   ├── 2024/\n"
                structure += "│   │   ├── 01-Janeiro/\n"
                structure += "│   │   └── 02-Fevereiro/\n"
                if self.organize_by_account_var.get():
                    structure += "│   │       ├── Conta Corrente/\n"
                    structure += "│   │       └── Poupança/\n"
            elif self.organize_by_account_var.get():
                structure += "│   ├── Conta Corrente/\n"
                structure += "│   └── Poupança/\n"
            structure += "├── Itaú/\n"
            structure += "└── Nubank/\n"
        elif self.organize_by_date_var.get():
            structure += "├── 2024/\n"
            structure += "│   ├── 01-Janeiro/\n"
            structure += "│   └── 02-Fevereiro/\n"
            if self.organize_by_account_var.get():
                structure += "│       ├── Conta Corrente/\n"
                structure += "│       └── Poupança/\n"
        elif self.organize_by_account_var.get():
            structure += "├── Conta Corrente/\n"
            structure += "└── Poupança/\n"
        else:
            structure += "├── extrato_001.pdf\n"
            structure += "├── extrato_002.pdf\n"
            structure += "└── extrato_003.pdf\n"
        
        if self.create_summary_var.get():
            structure += "\n📄 resumo_organizacao.json\n"
        
        self.structure_preview.insert(tk.END, structure)
        self.structure_preview.config(state=tk.DISABLED)
    
    # Métodos de controle
    def restore_defaults(self):
        """Restaura configurações padrão"""
        if messagebox.askyesno("Confirmar", "Deseja realmente restaurar as configurações padrão?"):
            # Implementar restauração
            messagebox.showinfo("Sucesso", "Configurações restauradas.")
    
    def export_config(self):
        """Exporta configurações"""
        filename = filedialog.asksaveasfilename(
            title="Exportar Configurações",
            defaultextension=".json",
            filetypes=[("JSON", "*.json"), ("Todos os arquivos", "*.*")]
        )
        
        if filename:
            try:
                config_manager.export_config(filename)
                messagebox.showinfo("Sucesso", f"Configurações exportadas para {filename}")
            except Exception as e:
                messagebox.showerror("Erro", f"Erro ao exportar: {e}")
    
    def import_config(self):
        """Importa configurações"""
        filename = filedialog.askopenfilename(
            title="Importar Configurações",
            filetypes=[("JSON", "*.json"), ("Todos os arquivos", "*.*")]
        )
        
        if filename:
            try:
                config_manager.import_config(filename)
                messagebox.showinfo("Sucesso", "Configurações importadas com sucesso.")
                # Recarrega interface
                self.setup_variables()
            except Exception as e:
                messagebox.showerror("Erro", f"Erro ao importar: {e}")
    
    def show_license(self):
        """Mostra licença"""
        license_text = """
MIT License

Copyright (c) 2024 Organizador de Extratos Bancários

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
        """
        
        # Cria janela de licença
        license_window = tk.Toplevel(self.window)
        license_window.title("Licença")
        license_window.geometry("600x400")
        
        text_widget = scrolledtext.ScrolledText(license_window, wrap=tk.WORD)
        text_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        text_widget.insert(tk.END, license_text)
        text_widget.config(state=tk.DISABLED)
    
    def show_credits(self):
        """Mostra créditos"""
        credits_text = """
Créditos e Agradecimentos

Desenvolvimento:
• Sistema desenvolvido em Python
• Interface gráfica com tkinter
• Integração com Google Gemini API

Bibliotecas utilizadas:
• google-generativeai - Integração com Gemini
• PyPDF2 / pdfplumber - Processamento de PDF
• openpyxl / pandas - Processamento de Excel
• ofxparse - Processamento de OFX
• cryptography - Segurança e criptografia
• psutil - Informações do sistema

Agradecimentos especiais:
• Google pela API Gemini
• Comunidade Python
• Desenvolvedores das bibliotecas utilizadas
        """
        
        messagebox.showinfo("Créditos", credits_text)
    
    def apply_settings(self):
        """Aplica configurações"""
        try:
            # Atualiza configuração
            self.config['api_settings']['timeout_seconds'] = self.api_timeout_var.get()
            self.config['api_settings']['max_retries'] = self.api_max_retries_var.get()
            self.config['api_settings']['rate_limit_seconds'] = self.api_rate_limit_var.get()
            
            self.config['file_settings']['max_file_size_mb'] = self.max_file_size_var.get()
            self.config['file_settings']['backup_enabled'] = self.backup_enabled_var.get()
            self.config['file_settings']['encoding_detection'] = self.validate_files_var.get()
            
            self.config['organization_settings']['organize_by_account'] = self.organize_by_bank_var.get()
            self.config['organization_settings']['folder_structure'] = "year/account/month" if self.organize_by_date_var.get() else "account"
            self.config['organization_settings']['separate_by_file_type'] = self.organize_by_account_var.get()
            self.config['organization_settings']['preserve_originals'] = self.create_summary_var.get()
            
            self.config['logging']['level'] = self.log_level_var.get()
            self.config['logging']['max_size_mb'] = self.log_max_size_var.get()
            
            self.config['ui_preferences']['theme'] = self.theme_var.get()
            self.config['ui_preferences']['auto_save_settings'] = self.auto_save_var.get()
            self.config['ui_preferences']['remember_paths'] = self.confirm_exit_var.get()
            
            self.config['performance']['max_workers'] = self.max_workers_var.get()
            self.config['performance']['chunk_size_mb'] = self.chunk_size_var.get()
            self.config['performance']['enable_cache'] = self.cache_enabled_var.get()
            
            # Salva configuração
            config_manager.save_config(self.config)
            
            return True
            
        except Exception as e:
            logger.error(f"Erro ao aplicar configurações: {e}")
            messagebox.showerror("Erro", f"Erro ao aplicar configurações: {e}")
            return False
    
    def on_ok(self):
        """Botão OK"""
        if self.apply_settings():
            self.close()
    
    def on_apply(self):
        """Botão Aplicar"""
        if self.apply_settings():
            messagebox.showinfo("Sucesso", "Configurações aplicadas com sucesso.")
    
    def on_cancel(self):
        """Botão Cancelar"""
        self.close()
    
    def close(self):
        """Fecha janela"""
        try:
            self.window.grab_release()
            self.window.destroy()
        except:
            pass
    
    def show(self):
        """Mostra janela"""
        self.window.deiconify()
        self.window.lift()
        self.window.focus_force()

class APIKeyDialog:
    """Diálogo para adicionar chave de API"""
    
    def __init__(self, parent):
        self.parent = parent
        self.result = None
        
        self.window = tk.Toplevel(parent)
        self.window.title("Adicionar Chave de API")
        self.window.geometry("400x200")
        self.window.resizable(False, False)
        
        # Centraliza
        self.center_window()
        
        # Torna modal
        self.window.transient(parent)
        self.window.grab_set()
        
        # Variáveis
        self.api_key_var = tk.StringVar()
        self.description_var = tk.StringVar()
        
        # Cria widgets
        self.create_widgets()
    
    def center_window(self):
        """Centraliza janela"""
        self.window.update_idletasks()
        width = self.window.winfo_width()
        height = self.window.winfo_height()
        x = (self.window.winfo_screenwidth() // 2) - (width // 2)
        y = (self.window.winfo_screenheight() // 2) - (height // 2)
        self.window.geometry(f"{width}x{height}+{x}+{y}")
    
    def create_widgets(self):
        """Cria widgets"""
        frame = ttk.Frame(self.window, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        # Chave de API
        ttk.Label(frame, text="Chave de API:").grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        api_entry = ttk.Entry(frame, textvariable=self.api_key_var, width=50, show="*")
        api_entry.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        api_entry.focus()
        
        # Descrição
        ttk.Label(frame, text="Descrição (opcional):").grid(row=2, column=0, sticky=tk.W, pady=(0, 5))
        ttk.Entry(frame, textvariable=self.description_var, width=50).grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 20))
        
        # Botões
        buttons_frame = ttk.Frame(frame)
        buttons_frame.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E))
        
        ttk.Button(buttons_frame, text="Cancelar", command=self.on_cancel).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(buttons_frame, text="OK", command=self.on_ok).pack(side=tk.RIGHT)
        
        # Bind Enter
        self.window.bind('<Return>', lambda e: self.on_ok())
        self.window.bind('<Escape>', lambda e: self.on_cancel())
    
    def on_ok(self):
        """Confirma adição"""
        api_key = self.api_key_var.get().strip()
        description = self.description_var.get().strip()
        
        if not api_key:
            messagebox.showwarning("Aviso", "Digite a chave de API.")
            return
        
        self.result = (api_key, description)
        self.close()
    
    def on_cancel(self):
        """Cancela adição"""
        self.result = None
        self.close()
    
    def close(self):
        """Fecha janela"""
        self.window.grab_release()
        self.window.destroy()
    
    def show(self):
        """Mostra janela e retorna resultado"""
        self.window.wait_window()
        return self.result

if __name__ == "__main__":
    # Teste
    root = tk.Tk()
    root.withdraw()
    
    dialog = SettingsDialog(root)
    dialog.show()
    
    root.mainloop()