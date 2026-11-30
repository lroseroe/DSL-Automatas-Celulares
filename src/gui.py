import statistics
import subprocess
import sys
import time
import numpy as np
import tkinter as tk
from pathlib import Path
from pprint import pformat
from tkinter import filedialog, ttk 
from tkinter import font as tkfont

from lark.exceptions import UnexpectedInput

from interprete import Interprete
from motor_lut import MotorLUT
from parser import cargar
from semant import analizar


FILAS, COLUMNAS, TAM = 40, 40, 14  # grilla de 40x40 con celdas de 14 px
PALETA = ["#181123", "#f9e2af", "#89b4fa", "#e971af", "#57e2e9", "#b785f4"]
MODELOS = Path(__file__).parent.parent / "modelos" # Ejemplos predefinidos
FUENTES = ["Cascadia Code", "Consolas", "Menlo", "DejaVu Sans Mono", "Courier New"]

# Colores de la interfaz
FONDO, PANEL, TEXTO = "#181825", "#1e1e2e", "#cdd6f4"
BOTON, BOTON_HOVER, ACENTO = "#313244", "#45475a", "#89b4fa"

class App:
    def __init__(self, root):
        self.root = root
        root.title("Celullar Automata Lab")
        self.sim = None         # Interprete actual (None hasta compilar)
        self.running = False
        self.paint = 1         # Estado con el que se pinta al arrastrar el ratón
        self.automata = None    # AST del autómata compilado
        self.tiempos = []       # Duración de los últimos pasos (seg)
        self.rapido = tk.BooleanVar(value=False)  # False: intérprete del AST; True: LUT + NumPy

        disponibles = set(tkfont.families())
        self.familia = next((f for f in FUENTES if f in disponibles), "Courier")
        tkfont.nametofont("TkDefaultFont").configure(family="Consolas", size=10) # Para botones y labels
        self._estilo()

        self._build()
        self.open_model("life.ca") # Game of Life como predeterminado

    # Ventana principal
    def _build(self):
        izq = ttk.Frame(self.root)
        izq.pack(side="left", fill="both", expand=True, padx=6, pady=6)
        der = ttk.Frame(self.root)
        der.pack(side="left", padx=6, pady=6)

        # Panel izq: Ejemplos predefinidos, Editor, Mensajes y AST
        barra = ttk.Frame(izq)
        barra.pack(fill="x")
        # Seleccionar alguno de los modelos predeterminados
        self.combo = ttk.Combobox(barra, state="readonly", width=18,
                                  values=sorted(p.name for p in MODELOS.glob("*.ca")))
        self.combo.pack(side="left")
        self.combo.bind("<<ComboboxSelected>>", lambda e: self.open_model(self.combo.get()))
        ttk.Button(barra, text="Abrir…", command=self.open).pack(side="left", padx=4)
        ttk.Button(barra, text="Guardar…", command=self.save).pack(side="left")

        self.editor = self._texto(izq, 16, 11, undo=True)
        self.editor.pack(fill="both", expand=True, pady=4)

        pestanas = ttk.Notebook(izq)
        pestanas.pack(fill="both", expand=True)
        self.mensajes = self._texto(pestanas, 10, 10)
        self.panel_ast = self._texto(pestanas, 10, 10)
        pestanas.add(self.mensajes, text="Mensajes")
        pestanas.add(self.panel_ast, text="AST")

        # Panel der: Botones y Grilla
        botones = ttk.Frame(der)
        botones.pack(fill="x")
        ttk.Button(botones, text="Compilar", command=self.compile).pack(side="left")
        self.btn_ejecutar = ttk.Button(botones, text="Ejecutar", command=self.alternate)
        self.btn_ejecutar.pack(side="left", padx=4)
        ttk.Button(botones, text="Paso", command=self.paso).pack(side="left")
        ttk.Button(botones, text="Aleatorio", command=self.aleatorio).pack(side="left", padx=4)
        ttk.Button(botones, text="Limpiar", command=self.clear).pack(side="left")
        ttk.Label(botones, text="Velocidad").pack(side="left", padx=(10, 0))

        self.velocidad = tk.Scale(botones, from_=500, to=20, orient="horizontal",
                            showvalue=False, length=80,  # retardo en ms
                            bg=FONDO, fg=TEXTO, troughcolor=BOTON, bd=0,
                            highlightthickness=0, activebackground=ACENTO)
        self.velocidad.set(100)
        self.velocidad.pack(side="left")
        self.lbl_gen = ttk.Label(botones, text="Generación 0")
        self.lbl_gen.pack(side="left", padx=8)

        # Para cambiar al modo rápido (LUT + Numpy)
        mode = ttk.Frame(der)
        mode.pack(fill="x", pady=(6, 0))
        ttk.Checkbutton(mode, text="Motor rápido (LUT + NumPy)", variable=self.rapido,
                        command=self.change_mode).pack(side="left")
        ttk.Button(mode, text="Benchmark", command=self.benchmark).pack(side="left", padx=8)
        self.lbl_motor = ttk.Label(mode, text="")
        self.lbl_motor.pack(side="left")


        self.canvas = tk.Canvas(der, width=COLUMNAS * TAM, height=FILAS * TAM,
                                bg=PALETA[0], highlightthickness=0)
        self.canvas.pack(pady=6)

        self.celdas = [[self.canvas.create_rectangle(c * TAM, f * TAM, (c + 1) * TAM, (f + 1) * TAM,
                                                     fill=PALETA[0], outline="#313244")
                        for c in range(COLUMNAS)] for f in range(FILAS)]
        self.canvas.bind("<Button-1>", self.clic)
        self.canvas.bind("<B1-Motion>", self.drag)

    # ---------------------- Estilo y Apariencia -------------------
    def _estilo(self):
        """Tema oscuro para los widgets ttk (el tema 'clam' sí respeta los colores)."""
        self.root.configure(bg=FONDO)
        s = ttk.Style()

        s.theme_use("clam")

        s.configure(".", background=FONDO, foreground=TEXTO,
                    bordercolor=FONDO, lightcolor=FONDO, darkcolor=FONDO)
        
        s.configure("TLabel", background=FONDO, foreground=TEXTO)

        s.configure("TButton", background=BOTON, foreground=TEXTO, borderwidth=0,
                    focusthickness=0, padding=(8, 5))
        
        s.map("TButton", background=[("pressed", ACENTO), ("active", BOTON_HOVER)],
              foreground=[("pressed", FONDO)])
        
        s.configure("TNotebook", background=FONDO, borderwidth=0)

        s.configure("TNotebook.Tab", background=BOTON, foreground=TEXTO,
                    padding=(14, 6), borderwidth=0)
        
        s.map("TNotebook.Tab", background=[("selected", ACENTO)],
              foreground=[("selected", FONDO)])
        
        s.configure("TCombobox", fieldbackground=BOTON, background=BOTON, foreground=TEXTO,
                    arrowcolor=TEXTO, bordercolor=BOTON, lightcolor=BOTON,
                    darkcolor=BOTON, borderwidth=0, padding=4)
        
        s.map("TCombobox", fieldbackground=[("readonly", BOTON)],
              foreground=[("readonly", TEXTO)], selectbackground=[("readonly", BOTON)],
              selectforeground=[("readonly", TEXTO)])
        
        # La lista desplegable del Combobox es un widget de tk, se configura aparte
        self.root.option_add("*TCombobox*Listbox.background", BOTON)
        self.root.option_add("*TCombobox*Listbox.foreground", TEXTO)
        self.root.option_add("*TCombobox*Listbox.selectBackground", ACENTO)
        self.root.option_add("*TCombobox*Listbox.selectForeground", FONDO)

    def _texto(self, padre, alto, tam, **extra):
        # Cuadro de texto con la fuente y los colores de la app
        return tk.Text(padre, width=44, height=alto, font=(self.familia, tam),
                       bg=PANEL, fg=TEXTO, insertbackground=TEXTO,
                       selectbackground=BOTON_HOVER, relief="flat", bd=0,
                       highlightthickness=0, padx=8, pady=6, **extra)

    # --------------- Editor y Archivos -------------------
    def open_model(self, nombre):
        self.combo.set(nombre)
        self.cargar_texto((MODELOS / nombre).read_text(encoding="utf-8"))

    def open(self):
        ruta = filedialog.askopenfilename(initialdir=str(MODELOS),
                                          filetypes=[("Autómatas", "*.ca")])
        if ruta:
            self.cargar_texto(Path(ruta).read_text(encoding="utf-8"))

    def save(self):
        ruta = filedialog.asksaveasfilename(initialdir=str(MODELOS), defaultextension=".ca",
                                            filetypes=[("Autómatas", "*.ca")])
        if ruta:
            Path(ruta).write_text(self.editor.get("1.0", "end-1c"), encoding="utf-8")

    def cargar_texto(self, texto):
        self.editor.delete("1.0", "end") # Clear widget Text
        self.editor.insert("1.0", texto)
        self.compile() #Compila de inmmediato un archivo cargado

    @staticmethod
    def _write(widget, texto):
        widget.delete("1.0", "end")
        widget.insert("1.0", texto)

    # ------------------ Compilación --------------

    def compile(self):
        # Texto -> AST -> análisis semántico -> interprete
        self.stop()
        self.sim = None
        self._write(self.panel_ast, "")
        texto = self.editor.get("1.0", "end-1c")

        try:
            automata = cargar(texto) # Parsing
        except UnexpectedInput as e:
            self._write(self.mensajes,
                           f"[Error de sintaxis] línea {e.line}, columna {e.column}\n\n"
                           f"{e.get_context(texto)}")
            return False

        # Análisis semántico
        problemas = analizar(automata)
        lineas = [f"[{nivel}] {msg}" for nivel, msg in problemas]
        self._write(self.mensajes, "\n".join(lineas) or "Compilación correcta: sin problemas.")
        if any(nivel == "error" for nivel, _ in problemas):
            return False

        self._write(self.panel_ast, pformat(automata)) # Mostrar AST
        self.automata = automata
        self.tiempos = []
        self.sim = self._crear_motor() # Interprete normal o LUT + Numpy
        self.draw()
        return True # Si no hay errores de compilación

    # ----------- Simulación  ------------
    def _ready(self):
        # Hay un autómata compilado (lo compila si todavía no) 
        return self.sim is not None or self.compilar()

    # Alternar entre Ejecutar/Pausar
    def alternate(self):
        if self.running: self.stop()
        elif self._ready():
            self.running = True
            self.btn_ejecutar.config(text="Pausar")
            self._tick()

    def stop(self):
        self.running = False
        self.btn_ejecutar.config(text="Ejecutar")

    # Avanzar una sola generación del automata
    def _tick(self):
        if self.running:
            self.paso()
            #Luego de los tics de la velocidad, avanza un paso
            self.root.after(self.velocidad.get(), self._tick) 

    def paso(self):
        if self._ready():
            inicio = time.perf_counter()
            self.tiempos = (self.tiempos + [time.perf_counter() - inicio])[-10:]

            dt = max(statistics.median(self.tiempos), 1e-9)  # Mediana ignora picos aislados
            nombre = "LUT + NumPy" if isinstance(self.sim, MotorLUT) else "Intérprete AST"
            self.lbl_motor.config(text=f"{nombre}: {dt * 1000:.2f} ms/paso ({1 / dt:,.0f} gen/s)")

            self.sim.paso()
            self.draw()

    # Genera una muestra aleatoria 
    def aleatorio(self):
        if self._ready():
            self.sim.aleatorizar(0.3)
            self.draw()

    def clear(self):
        if self._ready():
            self.sim.clear()
            self.draw()

    # ------------- Selección del Motor ---------------

    def _crear_motor(self, datos=None):
        # Crea el motor elegido (lento o rápido) con una grilla dada
        if self.rapido.get():
            motor = MotorLUT(self.automata, FILAS, COLUMNAS)
            if datos is not None:
                motor.grid = np.array(datos, dtype=np.uint8)
        else:
            motor = Interprete(self.automata, FILAS, COLUMNAS)
            if datos is not None:
                motor.grid = [list(fila) for fila in datos]
        return motor

    def change_mode(self):
        # Cambia de motor conservando la grilla y la generación
        if self.sim is None: return
        
        datos = [[int(v) for v in fila] for fila in self.sim.grid]
        generacion = self.sim.generacion

        self.sim = self._crear_motor(datos)
        self.sim.generacion = generacion

        # Reset
        self.tiempos = []
        self.lbl_motor.config(text="")
        self.draw()

    def benchmark(self):
        # Lanza benchmark.py en otro proceso para no congelar la ventana
        nombre = self.combo.get() or "life.ca"

        #Popen : Process open (No espera a que el programa actual termine)
        subprocess.Popen([sys.executable, str(Path(__file__).parent / "benchmark.py"), nombre])
    
    # ----------- Dibujo de la grilla ------------
    def _pintar(self, f, c):
        v = self.sim.grid[f][c]
        self.canvas.itemconfig(self.celdas[f][c], fill=PALETA[v % len(PALETA)])

    def draw(self):
        for f in range(FILAS):
            for c in range(COLUMNAS):
                self._pintar(f, c)
        self.lbl_gen.config(text=f"Generación {self.sim.generacion}")

    def clic(self, evento):
        # Un clic cambia la celda al siguiente estado y fija ese como paint
        f, c = evento.y // TAM, evento.x // TAM
        if self.sim is not None and 0 <= f < FILAS and 0 <= c < COLUMNAS:
            self.paint = (self.sim.grid[f][c] + 1) % len(self.sim.estados) # Color del mouse actual
            self.sim.grid[f][c] = self.paint
            self._pintar(f, c)

    def drag(self, evento):
        f, c = evento.y // TAM, evento.x // TAM
        if self.sim is not None and 0 <= f < FILAS and 0 <= c < COLUMNAS:
            self.sim.grid[f][c] = self.paint
            self._pintar(f, c)


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()