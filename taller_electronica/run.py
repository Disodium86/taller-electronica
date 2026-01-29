#!/usr/bin/env python3
"""
Taller de Electrónica - Sistema de Gestión
Versión simplificada para empezar
"""

import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime
import os
import sys

# ==================== CONFIGURACIÓN ====================
VERSION = "1.0.0"
EMPRESA_NOMBRE = "Taller de Electrónica"

class Database:
    def __init__(self):
        self.conn = sqlite3.connect('taller.db')
        self.cursor = self.conn.cursor()
        self.crear_tablas()
    
    def crear_tablas(self):
        # Tabla de clientes
        self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS clientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            telefono TEXT,
            email TEXT,
            direccion TEXT
        )
        ''')
        
        # Tabla de reparaciones
        self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS reparaciones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT UNIQUE,
            cliente_id INTEGER,
            equipo TEXT NOT NULL,
            problema TEXT,
            estado TEXT DEFAULT 'INGRESADO',
            costo DECIMAL(10,2) DEFAULT 0,
            fecha_ingreso TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (cliente_id) REFERENCES clientes (id)
        )
        ''')
        
        self.conn.commit()
    
    def agregar_cliente(self, nombre, telefono, email, direccion):
        self.cursor.execute('''
        INSERT INTO clientes (nombre, telefono, email, direccion)
        VALUES (?, ?, ?, ?)
        ''', (nombre, telefono, email, direccion))
        self.conn.commit()
        return self.cursor.lastrowid
    
    def obtener_clientes(self):
        self.cursor.execute('SELECT id, nombre, telefono FROM clientes ORDER BY nombre')
        return self.cursor.fetchall()
    
    def agregar_reparacion(self, cliente_id, equipo, problema, costo=0):
        # Generar código
        fecha = datetime.now().strftime('%Y%m%d')
        self.cursor.execute("SELECT COUNT(*) FROM reparaciones WHERE codigo LIKE ?", 
                           (f'TICK-{fecha}-%',))
        count = self.cursor.fetchone()[0] + 1
        codigo = f'TICK-{fecha}-{count:04d}'
        
        self.cursor.execute('''
        INSERT INTO reparaciones (codigo, cliente_id, equipo, problema, costo)
        VALUES (?, ?, ?, ?, ?)
        ''', (codigo, cliente_id, equipo, problema, costo))
        self.conn.commit()
        return codigo
    
    def obtener_reparaciones(self):
        self.cursor.execute('''
        SELECT r.codigo, c.nombre, r.equipo, r.estado, r.costo, r.fecha_ingreso
        FROM reparaciones r
        JOIN clientes c ON r.cliente_id = c.id
        ORDER BY r.fecha_ingreso DESC
        ''')
        return self.cursor.fetchall()
    
    def close(self):
        self.conn.close()

class TallerApp:
    def __init__(self, root):
        self.root = root
        self.root.title(f"{EMPRESA_NOMBRE} - v{VERSION}")
        self.root.geometry("1000x600")
        
        # Base de datos
        self.db = Database()
        
        # Interfaz
        self.crear_interfaz()
        
        # Cargar datos
        self.cargar_reparaciones()
    
    def crear_interfaz(self):
        # Barra superior
        top_frame = tk.Frame(self.root, bg="#2c3e50", height=60)
        top_frame.pack(fill=tk.X)
        top_frame.pack_propagate(False)
        
        tk.Label(top_frame, text=f"⚙️ {EMPRESA_NOMBRE}", 
                font=('Arial', 20, 'bold'), 
                bg="#2c3e50", fg="white").pack(side=tk.LEFT, padx=20)
        
        # Botones principales
        btn_frame = tk.Frame(self.root, bg="white")
        btn_frame.pack(fill=tk.X, pady=10)
        
        tk.Button(btn_frame, text="➕ Nueva Reparación", 
                 font=('Arial', 12), bg="#27ae60", fg="white",
                 command=self.nueva_reparacion, padx=20, pady=10).pack(side=tk.LEFT, padx=10)
        
        tk.Button(btn_frame, text="👤 Nuevo Cliente", 
                 font=('Arial', 12), bg="#3498db", fg="white",
                 command=self.nuevo_cliente, padx=20, pady=10).pack(side=tk.LEFT, padx=10)
        
        tk.Button(btn_frame, text="🔄 Actualizar", 
                 font=('Arial', 12), bg="#f39c12", fg="white",
                 command=self.cargar_reparaciones, padx=20, pady=10).pack(side=tk.LEFT, padx=10)
        
        # Lista de reparaciones
        tk.Label(self.root, text="📋 REPARACIONES RECIENTES", 
                font=('Arial', 14, 'bold'), bg="white").pack(pady=10)
        
        # Tabla
        columns = ('Código', 'Cliente', 'Equipo', 'Estado', 'Costo', 'Fecha')
        self.tree = ttk.Treeview(self.root, columns=columns, show='headings', height=15)
        
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120)
        
        self.tree.column('Cliente', width=150)
        self.tree.column('Equipo', width=150)
        
        scrollbar = ttk.Scrollbar(self.root, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=5, pady=10)
        
        # Estadísticas
        stats_frame = tk.Frame(self.root, bg="#ecf0f1")
        stats_frame.pack(fill=tk.X, padx=20, pady=10)
        
        self.stats_label = tk.Label(stats_frame, text="Cargando estadísticas...", 
                                   font=('Arial', 10), bg="#ecf0f1")
        self.stats_label.pack()
    
    def nueva_reparacion(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Nueva Reparación")
        dialog.geometry("500x400")
        
        tk.Label(dialog, text="NUEVA REPARACIÓN", font=('Arial', 16, 'bold')).pack(pady=20)
        
        # Cliente
        tk.Label(dialog, text="Cliente:", anchor='w').pack(fill=tk.X, padx=30, pady=5)
        
        clientes = self.db.obtener_clientes()
        cliente_list = ['Seleccione cliente...'] + [f"{c[0]} - {c[1]}" for c in clientes]
        
        cliente_var = tk.StringVar(value=cliente_list[0])
        cliente_combo = ttk.Combobox(dialog, textvariable=cliente_var, values=cliente_list, state='readonly')
        cliente_combo.pack(fill=tk.X, padx=30, pady=5)
        
        # Equipo
        tk.Label(dialog, text="Equipo:", anchor='w').pack(fill=tk.X, padx=30, pady=5)
        equipo_entry = tk.Entry(dialog)
        equipo_entry.pack(fill=tk.X, padx=30, pady=5)
        
        # Problema
        tk.Label(dialog, text="Problema:", anchor='w').pack(fill=tk.X, padx=30, pady=5)
        problema_text = tk.Text(dialog, height=5)
        problema_text.pack(fill=tk.X, padx=30, pady=5)
        
        def guardar():
            if cliente_var.get() == 'Seleccione cliente...':
                messagebox.showwarning("Error", "Seleccione un cliente")
                return
            
            if not equipo_entry.get():
                messagebox.showwarning("Error", "Ingrese el equipo")
                return
            
            cliente_id = int(cliente_var.get().split(' - ')[0])
            equipo = equipo_entry.get()
            problema = problema_text.get("1.0", tk.END).strip()
            
            codigo = self.db.agregar_reparacion(cliente_id, equipo, problema)
            messagebox.showinfo("Éxito", f"Reparación creada\nCódigo: {codigo}")
            dialog.destroy()
            self.cargar_reparaciones()
        
        tk.Button(dialog, text="💾 Guardar", command=guardar,
                 bg="#27ae60", fg="white", padx=20, pady=10).pack(pady=20)
    
    def nuevo_cliente(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Nuevo Cliente")
        dialog.geometry("400x300")
        
        tk.Label(dialog, text="NUEVO CLIENTE", font=('Arial', 16, 'bold')).pack(pady=20)
        
        # Nombre
        tk.Label(dialog, text="Nombre completo:", anchor='w').pack(fill=tk.X, padx=30, pady=5)
        nombre_entry = tk.Entry(dialog)
        nombre_entry.pack(fill=tk.X, padx=30, pady=5)
        
        # Teléfono
        tk.Label(dialog, text="Teléfono:", anchor='w').pack(fill=tk.X, padx=30, pady=5)
        telefono_entry = tk.Entry(dialog)
        telefono_entry.pack(fill=tk.X, padx=30, pady=5)
        
        # Email
        tk.Label(dialog, text="Email:", anchor='w').pack(fill=tk.X, padx=30, pady=5)
        email_entry = tk.Entry(dialog)
        email_entry.pack(fill=tk.X, padx=30, pady=5)
        
        def guardar():
            if not nombre_entry.get():
                messagebox.showwarning("Error", "Ingrese el nombre")
                return
            
            self.db.agregar_cliente(
                nombre_entry.get(),
                telefono_entry.get(),
                email_entry.get(),
                ""
            )
            messagebox.showinfo("Éxito", "Cliente agregado")
            dialog.destroy()
        
        tk.Button(dialog, text="💾 Guardar", command=guardar,
                 bg="#3498db", fg="white", padx=20, pady=10).pack(pady=20)
    
    def cargar_reparaciones(self):
        # Limpiar tabla
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Cargar reparaciones
        reparaciones = self.db.obtener_reparaciones()
        for rep in reparaciones:
            self.tree.insert('', tk.END, values=rep)
        
        # Actualizar estadísticas
        total = len(reparaciones)
        self.stats_label.config(text=f"Total reparaciones: {total}")
    
    def run(self):
        self.root.mainloop()

def main():
    root = tk.Tk()
    app = TallerApp(root)
    app.run()

if __name__ == "__main__":
    main()