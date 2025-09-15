# -*- coding: utf-8 -*-
"""
Diálogo para exibir resultados do processamento
"""

import tkinter as tk
from tkinter import ttk, scrolledtext
from typing import List, Dict, Any
from pathlib import Path
import webbrowser
from datetime import datetime

from core.data_models import ProcessingResult, BatchProcessingStats
from utils.logging_config import get_logger

logger = get_logger(__name__)

class ResultsDialog:
    """Diálogo para exibir resultados do processamento"""
    
    def __init__(self, parent, results: List[ProcessingResult], stats: BatchProcessingStats):
        self.parent = parent
        self.results = results
        self.stats = stats
        
        self.dialog = tk.Toplevel(parent)
        self.setup_dialog()
        self.setup_widgets()
        self.populate_results()
        
    def setup_dialog(self):
        """Configura a janela do diálogo"""
        self.dialog.title("Resultados do Processamento")
        self.dialog.geometry("800x600")
        self.dialog.resizable(True, True)
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # Centralizar na tela
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (800 // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (600 // 2)
        self.dialog.geometry(f"800x600+{x}+{y}")
        
    def setup_widgets(self):
        """Configura os widgets do diálogo"""
        # Frame principal
        main_frame = ttk.Frame(self.dialog, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.dialog.columnconfigure(0, weight=1)
        self.dialog.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
        # Título e estatísticas
        self.setup_header(main_frame)
        
        # Notebook para diferentes abas
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(10, 0))
        
        # Aba de resultados
        self.setup_results_tab()
        
        # Aba de estatísticas
        self.setup_stats_tab()
        
        # Aba de erros (se houver)
        if any(not result.success for result in self.results):
            self.setup_errors_tab()
        
        # Botões
        self.setup_buttons(main_frame)
        
    def setup_header(self, parent):
        """Configura o cabeçalho com estatísticas resumidas"""
        header_frame = ttk.Frame(parent)
        header_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        header_frame.columnconfigure(1, weight=1)
        
        # Título
        title_label = ttk.Label(
            header_frame, 
            text="Processamento Concluído",
            font=('TkDefaultFont', 12, 'bold')
        )
        title_label.grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=(0, 5))
        
        # Estatísticas resumidas
        success_count = sum(1 for r in self.results if r.success)
        total_count = len(self.results)
        
        stats_text = f"Arquivos processados: {success_count}/{total_count}"
        if self.stats.total_processing_time:
            stats_text += f" | Tempo total: {self.stats.total_processing_time:.1f}s"
        
        stats_label = ttk.Label(header_frame, text=stats_text)
        stats_label.grid(row=1, column=0, columnspan=2, sticky=tk.W)
        
    def setup_results_tab(self):
        """Configura a aba de resultados"""
        results_frame = ttk.Frame(self.notebook)
        self.notebook.add(results_frame, text="Resultados")
        
        # Treeview para mostrar resultados
        columns = ('arquivo', 'status', 'banco', 'periodo', 'transacoes')
        self.results_tree = ttk.Treeview(results_frame, columns=columns, show='headings', height=15)
        
        # Configurar colunas
        self.results_tree.heading('arquivo', text='Arquivo')
        self.results_tree.heading('status', text='Status')
        self.results_tree.heading('banco', text='Banco')
        self.results_tree.heading('periodo', text='Período')
        self.results_tree.heading('transacoes', text='Transações')
        
        self.results_tree.column('arquivo', width=200)
        self.results_tree.column('status', width=80)
        self.results_tree.column('banco', width=120)
        self.results_tree.column('periodo', width=150)
        self.results_tree.column('transacoes', width=100)
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(results_frame, orient=tk.VERTICAL, command=self.results_tree.yview)
        h_scrollbar = ttk.Scrollbar(results_frame, orient=tk.HORIZONTAL, command=self.results_tree.xview)
        self.results_tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Grid
        self.results_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        v_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        h_scrollbar.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        results_frame.columnconfigure(0, weight=1)
        results_frame.rowconfigure(0, weight=1)
        
    def setup_stats_tab(self):
        """Configura a aba de estatísticas"""
        stats_frame = ttk.Frame(self.notebook)
        self.notebook.add(stats_frame, text="Estatísticas")
        
        # Texto com estatísticas detalhadas
        self.stats_text = scrolledtext.ScrolledText(
            stats_frame, 
            wrap=tk.WORD, 
            width=70, 
            height=20,
            state=tk.DISABLED
        )
        self.stats_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5, pady=5)
        
        stats_frame.columnconfigure(0, weight=1)
        stats_frame.rowconfigure(0, weight=1)
        
    def setup_errors_tab(self):
        """Configura a aba de erros"""
        errors_frame = ttk.Frame(self.notebook)
        self.notebook.add(errors_frame, text="Erros")
        
        # Lista de erros
        self.errors_text = scrolledtext.ScrolledText(
            errors_frame, 
            wrap=tk.WORD, 
            width=70, 
            height=20,
            state=tk.DISABLED
        )
        self.errors_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5, pady=5)
        
        errors_frame.columnconfigure(0, weight=1)
        errors_frame.rowconfigure(0, weight=1)
        
    def setup_buttons(self, parent):
        """Configura os botões do diálogo"""
        button_frame = ttk.Frame(parent)
        button_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(10, 0))
        
        # Botão para abrir pasta de saída
        if self.stats.output_directory:
            open_folder_btn = ttk.Button(
                button_frame,
                text="Abrir Pasta de Saída",
                command=self.open_output_folder
            )
            open_folder_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        # Botão para exportar relatório
        export_btn = ttk.Button(
            button_frame,
            text="Exportar Relatório",
            command=self.export_report
        )
        export_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        # Botão fechar
        close_btn = ttk.Button(
            button_frame,
            text="Fechar",
            command=self.dialog.destroy
        )
        close_btn.pack(side=tk.RIGHT)
        
    def populate_results(self):
        """Popula os dados nos widgets"""
        # Preencher treeview de resultados
        for result in self.results:
            status = "✓ Sucesso" if result.success else "✗ Erro"
            banco = result.bank_info.get('name', 'N/A') if result.bank_info else 'N/A'
            
            # Período
            periodo = 'N/A'
            if result.metadata and 'date_range' in result.metadata:
                date_range = result.metadata['date_range']
                if isinstance(date_range, dict) and 'start' in date_range and 'end' in date_range:
                    periodo = f"{date_range['start']} - {date_range['end']}"
            
            # Número de transações
            transacoes = str(result.metadata.get('transaction_count', 'N/A')) if result.metadata else 'N/A'
            
            self.results_tree.insert('', tk.END, values=(
                Path(result.file_path).name,
                status,
                banco,
                periodo,
                transacoes
            ))
        
        # Preencher estatísticas
        self.populate_stats()
        
        # Preencher erros se houver
        if hasattr(self, 'errors_text'):
            self.populate_errors()
    
    def populate_stats(self):
        """Preenche as estatísticas detalhadas"""
        self.stats_text.config(state=tk.NORMAL)
        self.stats_text.delete(1.0, tk.END)
        
        stats_content = f"""ESTATÍSTICAS DO PROCESSAMENTO
{'=' * 50}

Resumo Geral:
• Total de arquivos: {len(self.results)}
• Processados com sucesso: {sum(1 for r in self.results if r.success)}
• Erros: {sum(1 for r in self.results if not r.success)}
• Tempo total: {self.stats.total_processing_time:.2f}s
• Tempo médio por arquivo: {self.stats.average_processing_time:.2f}s

"""
        
        if self.stats.output_directory:
            stats_content += f"Pasta de saída: {self.stats.output_directory}\n\n"
        
        # Estatísticas por banco
        banks = {}
        for result in self.results:
            if result.success and result.bank_info:
                bank_name = result.bank_info.get('name', 'Desconhecido')
                if bank_name not in banks:
                    banks[bank_name] = {'count': 0, 'transactions': 0}
                banks[bank_name]['count'] += 1
                if result.metadata and 'transaction_count' in result.metadata:
                    banks[bank_name]['transactions'] += result.metadata['transaction_count']
        
        if banks:
            stats_content += "Estatísticas por Banco:\n"
            for bank, data in banks.items():
                stats_content += f"• {bank}: {data['count']} arquivo(s), {data['transactions']} transação(ões)\n"
            stats_content += "\n"
        
        # Tipos de arquivo processados
        file_types = {}
        for result in self.results:
            ext = Path(result.file_path).suffix.lower()
            if ext not in file_types:
                file_types[ext] = {'total': 0, 'success': 0}
            file_types[ext]['total'] += 1
            if result.success:
                file_types[ext]['success'] += 1
        
        if file_types:
            stats_content += "Tipos de Arquivo:\n"
            for ext, data in file_types.items():
                stats_content += f"• {ext or 'sem extensão'}: {data['success']}/{data['total']} processados\n"
        
        self.stats_text.insert(tk.END, stats_content)
        self.stats_text.config(state=tk.DISABLED)
    
    def populate_errors(self):
        """Preenche a lista de erros"""
        self.errors_text.config(state=tk.NORMAL)
        self.errors_text.delete(1.0, tk.END)
        
        error_content = "ERROS ENCONTRADOS\n" + "=" * 50 + "\n\n"
        
        for result in self.results:
            if not result.success:
                error_content += f"Arquivo: {Path(result.file_path).name}\n"
                error_content += f"Erro: {result.error_message or 'Erro desconhecido'}\n"
                error_content += "-" * 40 + "\n\n"
        
        self.errors_text.insert(tk.END, error_content)
        self.errors_text.config(state=tk.DISABLED)
    
    def open_output_folder(self):
        """Abre a pasta de saída no explorador"""
        if self.stats.output_directory:
            try:
                import subprocess
                import sys
                
                if sys.platform == 'win32':
                    subprocess.run(['explorer', str(self.stats.output_directory)])
                elif sys.platform == 'darwin':
                    subprocess.run(['open', str(self.stats.output_directory)])
                else:
                    subprocess.run(['xdg-open', str(self.stats.output_directory)])
            except Exception as e:
                logger.error(f"Erro ao abrir pasta: {e}")
                tk.messagebox.showerror("Erro", f"Não foi possível abrir a pasta: {e}")
    
    def export_report(self):
        """Exporta um relatório detalhado"""
        try:
            from tkinter import filedialog
            
            filename = filedialog.asksaveasfilename(
                title="Salvar Relatório",
                defaultextension=".txt",
                filetypes=[("Arquivo de texto", "*.txt"), ("Todos os arquivos", "*.*")]
            )
            
            if filename:
                self.generate_report(filename)
                tk.messagebox.showinfo("Sucesso", f"Relatório salvo em: {filename}")
                
        except Exception as e:
            logger.error(f"Erro ao exportar relatório: {e}")
            tk.messagebox.showerror("Erro", f"Erro ao exportar relatório: {e}")
    
    def generate_report(self, filename: str):
        """Gera um relatório detalhado em arquivo"""
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("RELATÓRIO DE PROCESSAMENTO - BANK STATEMENT ORGANIZER\n")
            f.write("=" * 60 + "\n\n")
            f.write(f"Data/Hora: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n\n")
            
            # Estatísticas gerais
            f.write("ESTATÍSTICAS GERAIS\n")
            f.write("-" * 20 + "\n")
            f.write(f"Total de arquivos: {len(self.results)}\n")
            f.write(f"Processados com sucesso: {sum(1 for r in self.results if r.success)}\n")
            f.write(f"Erros: {sum(1 for r in self.results if not r.success)}\n")
            f.write(f"Tempo total: {self.stats.total_processing_time:.2f}s\n")
            f.write(f"Tempo médio: {self.stats.average_processing_time:.2f}s\n\n")
            
            # Detalhes por arquivo
            f.write("DETALHES POR ARQUIVO\n")
            f.write("-" * 20 + "\n")
            for i, result in enumerate(self.results, 1):
                f.write(f"{i}. {Path(result.file_path).name}\n")
                f.write(f"   Status: {'Sucesso' if result.success else 'Erro'}\n")
                
                if result.success:
                    if result.bank_info:
                        f.write(f"   Banco: {result.bank_info.get('name', 'N/A')}\n")
                    if result.metadata:
                        if 'transaction_count' in result.metadata:
                            f.write(f"   Transações: {result.metadata['transaction_count']}\n")
                        if 'date_range' in result.metadata:
                            date_range = result.metadata['date_range']
                            if isinstance(date_range, dict):
                                f.write(f"   Período: {date_range.get('start', 'N/A')} - {date_range.get('end', 'N/A')}\n")
                else:
                    f.write(f"   Erro: {result.error_message or 'Erro desconhecido'}\n")
                
                f.write("\n")
    
    def show(self):
        """Exibe o diálogo"""
        self.dialog.focus_set()
        self.dialog.wait_window()