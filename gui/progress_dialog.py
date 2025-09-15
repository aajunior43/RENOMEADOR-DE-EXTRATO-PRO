# -*- coding: utf-8 -*-
"""
Janela de progresso para processamento de arquivos
"""

import tkinter as tk
from tkinter import ttk
import threading
import time
from typing import Optional, Callable, Any
from datetime import datetime, timedelta

class ProgressDialog:
    """Janela de progresso com cancelamento"""
    
    def __init__(self, parent, title="Processando", message="Aguarde..."):
        self.parent = parent
        self.title = title
        self.message = message
        self.cancelled = False
        self.completed = False
        
        # Variáveis de controle
        self.progress_var = tk.DoubleVar()
        self.status_var = tk.StringVar(value=message)
        self.detail_var = tk.StringVar(value="")
        
        # Estatísticas
        self.start_time = None
        self.total_items = 0
        self.processed_items = 0
        
        # Callback de cancelamento
        self.cancel_callback = None
        
        # Cria janela
        self.create_window()
    
    def create_window(self):
        """Cria janela de progresso"""
        self.window = tk.Toplevel(self.parent)
        self.window.title(self.title)
        self.window.geometry("500x300")
        self.window.resizable(False, False)
        
        # Centraliza na tela
        self.center_window()
        
        # Torna modal
        self.window.transient(self.parent)
        self.window.grab_set()
        
        # Impede fechamento direto
        self.window.protocol("WM_DELETE_WINDOW", self.on_cancel)
        
        # Cria widgets
        self.create_widgets()
    
    def center_window(self):
        """Centraliza janela na tela"""
        self.window.update_idletasks()
        
        # Obtém dimensões
        width = self.window.winfo_width()
        height = self.window.winfo_height()
        
        # Calcula posição central
        x = (self.window.winfo_screenwidth() // 2) - (width // 2)
        y = (self.window.winfo_screenheight() // 2) - (height // 2)
        
        self.window.geometry(f"{width}x{height}+{x}+{y}")
    
    def create_widgets(self):
        """Cria widgets da janela"""
        # Frame principal
        main_frame = ttk.Frame(self.window, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Ícone e título
        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill=tk.X, pady=(0, 20))
        
        # Título
        title_label = ttk.Label(title_frame, text=self.title, font=('Arial', 12, 'bold'))
        title_label.pack()
        
        # Status principal
        self.status_label = ttk.Label(main_frame, textvariable=self.status_var, font=('Arial', 10))
        self.status_label.pack(pady=(0, 10))
        
        # Barra de progresso
        progress_frame = ttk.Frame(main_frame)
        progress_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.progress_bar = ttk.Progressbar(
            progress_frame, 
            variable=self.progress_var, 
            maximum=100,
            length=400
        )
        self.progress_bar.pack()
        
        # Porcentagem
        self.percent_label = ttk.Label(progress_frame, text="0%")
        self.percent_label.pack(pady=(5, 0))
        
        # Detalhes
        details_frame = ttk.LabelFrame(main_frame, text="Detalhes", padding="10")
        details_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        
        # Status detalhado
        self.detail_label = ttk.Label(details_frame, textvariable=self.detail_var, wraplength=450)
        self.detail_label.pack(anchor=tk.W)
        
        # Estatísticas
        stats_frame = ttk.Frame(details_frame)
        stats_frame.pack(fill=tk.X, pady=(10, 0))
        
        # Tempo decorrido
        self.elapsed_label = ttk.Label(stats_frame, text="Tempo: 00:00:00")
        self.elapsed_label.pack(side=tk.LEFT)
        
        # Tempo estimado
        self.eta_label = ttk.Label(stats_frame, text="")
        self.eta_label.pack(side=tk.RIGHT)
        
        # Itens processados
        self.items_label = ttk.Label(details_frame, text="")
        self.items_label.pack(anchor=tk.W, pady=(5, 0))
        
        # Botões
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(20, 0))
        
        # Botão cancelar
        self.cancel_button = ttk.Button(button_frame, text="Cancelar", command=self.on_cancel)
        self.cancel_button.pack(side=tk.RIGHT)
        
        # Botão minimizar
        self.minimize_button = ttk.Button(button_frame, text="Minimizar", command=self.minimize)
        self.minimize_button.pack(side=tk.RIGHT, padx=(0, 10))
        
        # Inicia atualização de tempo
        self.start_time = datetime.now()
        self.update_time()
    
    def set_total(self, total: int):
        """Define total de itens a processar"""
        self.total_items = total
        self.update_items_display()
    
    def set_progress(self, current: int, message: str = ""):
        """Atualiza progresso"""
        self.processed_items = current
        
        if self.total_items > 0:
            progress = (current / self.total_items) * 100
            self.progress_var.set(progress)
            self.percent_label.config(text=f"{progress:.1f}%")
        
        if message:
            self.detail_var.set(message)
        
        self.update_items_display()
        self.update_eta()
        
        # Atualiza interface
        self.window.update_idletasks()
    
    def set_progress_percent(self, percent: float, message: str = ""):
        """Atualiza progresso por porcentagem"""
        self.progress_var.set(percent)
        self.percent_label.config(text=f"{percent:.1f}%")
        
        if message:
            self.detail_var.set(message)
        
        # Atualiza interface
        self.window.update_idletasks()
    
    def set_status(self, status: str):
        """Atualiza status principal"""
        self.status_var.set(status)
        self.window.update_idletasks()
    
    def set_detail(self, detail: str):
        """Atualiza detalhes"""
        self.detail_var.set(detail)
        self.window.update_idletasks()
    
    def update_items_display(self):
        """Atualiza exibição de itens"""
        if self.total_items > 0:
            text = f"Itens: {self.processed_items} de {self.total_items}"
        else:
            text = f"Itens processados: {self.processed_items}"
        
        self.items_label.config(text=text)
    
    def update_time(self):
        """Atualiza tempo decorrido"""
        if self.start_time and not self.completed:
            elapsed = datetime.now() - self.start_time
            elapsed_str = str(elapsed).split('.')[0]  # Remove microssegundos
            self.elapsed_label.config(text=f"Tempo: {elapsed_str}")
            
            # Reagenda atualização
            self.window.after(1000, self.update_time)
    
    def update_eta(self):
        """Atualiza tempo estimado"""
        if self.start_time and self.total_items > 0 and self.processed_items > 0:
            elapsed = datetime.now() - self.start_time
            elapsed_seconds = elapsed.total_seconds()
            
            # Calcula velocidade
            items_per_second = self.processed_items / elapsed_seconds
            
            if items_per_second > 0:
                remaining_items = self.total_items - self.processed_items
                eta_seconds = remaining_items / items_per_second
                eta_delta = timedelta(seconds=int(eta_seconds))
                
                self.eta_label.config(text=f"Restante: {str(eta_delta)}")
            else:
                self.eta_label.config(text="")
    
    def set_indeterminate(self, active: bool = True):
        """Define modo indeterminado"""
        if active:
            self.progress_bar.config(mode='indeterminate')
            self.progress_bar.start()
            self.percent_label.config(text="")
        else:
            self.progress_bar.stop()
            self.progress_bar.config(mode='determinate')
    
    def set_cancel_callback(self, callback: Callable):
        """Define callback de cancelamento"""
        self.cancel_callback = callback
    
    def on_cancel(self):
        """Chamado ao cancelar"""
        if not self.cancelled and not self.completed:
            # Confirma cancelamento
            result = tk.messagebox.askquestion(
                "Cancelar",
                "Deseja realmente cancelar o processamento?",
                icon='warning'
            )
            
            if result == 'yes':
                self.cancelled = True
                self.set_status("Cancelando...")
                self.cancel_button.config(state=tk.DISABLED)
                
                # Chama callback se definido
                if self.cancel_callback:
                    try:
                        self.cancel_callback()
                    except Exception as e:
                        print(f"Erro no callback de cancelamento: {e}")
    
    def minimize(self):
        """Minimiza janela"""
        self.window.iconify()
    
    def complete(self, message: str = "Concluído"):
        """Marca como concluído"""
        self.completed = True
        self.set_status(message)
        self.set_progress_percent(100, message)
        
        # Atualiza botões
        self.cancel_button.config(text="Fechar", state=tk.NORMAL)
        
        # Remove callback de cancelamento
        self.cancel_callback = None
    
    def error(self, message: str = "Erro no processamento"):
        """Marca como erro"""
        self.completed = True
        self.set_status(message)
        
        # Muda cor da barra para vermelho (se possível)
        try:
            style = ttk.Style()
            style.configure("Error.Horizontal.TProgressbar", background='red')
            self.progress_bar.config(style="Error.Horizontal.TProgressbar")
        except:
            pass
        
        # Atualiza botões
        self.cancel_button.config(text="Fechar", state=tk.NORMAL)
        
        # Remove callback de cancelamento
        self.cancel_callback = None
    
    def is_cancelled(self) -> bool:
        """Verifica se foi cancelado"""
        return self.cancelled
    
    def is_completed(self) -> bool:
        """Verifica se foi concluído"""
        return self.completed
    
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
    
    def hide(self):
        """Esconde janela"""
        self.window.withdraw()

class SimpleProgressDialog:
    """Versão simplificada da janela de progresso"""
    
    def __init__(self, parent, title="Processando", message="Aguarde..."):
        self.parent = parent
        self.window = tk.Toplevel(parent)
        self.window.title(title)
        self.window.geometry("300x150")
        self.window.resizable(False, False)
        
        # Centraliza
        self.center_window()
        
        # Torna modal
        self.window.transient(parent)
        self.window.grab_set()
        
        # Impede fechamento
        self.window.protocol("WM_DELETE_WINDOW", lambda: None)
        
        # Widgets
        frame = ttk.Frame(self.window, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(frame, text=message, font=('Arial', 10)).pack(pady=(0, 20))
        
        self.progress_bar = ttk.Progressbar(frame, mode='indeterminate')
        self.progress_bar.pack(fill=tk.X, pady=(0, 20))
        self.progress_bar.start()
        
        self.status_label = ttk.Label(frame, text="")
        self.status_label.pack()
    
    def center_window(self):
        """Centraliza janela"""
        self.window.update_idletasks()
        width = self.window.winfo_width()
        height = self.window.winfo_height()
        x = (self.window.winfo_screenwidth() // 2) - (width // 2)
        y = (self.window.winfo_screenheight() // 2) - (height // 2)
        self.window.geometry(f"{width}x{height}+{x}+{y}")
    
    def set_status(self, status: str):
        """Atualiza status"""
        self.status_label.config(text=status)
        self.window.update_idletasks()
    
    def close(self):
        """Fecha janela"""
        try:
            self.progress_bar.stop()
            self.window.grab_release()
            self.window.destroy()
        except:
            pass

# Função de conveniência
def show_progress_dialog(parent, title="Processando", message="Aguarde...", simple=False):
    """Mostra janela de progresso"""
    if simple:
        return SimpleProgressDialog(parent, title, message)
    else:
        return ProgressDialog(parent, title, message)

# Exemplo de uso
if __name__ == "__main__":
    import time
    
    def test_progress():
        root = tk.Tk()
        root.withdraw()  # Esconde janela principal
        
        # Teste da janela completa
        dialog = ProgressDialog(root, "Teste de Progresso", "Processando arquivos...")
        dialog.set_total(10)
        
        def simulate_work():
            for i in range(11):
                if dialog.is_cancelled():
                    break
                
                dialog.set_progress(i, f"Processando item {i+1}")
                time.sleep(1)
            
            if not dialog.is_cancelled():
                dialog.complete("Processamento concluído!")
        
        # Simula trabalho em thread
        thread = threading.Thread(target=simulate_work, daemon=True)
        thread.start()
        
        root.mainloop()
    
    test_progress()