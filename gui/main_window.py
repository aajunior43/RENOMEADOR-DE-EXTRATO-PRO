# -*- coding: utf-8 -*-
"""
Janela principal da interface gráfica
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import queue
from pathlib import Path
from typing import List, Optional, Dict, Any
import logging
from datetime import datetime

class ToolTip:
    """Classe para criar tooltips explicativos"""
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tooltip_window = None
        self.widget.bind("<Enter>", self.on_enter)
        self.widget.bind("<Leave>", self.on_leave)
    
    def on_enter(self, event=None):
        """Mostra tooltip ao passar o mouse"""
        if self.tooltip_window or not self.text:
            return
        
        x, y, _, _ = self.widget.bbox("insert") if hasattr(self.widget, 'bbox') else (0, 0, 0, 0)
        x += self.widget.winfo_rootx() + 25
        y += self.widget.winfo_rooty() + 25
        
        self.tooltip_window = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        
        label = tk.Label(tw, text=self.text, justify='left',
                        background="#ffffe0", relief='solid', borderwidth=1,
                        font=("Arial", "9", "normal"), wraplength=300)
        label.pack(ipadx=5, ipady=3)
    
    def on_leave(self, event=None):
        """Esconde tooltip ao sair com o mouse"""
        if self.tooltip_window:
            self.tooltip_window.destroy()
            self.tooltip_window = None

from config.settings import config_manager
from core.file_processor import FileProcessor
from core.gemini_client import GeminiClient
from core.file_organizer import FileOrganizer
from core.auto_verifier import AutoVerifier
from core.data_models import ProcessingResult, BatchProcessingStats
from exceptions import BankStatementOrganizerError
from utils.logging_config import get_logger
from gui.progress_dialog import ProgressDialog
from gui.settings_dialog import SettingsDialog
from gui.results_dialog import ResultsDialog

logger = get_logger(__name__)

class MainWindow:
    """Janela principal da aplicação"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.setup_window()
        self.setup_variables()
        self.setup_widgets()
        self.setup_menu()
        self.setup_bindings()
        
        # Componentes do sistema
        self.file_processor = FileProcessor()
        self.gemini_client = GeminiClient()
        self.file_organizer = None  # Será inicializado quando necessário
        self.auto_verifier = AutoVerifier(self.gemini_client)
        
        # Estado da aplicação
        self.selected_files = []
        self.processing_thread = None
        self.progress_dialog = None
        self.results_queue = queue.Queue()
        
        logger.info("Interface gráfica inicializada")
    
    def setup_window(self):
        """Configura janela principal"""
        self.root.title("Organizador de Extratos Bancários v1.0")
        self.root.geometry("900x700")
        self.root.minsize(800, 600)
        
        # Ícone (se disponível)
        try:
            # self.root.iconbitmap('icon.ico')
            pass
        except:
            pass
        
        # Centraliza janela
        self.center_window()
        
        # Configura estilo
        self.setup_style()
    
    def center_window(self):
        """Centraliza janela na tela"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")
    
    def setup_style(self):
        """Configura estilo da interface"""
        style = ttk.Style()
        
        # Tenta usar tema moderno
        try:
            style.theme_use('clam')
        except:
            pass
        
        # Configurações de cores
        style.configure('Title.TLabel', font=('Arial', 12, 'bold'))
        style.configure('Subtitle.TLabel', font=('Arial', 10))
        style.configure('Success.TLabel', foreground='green')
        style.configure('Error.TLabel', foreground='red')
        style.configure('Warning.TLabel', foreground='orange')
    
    def setup_variables(self):
        """Configura variáveis da interface"""
        self.input_dir_var = tk.StringVar()
        self.output_dir_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Pronto")
        self.progress_var = tk.DoubleVar()
        self.file_count_var = tk.StringVar(value="0 arquivos selecionados")
        
        # Carrega configurações
        config_manager.load_config()
        self.input_dir_var.set(config_manager.get('ui_preferences.last_input_dir', ''))
        self.output_dir_var.set(config_manager.get('ui_preferences.last_output_dir', ''))
    
    def setup_widgets(self):
        """Configura widgets da interface"""
        # Frame principal
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configura grid
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Título
        title_label = ttk.Label(main_frame, text="Organizador de Extratos Bancários", style='Title.TLabel')
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Seção de seleção de arquivos
        self.setup_file_selection(main_frame, row=1)
        
        # Seção de configuração de diretórios
        self.setup_directory_config(main_frame, row=2)
        
        # Seção de opções
        self.setup_options(main_frame, row=3)
        
        # Seção de controles
        self.setup_controls(main_frame, row=4)
        
        # Seção de progresso
        self.setup_progress(main_frame, row=5)
        
        # Seção de log
        self.setup_log(main_frame, row=6)
        
        # Barra de status
        self.setup_status_bar(main_frame, row=7)
    
    def setup_file_selection(self, parent, row):
        """Configura seção de pasta de entrada"""
        # Frame
        frame = ttk.LabelFrame(parent, text="Pasta de Entrada", padding="10")
        frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        frame.columnconfigure(1, weight=1)
        
        # Pasta de entrada
        ttk.Label(frame, text="Pasta com Extratos:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        
        input_entry = ttk.Entry(frame, textvariable=self.input_dir_var)
        input_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 10))
        input_entry.bind('<FocusOut>', self.on_input_dir_change)
        input_entry.bind('<Return>', self.on_input_dir_change)
        ToolTip(input_entry, "Caminho da pasta contendo os arquivos de extratos bancários para processamento")
        
        browse_input_btn = ttk.Button(frame, text="📁 Procurar", command=self.select_input_folder)
        browse_input_btn.grid(row=0, column=2)
        ToolTip(browse_input_btn, "Abre o explorador para selecionar a pasta contendo os extratos bancários")
        
        # Lista de arquivos detectados
        list_frame = ttk.Frame(frame)
        list_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(10, 0))
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)
        
        # Treeview para arquivos detectados
        self.files_tree = ttk.Treeview(list_frame, columns=('size', 'type'), show='tree headings', height=6)
        self.files_tree.heading('#0', text='Arquivos Detectados')
        self.files_tree.heading('size', text='Tamanho')
        self.files_tree.heading('type', text='Tipo')
        
        self.files_tree.column('#0', width=400)
        self.files_tree.column('size', width=100)
        self.files_tree.column('type', width=100)
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.files_tree.yview)
        h_scrollbar = ttk.Scrollbar(list_frame, orient=tk.HORIZONTAL, command=self.files_tree.xview)
        self.files_tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        self.files_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        v_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        h_scrollbar.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        # Contador de arquivos
        ttk.Label(frame, textvariable=self.file_count_var).grid(row=2, column=0, columnspan=3, pady=(5, 0))
    
    def setup_directory_config(self, parent, row):
        """Configura seção de diretórios"""
        frame = ttk.LabelFrame(parent, text="Configuração de Diretórios", padding="10")
        frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        frame.columnconfigure(1, weight=1)
        
        # Diretório de saída
        ttk.Label(frame, text="Diretório de Saída:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        
        output_entry = ttk.Entry(frame, textvariable=self.output_dir_var)
        output_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 10))
        ToolTip(output_entry, "Caminho onde os arquivos organizados serão salvos. Deixe vazio para usar o diretório padrão")
        
        browse_btn = ttk.Button(frame, text="📁 Procurar", command=self.select_output_dir)
        browse_btn.grid(row=0, column=2)
        ToolTip(browse_btn, "Abre o explorador para selecionar o diretório onde os arquivos organizados serão salvos")
    
    def setup_options(self, parent, row):
        """Configura seção de opções"""
        frame = ttk.LabelFrame(parent, text="Opções", padding="10")
        frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Variáveis de opções
        self.create_backup_var = tk.BooleanVar(value=True)
        self.organize_by_bank_var = tk.BooleanVar(value=True)
        self.organize_by_date_var = tk.BooleanVar(value=True)
        self.validate_data_var = tk.BooleanVar(value=True)
        
        # Checkboxes com tooltips explicativos
        backup_cb = ttk.Checkbutton(frame, text="💾 Criar backup dos arquivos originais", variable=self.create_backup_var)
        backup_cb.grid(row=0, column=0, sticky=tk.W)
        ToolTip(backup_cb, "Preserva uma cópia dos arquivos originais antes do processamento para segurança")
        
        bank_cb = ttk.Checkbutton(frame, text="🏦 Organizar por banco", variable=self.organize_by_bank_var)
        bank_cb.grid(row=1, column=0, sticky=tk.W)
        ToolTip(bank_cb, "Cria pastas separadas para cada banco identificado nos extratos")
        
        date_cb = ttk.Checkbutton(frame, text="📅 Organizar por data", variable=self.organize_by_date_var)
        date_cb.grid(row=0, column=1, sticky=tk.W, padx=(20, 0))
        ToolTip(date_cb, "Organiza os arquivos em subpastas por ano e mês do extrato")
        
        validate_cb = ttk.Checkbutton(frame, text="✅ Validar dados extraídos", variable=self.validate_data_var)
        validate_cb.grid(row=1, column=1, sticky=tk.W, padx=(20, 0))
        ToolTip(validate_cb, "Verifica a consistência e qualidade dos dados extraídos dos extratos")
    
    def setup_controls(self, parent, row):
        """Configura seção de controles"""
        frame = ttk.Frame(parent)
        frame.grid(row=row, column=0, columnspan=3, pady=(0, 10))
        
        # Botões principais com tooltips explicativos
        self.process_button = ttk.Button(frame, text="▶️ Processar Arquivos", command=self.start_processing)
        self.process_button.pack(side=tk.LEFT, padx=(0, 10))
        ToolTip(self.process_button, "Inicia o processamento dos arquivos selecionados. Extrai dados e organiza os extratos bancários")
        
        self.stop_button = ttk.Button(frame, text="⏹️ Parar", command=self.stop_processing, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=(0, 10))
        ToolTip(self.stop_button, "Interrompe o processamento em andamento. O progresso será salvo e pode ser retomado")
        
        settings_btn = ttk.Button(frame, text="⚙️ Configurações", command=self.open_settings)
        settings_btn.pack(side=tk.LEFT, padx=(0, 10))
        ToolTip(settings_btn, "Abre as configurações avançadas do sistema (API, formatos, validações, etc.)")
        
        about_btn = ttk.Button(frame, text="ℹ️ Sobre", command=self.show_about)
        about_btn.pack(side=tk.LEFT)
        ToolTip(about_btn, "Exibe informações sobre o aplicativo, versão e desenvolvedores")
    
    def setup_progress(self, parent, row):
        """Configura seção de progresso"""
        frame = ttk.LabelFrame(parent, text="Progresso", padding="10")
        frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        frame.columnconfigure(0, weight=1)
        
        # Barra de progresso com tooltip
        self.progress_bar = ttk.Progressbar(frame, variable=self.progress_var, maximum=100)
        self.progress_bar.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        ToolTip(self.progress_bar, "Mostra o progresso atual do processamento dos arquivos")
        
        # Label de progresso
        self.progress_label = ttk.Label(frame, text="")
        self.progress_label.grid(row=1, column=0, sticky=tk.W)
        ToolTip(self.progress_label, "Exibe detalhes sobre o arquivo sendo processado atualmente")
    
    def setup_log(self, parent, row):
        """Configura seção de log"""
        frame = ttk.LabelFrame(parent, text="Log", padding="10")
        frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)
        
        # Área de texto para log com tooltip
        self.log_text = scrolledtext.ScrolledText(frame, height=8, state=tk.DISABLED)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        ToolTip(self.log_text, "Exibe mensagens detalhadas sobre o processamento, incluindo sucessos, avisos e erros")
        
        # Configura tags para cores
        self.log_text.tag_configure('INFO', foreground='black')
        self.log_text.tag_configure('WARNING', foreground='orange')
        self.log_text.tag_configure('ERROR', foreground='red')
        self.log_text.tag_configure('SUCCESS', foreground='green')
    
    def setup_status_bar(self, parent, row):
        """Configura barra de status"""
        frame = ttk.Frame(parent)
        frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(10, 0))
        frame.columnconfigure(0, weight=1)
        
        # Label de status com tooltip
        status_label = ttk.Label(frame, textvariable=self.status_var)
        status_label.grid(row=0, column=0, sticky=tk.W)
        ToolTip(status_label, "Mostra o status atual do sistema e informações sobre a operação em andamento")
        
        # Label de data/hora com tooltip
        self.datetime_label = ttk.Label(frame, text=datetime.now().strftime("%d/%m/%Y %H:%M"))
        self.datetime_label.grid(row=0, column=1, sticky=tk.E)
        ToolTip(self.datetime_label, "Exibe a data e hora atuais, atualizada automaticamente")
        
        # Atualiza data/hora a cada minuto
        self.update_datetime()
    
    def setup_menu(self):
        """Configura menu da aplicação"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # Menu Arquivo
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Arquivo", menu=file_menu)
        file_menu.add_command(label="Selecionar Pasta de Entrada", command=self.select_input_folder, accelerator="Ctrl+O")
        file_menu.add_separator()
        file_menu.add_command(label="Configurações", command=self.open_settings, accelerator="Ctrl+,")
        file_menu.add_separator()
        file_menu.add_command(label="Sair", command=self.on_closing, accelerator="Ctrl+Q")
        
        # Menu Processar
        process_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Processar", menu=process_menu)
        process_menu.add_command(label="Iniciar Processamento", command=self.start_processing, accelerator="F5")
        process_menu.add_command(label="Parar Processamento", command=self.stop_processing, accelerator="Esc")
        
        # Menu Ajuda
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Ajuda", menu=help_menu)
        help_menu.add_command(label="Sobre", command=self.show_about, accelerator="F1")
    
    def setup_bindings(self):
        """Configura atalhos de teclado"""
        self.root.bind('<Control-o>', lambda e: self.select_input_folder())
        self.root.bind('<Control-comma>', lambda e: self.open_settings())
        self.root.bind('<Control-q>', lambda e: self.on_closing())
        self.root.bind('<F5>', lambda e: self.start_processing())
        self.root.bind('<Escape>', lambda e: self.stop_processing())
        self.root.bind('<F1>', lambda e: self.show_about())
        
        # Bind para fechar janela
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def select_input_folder(self):
        """Seleciona pasta de entrada com arquivos"""
        folder = filedialog.askdirectory(
            title="Selecionar Pasta com Extratos",
            initialdir=self.input_dir_var.get()
        )
        
        if folder:
            self.input_dir_var.set(folder)
            self.detect_files_in_folder(folder)
    
    def detect_files_in_folder(self, folder_path):
        """Detecta automaticamente arquivos suportados na pasta"""
        try:
            # Busca arquivos suportados na pasta
            supported_files = self.file_processor.find_supported_files(folder_path)
            
            if supported_files:
                self.selected_files = supported_files
                self.update_files_display()
                self.log_message(f"Detectados {len(supported_files)} arquivo(s) na pasta: {folder_path}", 'INFO')
            else:
                self.selected_files = []
                self.update_files_display()
                self.log_message(f"Nenhum arquivo suportado encontrado na pasta: {folder_path}", 'WARNING')
        except Exception as e:
            self.log_message(f"Erro ao detectar arquivos na pasta: {str(e)}", 'ERROR')
            self.selected_files = []
            self.update_files_display()
    
    def on_input_dir_change(self, event=None):
        """Detecta arquivos quando o usuário altera o caminho da pasta"""
        folder_path = self.input_dir_var.get().strip()
        if folder_path and Path(folder_path).exists() and Path(folder_path).is_dir():
            self.detect_files_in_folder(folder_path)
    
    def update_files_display(self):
        """Atualiza exibição da lista de arquivos"""
        # Limpa árvore
        for item in self.files_tree.get_children():
            self.files_tree.delete(item)
        
        # Adiciona arquivos
        for file_path in self.selected_files:
            path = Path(file_path)
            
            try:
                size = path.stat().st_size
                size_str = self.format_file_size(size)
                file_type = self.file_processor.get_file_type(path) or "Desconhecido"
                
                self.files_tree.insert('', 'end', text=path.name, values=(size_str, file_type))
            except OSError:
                self.files_tree.insert('', 'end', text=path.name, values=("Erro", "Erro"))
        
        # Atualiza contador
        count = len(self.selected_files)
        self.file_count_var.set(f"{count} arquivo{'s' if count != 1 else ''} selecionado{'s' if count != 1 else ''}")
    
    def format_file_size(self, size_bytes):
        """Formata tamanho do arquivo"""
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.1f} KB"
        else:
            return f"{size_bytes / (1024 * 1024):.1f} MB"
    
    def select_output_dir(self):
        """Seleciona diretório de saída"""
        directory = filedialog.askdirectory(
            title="Selecionar Diretório de Saída",
            initialdir=self.output_dir_var.get()
        )
        
        if directory:
            self.output_dir_var.set(directory)
    
    def start_processing(self):
        """Inicia processamento dos arquivos"""
        # Verifica se há pasta de entrada válida
        input_dir = self.input_dir_var.get().strip()
        if not input_dir:
            messagebox.showwarning("Aviso", "Selecione a pasta de entrada com os extratos bancários.")
            return
        
        if not Path(input_dir).exists() or not Path(input_dir).is_dir():
            messagebox.showwarning("Aviso", "A pasta de entrada especificada não existe ou não é válida.")
            return
        
        # Detecta arquivos na pasta se ainda não foram detectados
        if not self.selected_files:
            self.detect_files_in_folder(input_dir)
        
        # Verifica se há arquivos para processar
        if not self.selected_files:
            messagebox.showwarning("Aviso", "Nenhum arquivo suportado encontrado na pasta de entrada.")
            return
        
        if not self.output_dir_var.get():
            messagebox.showwarning("Aviso", "Selecione o diretório de saída.")
            return
        
        # Salva configurações
        self.save_settings()
        
        # Desabilita botão de processar
        self.process_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        
        # Limpa log
        self.clear_log()
        
        # Inicia thread de processamento
        self.processing_thread = threading.Thread(target=self.process_files_thread, daemon=True)
        self.processing_thread.start()
        
        # Inicia monitoramento
        self.monitor_processing()
        
        self.log_message("Processamento iniciado", 'INFO')
    
    def stop_processing(self):
        """Para processamento"""
        if self.processing_thread and self.processing_thread.is_alive():
            # Sinaliza parada (implementar mecanismo de parada)
            self.log_message("Solicitação de parada enviada", 'WARNING')
            
            # Reabilita botões
            self.process_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
    
    def process_files_thread(self):
        """Thread de processamento de arquivos"""
        try:
            # Inicializa FileOrganizer se necessário
            if self.file_organizer is None:
                output_path = self.output_dir_var.get()
                if output_path:
                    self.file_organizer = FileOrganizer(Path(output_path))
                else:
                    raise ValueError("Diretório de saída não especificado")
            
            # Verifica se deve retomar processamento
            from core.progress_logger import progress_logger
            processed_files_set = set()
            
            if config_manager.get('organization_settings.progress_logging.resume_on_restart', False):
                processed_files_set = progress_logger.get_processed_files()
                if processed_files_set:
                    self.results_queue.put(('log', f"Retomando processamento. {len(processed_files_set)} arquivos já processados.", 'INFO'))
            
            # Filtra arquivos já processados
            files_to_process = [f for f in self.selected_files if Path(f).as_posix() not in processed_files_set]
            
            total_files = len(self.selected_files)
            already_processed = len(self.selected_files) - len(files_to_process)
            processed_files = already_processed
            results = []
            recent_results = []  # Para verificação automática
            
            if already_processed > 0:
                self.results_queue.put(('log', f"Pulando {already_processed} arquivos já processados.", 'INFO'))
            
            for i, file_path in enumerate(files_to_process):
                # Atualiza progresso considerando arquivos já processados
                current_file_index = already_processed + i
                progress = (current_file_index / total_files) * 100
                self.results_queue.put(('progress', progress, f"Processando {Path(file_path).name}"))
                
                try:
                    # Processa arquivo
                    result = self.process_single_file(file_path)
                    results.append(result)
                    recent_results.append(result)
                    processed_files += 1
                    
                    self.results_queue.put(('log', f"Processado: {Path(file_path).name}", 'SUCCESS'))
                    
                    # Verificação automática a cada 10 arquivos
                    if self.auto_verifier.should_verify(processed_files):
                        self.results_queue.put(('log', f'Iniciando verificação automática (arquivo {processed_files})...', 'INFO'))
                        
                        try:
                            verification_report = self.auto_verifier.verify_organization(
                                recent_results[-10:],  # Últimos 10 arquivos
                                Path(self.output_dir_var.get())
                            )
                            
                            # Log do resultado da verificação
                            if verification_report['verification_success']:
                                success_msg = f"✓ Verificação concluída: {verification_report['correct_organizations']}/{verification_report['files_verified']} arquivos organizados corretamente"
                                self.results_queue.put(('log', success_msg, 'SUCCESS'))
                            else:
                                warning_msg = f"⚠ Verificação encontrou problemas: {verification_report['incorrect_organizations']} arquivos com issues"
                                self.results_queue.put(('log', warning_msg, 'WARNING'))
                                
                                # Log dos problemas encontrados
                                for issue in verification_report['issues_found']:
                                    issue_msg = f"  - {issue.get('description', 'Problema não especificado')}"
                                    self.results_queue.put(('log', issue_msg, 'WARNING'))
                            
                            # Log das correções feitas
                            if verification_report['corrections_made']:
                                for correction in verification_report['corrections_made']:
                                    correction_msg = f"  ✓ Correção: {correction.get('description', 'Correção aplicada')}"
                                    self.results_queue.put(('log', correction_msg, 'INFO'))
                            
                            # Adiciona relatório aos resultados
                            self.results_queue.put(('verification_report', verification_report))
                            
                        except Exception as ve:
                            error_msg = f"Erro na verificação automática: {str(ve)}"
                            self.results_queue.put(('log', error_msg, 'ERROR'))
                            logger.error(error_msg, exc_info=True)
                    
                except Exception as e:
                    error_msg = f"Erro ao processar {Path(file_path).name}: {str(e)}"
                    self.results_queue.put(('log', error_msg, 'ERROR'))
                    logger.error(error_msg, exc_info=True)
            
            # Verificação final se restaram arquivos
            remaining_files = len(recent_results) % 10
            if remaining_files > 0 and len(recent_results) >= 5:
                self.results_queue.put(('log', 'Executando verificação final dos arquivos restantes...', 'INFO'))
                
                try:
                    final_verification = self.auto_verifier.verify_organization(
                        recent_results[-remaining_files:],
                        Path(self.output_dir_var.get())
                    )
                    
                    if final_verification['verification_success']:
                        self.results_queue.put(('log', f"✓ Verificação final: {final_verification['correct_organizations']}/{final_verification['files_verified']} arquivos OK", 'SUCCESS'))
                    else:
                        self.results_queue.put(('log', f"⚠ Verificação final encontrou {final_verification['incorrect_organizations']} problemas", 'WARNING'))
                    
                    self.results_queue.put(('verification_report', final_verification))
                    
                except Exception as ve:
                    self.results_queue.put(('log', f"Erro na verificação final: {str(ve)}", 'ERROR'))
            
            # Adiciona estatísticas de verificação aos resultados
            verification_stats = self.auto_verifier.get_verification_stats()
            self.results_queue.put(('verification_stats', verification_stats))
            
            # Finaliza processamento
            self.results_queue.put(('progress', 100, "Processamento concluído"))
            self.results_queue.put(('complete', results))
            
        except Exception as e:
            error_msg = f"Erro no processamento: {str(e)}"
            self.results_queue.put(('log', error_msg, 'ERROR'))
            self.results_queue.put(('error', str(e)))
            logger.error(error_msg, exc_info=True)
    
    def process_single_file(self, file_path: str) -> ProcessingResult:
        """Processa um único arquivo"""
        # Extrai texto
        text_content = self.file_processor.extract_text(file_path)
        
        # Extrai dados com Gemini
        extracted_data = self.gemini_client.extract_data(text_content, file_path)
        
        # Organiza arquivo
        organized_path = self.file_organizer.organize_file(
            file_path,
            extracted_data,
            self.output_dir_var.get(),
            {
                'create_backup': self.create_backup_var.get(),
                'organize_by_bank': self.organize_by_bank_var.get(),
                'organize_by_date': self.organize_by_date_var.get(),
                'validate_data': self.validate_data_var.get()
            }
        )
        
        return ProcessingResult(
            file_path=file_path,
            success=True,
            extracted_data=extracted_data,
            organized_path=organized_path
        )
    
    def monitor_processing(self):
        """Monitora progresso do processamento"""
        try:
            while True:
                try:
                    item = self.results_queue.get_nowait()
                    
                    if item[0] == 'progress':
                        progress, message = item[1], item[2]
                        self.progress_var.set(progress)
                        self.progress_label.config(text=message)
                        self.status_var.set(message)
                    
                    elif item[0] == 'log':
                        message, level = item[1], item[2]
                        self.log_message(message, level)
                    
                    elif item[0] == 'verification_report':
                        report = item[1]
                        self.handle_verification_report(report)
                    
                    elif item[0] == 'verification_stats':
                        stats = item[1]
                        self.handle_verification_stats(stats)
                    
                    elif item[0] == 'complete':
                        results = item[1]
                        self.on_processing_complete(results)
                        break
                    
                    elif item[0] == 'error':
                        error = item[1]
                        self.on_processing_error(error)
                        break
                
                except queue.Empty:
                    break
        
        except Exception as e:
            logger.error(f"Erro no monitoramento: {e}")
        
        # Reagenda monitoramento
        if self.processing_thread and self.processing_thread.is_alive():
            self.root.after(100, self.monitor_processing)
    
    def on_processing_complete(self, results):
        """Chamado quando processamento é concluído"""
        # Reabilita botões
        self.process_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        
        # Atualiza status
        self.status_var.set("Processamento concluído")
        self.progress_label.config(text="Concluído")
        
        # Mostra resultados
        self.show_results(results)
        
        self.log_message(f"Processamento concluído. {len(results)} arquivo(s) processado(s).", 'SUCCESS')
    
    def on_processing_error(self, error):
        """Chamado quando há erro no processamento"""
        # Reabilita botões
        self.process_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        
        # Atualiza status
        self.status_var.set("Erro no processamento")
        self.progress_label.config(text="Erro")
        
        # Mostra erro
        messagebox.showerror("Erro", f"Erro no processamento:\n{error}")
    
    def handle_verification_report(self, report):
        """Processa relatório de verificação automática"""
        try:
            timestamp = report.get('timestamp', 'N/A')
            files_verified = report.get('files_verified', 0)
            correct = report.get('correct_organizations', 0)
            incorrect = report.get('incorrect_organizations', 0)
            success_rate = report.get('success_rate', 0)
            
            # Log resumo da verificação
            summary_msg = f"📊 Relatório de Verificação [{timestamp[:19]}]: {correct}/{files_verified} corretos ({success_rate:.1%})"
            self.log_message(summary_msg, 'INFO')
            
            # Se houver problemas, mostra detalhes
            if incorrect > 0:
                issues = report.get('issues_found', [])
                self.log_message(f"⚠ {incorrect} arquivo(s) com problemas encontrados:", 'WARNING')
                
                for issue in issues[:5]:  # Limita a 5 para não poluir o log
                    file_name = Path(issue.get('file', 'N/A')).name
                    description = issue.get('description', 'Problema não especificado')
                    self.log_message(f"  • {file_name}: {description}", 'WARNING')
                
                if len(issues) > 5:
                    self.log_message(f"  ... e mais {len(issues) - 5} problema(s)", 'WARNING')
            
            # Se houve correções
            corrections = report.get('corrections_made', [])
            if corrections:
                self.log_message(f"🔧 {len(corrections)} correção(ões) aplicada(s)", 'SUCCESS')
                
        except Exception as e:
            logger.error(f"Erro ao processar relatório de verificação: {e}", exc_info=True)
    
    def handle_verification_stats(self, stats):
        """Processa estatísticas de verificação"""
        try:
            total = stats.get('total_verifications', 0)
            successful = stats.get('successful_verifications', 0)
            failed = stats.get('failed_verifications', 0)
            corrections = stats.get('corrections_made', 0)
            
            if total > 0:
                success_rate = (successful / total) * 100
                stats_msg = f"📈 Estatísticas de Verificação: {successful}/{total} verificações bem-sucedidas ({success_rate:.1f}%)"
                
                if corrections > 0:
                    stats_msg += f", {corrections} correções aplicadas"
                
                self.log_message(stats_msg, 'INFO')
                
        except Exception as e:
            logger.error(f"Erro ao processar estatísticas de verificação: {e}", exc_info=True)
    
    def show_results(self, results):
        """Mostra resultados do processamento"""
        try:
            dialog = ResultsDialog(self.root, results)
            dialog.show()
        except Exception as e:
            logger.error(f"Erro ao mostrar resultados: {e}")
            messagebox.showinfo("Resultados", f"Processamento concluído com {len(results)} arquivo(s).")
    
    def open_settings(self):
        """Abre janela de configurações"""
        try:
            dialog = SettingsDialog(self.root)
            dialog.show()
        except Exception as e:
            logger.error(f"Erro ao abrir configurações: {e}")
            messagebox.showerror("Erro", "Erro ao abrir configurações.")
    
    def show_about(self):
        """Mostra informações sobre o programa"""
        about_text = """
Organizador de Extratos Bancários v1.0

Sistema para organização automática de extratos bancários
utilizando inteligência artificial Google Gemini.

Recursos:
• Processamento de PDF, Excel, CSV, OFX e TXT
• Extração automática de dados
• Organização hierárquica por banco e data
• Interface gráfica intuitiva
• Backup automático dos arquivos originais

Desenvolvido em Python com tkinter e Google Gemini API.
        """
        
        messagebox.showinfo("Sobre", about_text)
    
    def log_message(self, message, level='INFO'):
        """Adiciona mensagem ao log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted_message = f"[{timestamp}] {message}\n"
        
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, formatted_message, level)
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
    
    def clear_log(self):
        """Limpa área de log"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)
    
    def update_datetime(self):
        """Atualiza data/hora na barra de status"""
        current_time = datetime.now().strftime("%d/%m/%Y %H:%M")
        self.datetime_label.config(text=current_time)
        
        # Reagenda para próximo minuto
        self.root.after(60000, self.update_datetime)
    
    def save_settings(self):
        """Salva configurações atuais"""
        try:
            config = config_manager.get_config()
            config['last_input_dir'] = self.input_dir_var.get()
            config['last_output_dir'] = self.output_dir_var.get()
            config_manager.save_config(config)
        except Exception as e:
            logger.error(f"Erro ao salvar configurações: {e}")
    
    def on_closing(self):
        """Chamado ao fechar a aplicação"""
        # Para processamento se estiver rodando
        if self.processing_thread and self.processing_thread.is_alive():
            if messagebox.askokcancel("Sair", "Há um processamento em andamento. Deseja realmente sair?"):
                self.stop_processing()
            else:
                return
        
        # Salva configurações
        self.save_settings()
        
        # Fecha aplicação
        self.root.quit()
        self.root.destroy()
    
    def run(self):
        """Executa a aplicação"""
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            self.on_closing()
        except Exception as e:
            logger.error(f"Erro na execução da GUI: {e}")
            messagebox.showerror("Erro Fatal", f"Erro na aplicação:\n{e}")

def main():
    """Função principal da GUI"""
    try:
        app = MainWindow()
        app.run()
    except Exception as e:
        logger.error(f"Erro ao inicializar GUI: {e}")
        print(f"Erro ao inicializar interface gráfica: {e}")

if __name__ == "__main__":
    main()