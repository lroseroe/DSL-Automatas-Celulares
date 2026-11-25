import tkinter as tk
from pathlib import Path
from pprint import pformat
from tkinter import filedialog, ttk

from lark.exceptions import UnexpectedInput

from interprete import Interprete
from parser import cargar
from semant import analizar


FILAS, COLUMNAS, TAM = 40, 40, 14  # grilla de 40x40 con celdas de 14 px
PALETA = ["#1e1e2e", "#f9e2af", "#89b4fa", "#f38ba8", "#a6e3a1", "#cba6f7"]
MODELOS = Path(__file__).parent.parent / "modelos" # Ejemplos predefinidos

class App:
    def __init__(self, root):
        self.root = root
        root.title("Celullar Automata Lab")
        self.sim = None         # el Interprete actual (None hasta compilar)
        self.running = False
        self.paint = 1         # estado con el que se pinta al arrastrar el ratón
        self._build()
        self.open_model("life.ca")

    # Ventana principal
    def _build(self):
        izq = ttk.Frame(self.root)
        izq.pack(side="left", fill="both", expand=True, padx=6, pady=6)
        der = ttk.Frame(self.root)
        der.pack(side="left", padx=6, pady=6)

        # Panel izq: Ejemplos predefinidos, Editor, Mensajes y AST
        barra = ttk.Frame(izq)
        barra.pack(fill="x")
        self.combo = ttk.Combobox(barra, state="readonly", width=18,
                                  values=sorted(p.name for p in MODELOS.glob("*.ca")))
        self.combo.pack(side="left")
        self.combo.bind("<<ComboboxSelected>>", lambda e: self.open_model(self.combo.get()))
        ttk.Button(barra, text="Abrir…", command=self.open).pack(side="left", padx=4)
        ttk.Button(barra, text="Guardar…", command=self.guardar).pack(side="left")

        self.editor = tk.Text(izq, width=48, height=16, font=("Courier", 11), undo=True)
        self.editor.pack(fill="both", expand=True, pady=4)

        pestanas = ttk.Notebook(izq)
        pestanas.pack(fill="both", expand=True)
        self.mensajes = tk.Text(pestanas, width=48, height=10, font=("Courier", 10))
        self.panel_ast = tk.Text(pestanas, width=48, height=10, font=("Courier", 10))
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
                                  showvalue=False, length=100)  # retardo en ms
        self.velocidad.set(100)
        self.velocidad.pack(side="left")
        self.lbl_gen = ttk.Label(botones, text="Generación 0")
        self.lbl_gen.pack(side="left", padx=8)

        self.canvas = tk.Canvas(der, width=COLUMNAS * TAM, height=FILAS * TAM,
                                bg=PALETA[0], highlightthickness=0)
        self.canvas.pack(pady=6)
        self.celdas = [[self.canvas.create_rectangle(c * TAM, f * TAM, (c + 1) * TAM, (f + 1) * TAM,
                                                     fill=PALETA[0], outline="#313244")
                        for c in range(COLUMNAS)] for f in range(FILAS)]
        self.canvas.bind("<Button-1>", self.clic)
        self.canvas.bind("<B1-Motion>", self.drag)


    def open_model(self, nombre):
        self.combo.set(nombre)
        self.cargar_texto((MODELOS / nombre).read_text(encoding="utf-8"))

    def open(self):
        ruta = filedialog.askopenfilename(initialdir=str(MODELOS),
                                          filetypes=[("Autómatas", "*.ca")])
        if ruta:
            self.cargar_texto(Path(ruta).read_text(encoding="utf-8"))

    def guardar(self):
        ruta = filedialog.asksaveasfilename(initialdir=str(MODELOS), defaultextension=".ca",
                                            filetypes=[("Autómatas", "*.ca")])
        if ruta:
            Path(ruta).write_text(self.editor.get("1.0", "end-1c"), encoding="utf-8")

    def cargar_texto(self, texto):
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", texto)
        self.compile()

    @staticmethod
    def _write(widget, texto):
        widget.delete("1.0", "end")
        widget.insert("1.0", texto)

    # ---------- Compilación ---------

    def compile(self):
        # Texto -> AST -> análisis semántico -> interprete
        self.stop()
        self.sim = None
        self._write(self.panel_ast, "")
        texto = self.editor.get("1.0", "end-1c")

        try:
            automata = cargar(texto)
        except UnexpectedInput as e:
            self._write(self.mensajes,
                           f"[error de sintaxis] línea {e.line}, columna {e.column}\n\n"
                           f"{e.get_context(texto)}")
            return False

        # Análisis semántico
        problemas = analizar(automata)
        lineas = [f"[{nivel}] {msg}" for nivel, msg in problemas]
        self._write(self.mensajes, "\n".join(lineas) or "Compilación correcta: sin problemas.")
        if any(nivel == "error" for nivel, _ in problemas):
            return False

        self._write(self.panel_ast, pformat(automata))
        self.sim = Interprete(automata, FILAS, COLUMNAS)
        self.draw()
        return True

    # ----------- Simulación  ------------
    def _ready(self):
        # Hay un autómata compilado (lo compila si todavía no) 
        return self.sim is not None or self.compilar()

    def alternate(self):
        if self.running: self.stop()
        elif self._ready():
            self.running = True
            self.btn_ejecutar.config(text="Pausar")
            self._tick()

    def stop(self):
        self.running = False
        self.btn_ejecutar.config(text="Ejecutar")

    def _tick(self):
        if self.running:
            self.paso()
            self.root.after(self.velocidad.get(), self._tick)

    def paso(self):
        if self._ready():
            self.sim.paso()
            self.draw()

    def aleatorio(self):
        if self._ready():
            self.sim.aleatorizar(0.3)
            self.draw()

    def clear(self):
        if self._ready():
            self.sim.clear()
            self.draw()

    # -------- Dibujo --------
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
            self.paint = (self.sim.grid[f][c] + 1) % len(self.sim.estados)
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