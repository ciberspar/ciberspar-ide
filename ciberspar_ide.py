#!/usr/bin/env python3
import os, re, json, json, subprocess, threading, shutil
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import serial.tools.list_ports
from gestores import VentanaGestorLibrerias, VentanaGestorPlacas, VentanaGestorEjemplos

PLACAS = {
    "Arduino UNO": "arduino:avr:uno",
    "Arduino Nano": "arduino:avr:nano",
    "Arduino Nano (Old Bootloader)": "arduino:avr:nano:cpu=atmega328old",
    "Arduino Mega 2560": "arduino:avr:mega",
    "Arduino UNO R4 WiFi": "arduino:renesas_uno:unor4wifi",
    "Raspberry Pi Pico": "rp2040:rp2040:rpipico",
    "ESP32 Dev Module": "esp32:esp32:esp32",
}

LIBS_PREINSTALADAS = [
    ("Pantalla OLED (U8g2)", "#include <Wire.h>\n#include <U8g2lib.h>\n"),
    ("Reloj RTC DS1302 (Rtc)", "#include <ThreeWire.h>\n#include <RtcDS1302.h>\n"),
    ("Sensor Temp/Hum (DHT11)", "#include <DHT.h>\n"),
    ("Lector RFID (MFRC522)", "#include <SPI.h>\n#include <MFRC522.h>\n"),
    ("Servomotor (Servo)", "#include <Servo.h>\n"),
]

EJEMPLOS = {
    "01.Basics -> Blink": "void setup() {\n  pinMode(LED_BUILTIN, OUTPUT);\n}\n\nvoid loop() {\n  digitalWrite(LED_BUILTIN, HIGH);\n  delay(1000);\n  digitalWrite(LED_BUILTIN, LOW);\n  delay(1000);\n}\n",
}

BG_APP = "#F1F5F9"
BG_CARD = "#FFFFFF"
SHADOW = "#E2E8F0"
TEAL = "#00878F"
TEAL_DK = "#006970"
TEAL_BG = "#E6F4F5"
BORDER = "#E2E8F0"
TXT = "#0F172A"
MUTED = "#64748B"

class PillBtn(tk.Canvas):
    def __init__(self, parent, text, cmd, bg=TEAL, fg="white", hover=TEAL_DK, w=112, h=34):
        super().__init__(parent, width=w, height=h, bg=parent["bg"], highlightthickness=0, cursor="hand2")
        self.cmd, self.bg_n, self.bg_h = cmd, bg, hover
        r = h // 2
        pts = [r,2, w-r,2, w-2,2, w-2,r, w-2,h-r, w-2,h-2, w-r,h-2, r,h-2, 2,h-2, 2,h-r, 2,r, 2,2]
        self.poly = self.create_polygon(pts, smooth=True, fill=bg)
        self.create_text(w//2, h//2, text=text, fill=fg, font=("Sans", 9, "bold"))
        self.bind("<Button-1>", lambda e: self.cmd())
        self.bind("<Enter>", lambda e: self.itemconfig(self.poly, fill=self.bg_h))
        self.bind("<Leave>", lambda e: self.itemconfig(self.poly, fill=self.bg_n))

class CibersparIDE:
    def __init__(self, root):
        self.root = root
        self.root.title("Ciberspar IDE")
        self.root.geometry("1080x700")
        self.root.configure(bg=BG_APP)
        self.archivo = None
        self.nombre_tab = "sin_titulo.ino"
        self.modificado = False
        self.cli = shutil.which("arduino-cli") or os.path.expanduser("~/.local/bin/arduino-cli")

        # Interceptar el botón X de cerrar ventana para preguntar si quiere guardar
        self.root.protocol("WM_DELETE_WINDOW", self.al_salir)

        st = ttk.Style()
        st.theme_use("clam")
        st.configure("TCombobox", fieldbackground=BG_CARD, background=BG_APP, foreground=TXT, bordercolor=BORDER, padding=5)

        self._menu()
        self._header()
        self._cuerpo()
        self.refrescar_puertos()
        self.cargar_lista_proyectos()
        self._numerar()

    def _menu(self):
        mb = tk.Menu(self.root, bg=BG_CARD, fg=TXT, activebackground=TEAL_BG, activeforeground=TEAL, relief="flat")
        self.root.config(menu=mb)

        mf = tk.Menu(mb, tearoff=0, bg=BG_CARD, fg=TXT)
        mf.add_command(label="Nuevo Sketch en Blanco", command=self.nuevo)
        mf.add_command(label="Abrir .ino...", command=self.abrir)
        mf.add_command(label="Guardar (Ctrl+S)", command=self.guardar)
        mf.add_command(label="Guardar como...", command=self.guardar_como)
        mf.add_separator()
        mf.add_command(label="Ejemplos (Todos los oficiales y librerias)...", command=self.ej_libs)
        mf.add_separator()
        mf.add_command(label="Salir", command=self.al_salir)
        mb.add_cascade(label="Archivo", menu=mf)

        mp = tk.Menu(mb, tearoff=0, bg=BG_CARD, fg=TXT)
        mp.add_command(label="Verificar (Ctrl+R)", command=self.compilar)
        mp.add_command(label="Subir (Ctrl+U)", command=self.subir)
        mp.add_separator()
        mp.add_command(label="Gestor de Librerias...", command=self.g_libs)
        mp.add_command(label="Gestor de Placas...", command=self.g_cores)
        mb.add_cascade(label="Programa", menu=mp)

        mh = tk.Menu(mb, tearoff=0, bg=BG_CARD, fg=TXT)
        mh.add_command(label="Ciberspar Serial Studio", command=self.abrir_serial)
        mh.add_command(label="Quemar Bootloader", command=self.bootloader)
        mb.add_cascade(label="Herramientas", menu=mh)

        self.root.bind("<Control-r>", lambda e: self.compilar())
        self.root.bind("<Control-u>", lambda e: self.subir())
        self.root.bind("<Control-s>", lambda e: self.guardar())

    def _header(self):
        top = tk.Frame(self.root, bg=BG_CARD, height=60, padx=18, pady=12, highlightbackground=BORDER, highlightthickness=1)
        top.pack(fill="x")

        PillBtn(top, "✔ Verificar", self.compilar, bg="#E2E8F0", fg=TXT, hover="#CBD5E1", w=108).pack(side="left", padx=(0, 8))
        PillBtn(top, "➔ Subir", self.subir, bg=TEAL, fg="white", hover=TEAL_DK, w=96).pack(side="left", padx=(0, 20))

        tk.Label(top, text="Placa", bg=BG_CARD, fg=MUTED, font=("Sans", 9, "bold")).pack(side="left", padx=(0, 6))
        self.cb_placa = ttk.Combobox(top, values=list(PLACAS.keys()), width=22, state="readonly")
        self.cb_placa.set("Arduino UNO")
        self.cb_placa.pack(side="left", padx=4)

        tk.Label(top, text="Puerto", bg=BG_CARD, fg=MUTED, font=("Sans", 9, "bold")).pack(side="left", padx=(14, 6))
        self.cb_puerto = ttk.Combobox(top, width=14, state="readonly")
        self.cb_puerto.pack(side="left", padx=4)
        PillBtn(top, "↻", self.refrescar_puertos, bg="#E2E8F0", fg=TXT, hover="#CBD5E1", w=34).pack(side="left", padx=4)

        PillBtn(top, "🐢 Serial", self.abrir_serial, bg=TEAL_BG, fg=TEAL, hover="#CCEAEF", w=98).pack(side="right")

    def _cuerpo(self):
        cont = tk.Frame(self.root, bg=BG_APP, padx=18, pady=14)
        cont.pack(fill="both", expand=True)

        # Barra lateral
        side_sh = tk.Frame(cont, bg=SHADOW, padx=1, pady=1)
        side_sh.pack(side="left", fill="y", padx=(0, 14))
        side = tk.Frame(side_sh, bg=BG_CARD, width=240, pady=10)
        side.pack(fill="both", expand=True)
        side.pack_propagate(False)

        tk.Label(side, text="HERRAMIENTAS", font=("Sans", 8, "bold"), bg=BG_CARD, fg=MUTED).pack(anchor="w", padx=14, pady=(0, 4))
        for ico, txt, cmd in [
            ("📄", "Nuevo en Blanco", self.nuevo),
            ("📂", "Abrir Archivo...", self.abrir),
            ("💾", "Guardar Como...", self.guardar_como),
            ("📚", "Ejemplos", self.ej_libs),
            ("📦", "Librerias", self.g_libs),
            ("🔌", "Placas", self.g_cores),
        ]:
            tk.Button(side, text=f" {ico}  {txt}", anchor="w", font=("Sans", 9), bg=BG_CARD, fg=TXT,
                      activebackground=TEAL_BG, activeforeground=TEAL, relief="flat", padx=10, pady=4, cursor="hand2", command=cmd).pack(fill="x", padx=6)

        tk.Frame(side, bg=BORDER, height=1).pack(fill="x", padx=12, pady=8)

        # Sección MIS PROYECTOS (se carga automáticamente al iniciar)
        hdr_proj = tk.Frame(side, bg=BG_CARD)
        hdr_proj.pack(fill="x", padx=14, pady=(0, 4))
        tk.Label(hdr_proj, text="MIS PROYECTOS", font=("Sans", 8, "bold"), bg=BG_CARD, fg=TEAL).pack(side="left")
        tk.Button(side, text=" 📁  Elegir carpeta...", anchor="w", font=("Sans", 8, "bold"), bg=TEAL_BG, fg=TEAL, relief="flat", padx=10, pady=4, cursor="hand2", command=self.elegir_carpeta_proyectos).pack(fill="x", padx=8, pady=(0, 6))
        tk.Button(hdr_proj, text="↻", font=("Sans", 8), bg=BG_CARD, fg=MUTED, relief="flat", cursor="hand2", command=self.cargar_lista_proyectos).pack(side="right")

        proj_wrap = tk.Frame(side, bg=BG_CARD)
        proj_wrap.pack(fill="both", expand=True, padx=8, pady=(0, 4))
        self.lista_proj = tk.Listbox(proj_wrap, bg="#F8FAFC", fg=TXT, font=("Sans", 9), relief="flat",
                                     selectbackground=TEAL_BG, selectforeground=TEAL, activestyle="none", highlightthickness=0)
        sb_p = ttk.Scrollbar(proj_wrap, command=self.lista_proj.yview)
        self.lista_proj.configure(yscrollcommand=sb_p.set)
        self.lista_proj.pack(side="left", fill="both", expand=True)
        sb_p.pack(side="right", fill="y")
        self.lista_proj.bind("<Double-1>", self._abrir_proyecto_lista)
        self.rutas_proyectos = []

        # Zona derecha
        right = tk.PanedWindow(cont, orient="vertical", bg=BG_APP, sashwidth=10)
        right.pack(side="left", fill="both", expand=True)

        ed_sh = tk.Frame(right, bg=SHADOW, padx=1, pady=1)
        ed_card = tk.Frame(ed_sh, bg=BG_CARD)
        ed_card.pack(fill="both", expand=True)

        tab_bar = tk.Frame(ed_card, bg="#F8FAFC", height=34, padx=12)
        tab_bar.pack(fill="x")
        self.lbl_tab = tk.Label(tab_bar, text=f"  ●  {self.nombre_tab}  ", font=("Sans", 9, "bold"), bg=BG_CARD, fg=TEAL, pady=6)
        self.lbl_tab.pack(side="left", pady=(4, 0))

        ed_body = tk.Frame(ed_card, bg=BG_CARD)
        ed_body.pack(fill="both", expand=True)
        self.nums = tk.Text(ed_body, width=4, bg="#F8FAFC", fg="#94A3B8", font=("Monospace", 11), relief="flat", padx=6, pady=12, state="disabled", takefocus=0)
        self.nums.pack(side="left", fill="y")

        # Editor arranca COMPLETAMENTE VACÍO
        self.ed = tk.Text(ed_body, bg=BG_CARD, fg=TXT, insertbackground=TEAL, font=("Monospace", 11), relief="flat", padx=14, pady=12, undo=True)
        sb = ttk.Scrollbar(ed_body, command=self._scroll)
        self.ed.configure(yscrollcommand=sb.set)
        self.ed.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        self.ed.tag_config("kw", foreground="#00878F", font=("Monospace", 11, "bold"))
        self.ed.tag_config("ard", foreground="#D97706", font=("Monospace", 11, "bold"))
        self.ed.tag_config("const", foreground="#0284C7")
        self.ed.tag_config("str", foreground="#16A34A")
        self.ed.tag_config("com", foreground="#94A3B8")

        self.ed.bind("<KeyRelease>", self._on_key)
        right.add(ed_sh, height=430)

        out_sh = tk.Frame(right, bg=SHADOW, padx=1, pady=1)
        out_card = tk.Frame(out_sh, bg=BG_CARD)
        out_card.pack(fill="both", expand=True)

        oh = tk.Frame(out_card, bg="#F8FAFC", pady=5, padx=12)
        oh.pack(fill="x")
        tk.Label(oh, text="SALIDA DE COMPILACION", font=("Sans", 8, "bold"), bg="#F8FAFC", fg=MUTED).pack(side="left")
        tk.Button(oh, text="Limpiar", font=("Sans", 8), bg="#E2E8F0", fg=TXT, relief="flat", padx=8, command=self.cls).pack(side="right")

        self.out = tk.Text(out_card, bg=BG_CARD, fg="#334155", font=("Monospace", 9), relief="flat", padx=12, pady=8, state="disabled")
        self.out.pack(fill="both", expand=True)
        right.add(out_sh, height=150)

    def _obtener_carpeta_proyectos(self):
        cfg = os.path.expanduser("~/.config/ciberspar-ide.json")
        if os.path.exists(cfg):
            try:
                d = json.load(open(cfg, encoding="utf-8")).get("carpeta_proyectos", "")
                if d and os.path.isdir(d):
                    return d
            except Exception:
                pass
        return os.path.expanduser("~/Arduino")

    def elegir_carpeta_proyectos(self):
        d = filedialog.askdirectory(initialdir=self._obtener_carpeta_proyectos(), title="Elegi tu carpeta de proyectos Arduino")
        if d:
            os.makedirs(os.path.expanduser("~/.config"), exist_ok=True)
            json.dump({"carpeta_proyectos": d}, open(os.path.expanduser("~/.config/ciberspar-ide.json"), "w"))
            self.cargar_lista_proyectos()

    def _obtener_carpeta_proyectos(self):
        cfg = os.path.expanduser("~/.config/ciberspar-ide.json")
        if os.path.exists(cfg):
            try:
                d = json.load(open(cfg, encoding="utf-8")).get("carpeta_proyectos", "")
                if d and os.path.isdir(d):
                    return d
            except Exception:
                pass
        return os.path.expanduser("~/Arduino")

    def elegir_carpeta_proyectos(self):
        d = filedialog.askdirectory(initialdir=self._obtener_carpeta_proyectos(), title="Elegi tu carpeta de proyectos Arduino")
        if d:
            os.makedirs(os.path.expanduser("~/.config"), exist_ok=True)
            json.dump({"carpeta_proyectos": d}, open(os.path.expanduser("~/.config/ciberspar-ide.json"), "w"))
            self.cargar_lista_proyectos()

    def cargar_lista_proyectos(self):
        self.lista_proj.delete(0, "end")
        self.rutas_proyectos.clear()
        carpetas_busqueda = [self._obtener_carpeta_proyectos()]
        vistos = set()
        for base in carpetas_busqueda:
            if not os.path.isdir(base): continue
            for root_d, dirs, files in os.walk(base):
                # Evitar entrar dentro de libraries o .git o paquetes pesados
                dirs[:] = [d for d in dirs if d not in ("libraries", ".git", ".arduino15", "data", "__pycache__")]
                for f in sorted(files):
                    if f.endswith(".ino"):
                        full = os.path.join(root_d, f)
                        if full not in vistos:
                            vistos.add(full)
                            self.rutas_proyectos.append(full)
                            self.lista_proj.insert("end", f" 📄 {f}")

    def _abrir_proyecto_lista(self, event=None):
        sel = self.lista_proj.curselection()
        if not sel: return
        if not self._confirmar_cambios_antes_de_cambiar(): return
        ruta = self.rutas_proyectos[sel[0]]
        self._cargar_archivo_ruta(ruta)

    def _cargar_archivo_ruta(self, ruta):
        with open(ruta, "r", encoding="utf-8", errors="replace") as f:
            self.ed.delete("1.0", "end")
            self.ed.insert("1.0", f.read())
        self.archivo = ruta
        self.modificado = False
        nom = os.path.basename(ruta)
        self.lbl_tab.config(text=f"  ●  {nom}  ")
        self.root.title(f"Ciberspar IDE - {nom}")
        self._numerar()
        self._resaltar()

    def _scroll(self, *a):
        self.ed.yview(*a); self.nums.yview(*a)

    def _on_key(self, e=None):
        self.modificado = True
        nom = os.path.basename(self.archivo) if self.archivo else self.nombre_tab
        self.lbl_tab.config(text=f"  ●  {nom} *  ")
        self._numerar()
        self._resaltar()

    def _numerar(self):
        n = int(self.ed.index("end-1c").split(".")[0])
        self.nums.config(state="normal"); self.nums.delete("1.0", "end")
        self.nums.insert("1.0", "\n".join(str(i) for i in range(1, n+1)))
        self.nums.config(state="disabled")

    def _resaltar(self):
        for t in ("kw", "ard", "const", "str", "com"): self.ed.tag_remove(t, "1.0", "end")
        txt = self.ed.get("1.0", "end-1c")
        pats = [
            ("kw", r"\b(void|int|long|float|double|char|byte|boolean|bool|if|else|for|while|return|const|#include|#define)\b"),
            ("ard", r"\b(setup|loop|pinMode|digitalWrite|digitalRead|analogWrite|analogRead|delay|delayMicroseconds|millis|Serial|Wire|SPI)\b"),
            ("const", r"\b(HIGH|LOW|INPUT|OUTPUT|INPUT_PULLUP|LED_BUILTIN|true|false|HEX)\b"),
            ("str", r'"[^"\n]*"'),
            ("com", r"//[^\n]*"),
        ]
        for tag, p in pats:
            for m in re.finditer(p, txt): self.ed.tag_add(tag, f"1.0+{m.start()}c", f"1.0+{m.end()}c")

    def log(self, t):
        self.out.config(state="normal"); self.out.insert("end", t + "\n"); self.out.see("end"); self.out.config(state="disabled")

    def cls(self):
        self.out.config(state="normal"); self.out.delete("1.0", "end"); self.out.config(state="disabled")

    def refrescar_puertos(self):
        ps = sorted([p.device for p in serial.tools.list_ports.comports()])
        self.cb_puerto["values"] = ps
        if ps: self.cb_puerto.current(0)

    def _cargar(self, nom, cod):
        if not self._confirmar_cambios_antes_de_cambiar(): return
        self.archivo = None
        self.nombre_tab = nom
        self.ed.delete("1.0", "end")
        self.ed.insert("1.0", cod)
        self.modificado = True
        self.lbl_tab.config(text=f"  ●  {nom} *  ")
        self.root.title(f"Ciberspar IDE - {nom}")
        self._numerar()
        self._resaltar()

    def ej_libs(self):
        VentanaGestorEjemplos(self.root, EJEMPLOS, self._cargar)

    def nuevo(self):
        if not self._confirmar_cambios_antes_de_cambiar(): return
        self.archivo = None
        self.nombre_tab = "sin_titulo.ino"
        self.ed.delete("1.0", "end")
        self.modificado = False
        self.lbl_tab.config(text="  ●  sin_titulo.ino  ")
        self.root.title("Ciberspar IDE")
        self._numerar()

    def abrir(self):
        if not self._confirmar_cambios_antes_de_cambiar(): return
        r = filedialog.askopenfilename(initialdir=os.path.expanduser("~/Arduino"), filetypes=[("Arduino Sketch", "*.ino"), ("Todos", "*.*")])
        if r:
            self._cargar_archivo_ruta(r)

    def guardar(self):
        if not self.archivo:
            return self.guardar_como()
        with open(self.archivo, "w", encoding="utf-8") as f:
            f.write(self.ed.get("1.0", "end-1c"))
        self.modificado = False
        nom = os.path.basename(self.archivo)
        self.lbl_tab.config(text=f"  ●  {nom}  ")
        self.log(f"[Guardado] {self.archivo}")
        self.cargar_lista_proyectos()
        return True

    def guardar_como(self):
        ruta = filedialog.asksaveasfilename(
            initialdir=self._obtener_carpeta_proyectos(),
            title="¿Donde queres guardar tu proyecto?",
            defaultextension=".ino",
            initialfile="mi_proyecto.ino",
            filetypes=[("Arduino Sketch", "*.ino")]
        )
        if not ruta:
            return False
        nombre_sin_ext = os.path.splitext(os.path.basename(ruta))[0]
        carpeta_padre = os.path.dirname(ruta)
        if os.path.basename(carpeta_padre) != nombre_sin_ext:
            carpeta_final = os.path.join(carpeta_padre, nombre_sin_ext)
            os.makedirs(carpeta_final, exist_ok=True)
            ruta = os.path.join(carpeta_final, f"{nombre_sin_ext}.ino")

        self.archivo = ruta
        self.root.title(f"Ciberspar IDE - {os.path.basename(ruta)}")
        return self.guardar()

    def _confirmar_cambios_antes_de_cambiar(self):
        contenido = self.ed.get("1.0", "end-1c").strip()
        if not self.modificado or not contenido:
            return True
        resp = messagebox.askyesnocancel("Guardar cambios", "¿Queres guardar los cambios de tu sketch antes de continuar?")
        if resp is None:
            return False
        if resp is True:
            return self.guardar()
        return True

    def al_salir(self):
        if self._confirmar_cambios_antes_de_cambiar():
            self.root.destroy()

    def _prep(self):
        if self.archivo:
            self.guardar()
            return os.path.dirname(self.archivo)
        t_dir = "/tmp/ciberspar_sketch"
        os.makedirs(t_dir, exist_ok=True)
        with open(os.path.join(t_dir, "ciberspar_sketch.ino"), "w", encoding="utf-8") as f:
            f.write(self.ed.get("1.0", "end-1c"))
        return t_dir

    def _run(self, args):
        def task():
            self.root.after(0, self.log, f"$ arduino-cli {' '.join(args)}")
            p = subprocess.Popen([self.cli] + args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for l in p.stdout:
                self.root.after(0, self.log, l.rstrip())
            p.wait()
            self.root.after(0, self.log, "[OK] Completado." if p.returncode == 0 else f"[ERROR] Codigo {p.returncode}")
        threading.Thread(target=task, daemon=True).start()

    def compilar(self):
        self.cls()
        self._run(["compile", "--fqbn", PLACAS[self.cb_placa.get()], self._prep()])

    def subir(self):
        p = self.cb_puerto.get()
        if not p:
            return messagebox.showwarning("Aviso", "Selecciona un puerto USB.")
        self.cls()
        self._run(["compile", "--upload", "-p", p, "--fqbn", PLACAS[self.cb_placa.get()], self._prep()])

    def g_libs(self):
        VentanaGestorLibrerias(self.root, self.cli, self.log)

    def g_cores(self):
        VentanaGestorPlacas(self.root, self.cli, self.log)

    def bootloader(self):
        p = self.cb_puerto.get()
        if not p:
            return messagebox.showwarning("Aviso", "Selecciona el puerto del programador.")
        self.cls()
        self._run(["burn-bootloader", "-p", p, "--fqbn", PLACAS[self.cb_placa.get()], "-P", "arduinoisp"])

    def abrir_serial(self):
        l = os.path.expanduser("~/.local/bin/ciberspar-serial")
        if os.path.exists(l):
            subprocess.Popen([l])

if __name__ == "__main__":
    r = tk.Tk()
    CibersparIDE(r)
    r.mainloop()
