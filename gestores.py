#!/usr/bin/env python3
import os, json, subprocess, threading
import tkinter as tk
from tkinter import ttk, messagebox

BG_APP = "#EFF3F6"
BG_CARD = "#FFFFFF"
TEAL = "#00878F"
TEAL_BG = "#E6F4F5"
BORDER = "#D5DDE5"
TXT = "#0F172A"
MUTED = "#64748B"

URLS_RAPIDAS = {
    "ESP32 (Espressif)": "https://github.io",
    "Raspberry Pi Pico / RP2040 / RP2350": "https://github.com",
    "STM32 (STMicroelectronics)": "https://github.com",
}

class VentanaGestorLibrerias(tk.Toplevel):
    def __init__(self, parent, cli_bin, log_callback):
        super().__init__(parent)
        self.title("Gestor de Librerias - Ciberspar IDE")
        self.geometry("760x520")
        self.configure(bg=BG_APP)
        self.cli = cli_bin
        self.log = log_callback
        self.instaladas = {}

        top = tk.Frame(self, bg=BG_CARD, padx=14, pady=10, highlightbackground=BORDER, highlightthickness=1)
        top.pack(fill="x")
        tk.Label(top, text="Buscar libreria:", bg=BG_CARD, fg=TXT, font=("Sans", 9, "bold")).pack(side="left")
        self.ent_q = tk.Entry(top, bg=BG_APP, fg=TXT, font=("Sans", 10), relief="flat", width=32)
        self.ent_q.pack(side="left", padx=8, ipady=4)
        self.ent_q.bind("<Return>", lambda e: self.buscar())

        tk.Button(top, text="Buscar", bg=TEAL, fg="white", font=("Sans", 9, "bold"), relief="flat", padx=12, pady=4, command=self.buscar).pack(side="left", padx=3)
        tk.Button(top, text="Ver Instaladas", bg="#E2E8F0", fg=TXT, font=("Sans", 9), relief="flat", padx=10, pady=4, command=self.cargar_instaladas).pack(side="left", padx=3)
        tk.Button(top, text="Actualizar Todo", bg=TEAL_BG, fg=TEAL, font=("Sans", 9, "bold"), relief="flat", padx=10, pady=4, command=self.actualizar_todas).pack(side="right")

        mid = tk.Frame(self, bg=BG_APP, padx=14, pady=10)
        mid.pack(fill="both", expand=True)

        cols = ("nombre", "version", "autor", "estado")
        self.tree = ttk.Treeview(mid, columns=cols, show="headings", height=15)
        self.tree.heading("nombre", text="Libreria")
        self.tree.heading("version", text="Ultima Version")
        self.tree.heading("autor", text="Autor")
        self.tree.heading("estado", text="Estado")
        self.tree.column("nombre", width=230)
        self.tree.column("version", width=110, anchor="center")
        self.tree.column("autor", width=210)
        self.tree.column("estado", width=130, anchor="center")

        sb = ttk.Scrollbar(mid, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        bot = tk.Frame(self, bg=BG_CARD, padx=14, pady=10, highlightbackground=BORDER, highlightthickness=1)
        bot.pack(fill="x")
        self.lbl_info = tk.Label(bot, text="Listo.", bg=BG_CARD, fg=MUTED, font=("Sans", 9))
        self.lbl_info.pack(side="left")

        tk.Button(bot, text="Desinstalar", bg="#FEE2E2", fg="#DC2626", font=("Sans", 9, "bold"), relief="flat", padx=12, pady=5, command=self.desinstalar).pack(side="right", padx=4)
        tk.Button(bot, text="Instalar Seleccionada", bg=TEAL, fg="white", font=("Sans", 9, "bold"), relief="flat", padx=14, pady=5, command=self.instalar).pack(side="right", padx=4)

        self.cargar_instaladas()

    def _obtener_mapa_instaladas(self):
        try:
            res = subprocess.check_output([self.cli, "lib", "list", "--format", "json"], text=True)
            data = json.loads(res)
            libs = data.get("installed_libraries", data) if isinstance(data, dict) else data
            mapa = {}
            for item in libs:
                lib = item.get("library", item)
                mapa[lib.get("name", "")] = lib.get("version", "?")
            return mapa
        except Exception:
            return {}

    def cargar_instaladas(self):
        self.lbl_info.config(text="Cargando librerias instaladas...")
        def t():
            self.instaladas = self._obtener_mapa_instaladas()
            def ui():
                self.tree.delete(*self.tree.get_children())
                for nom, ver in sorted(self.instaladas.items()):
                    self.tree.insert("", "end", values=(nom, ver, "Local", f"Instalada ({ver})"))
                self.lbl_info.config(text=f"{len(self.instaladas)} librerias instaladas.")
            self.after(0, ui)
        threading.Thread(target=t, daemon=True).start()

    def buscar(self):
        q = self.ent_q.get().strip()
        if not q: return self.cargar_instaladas()
        self.lbl_info.config(text=f"Buscando '{q}' en indice oficial...")
        def t():
            self.instaladas = self._obtener_mapa_instaladas()
            try:
                res = subprocess.check_output([self.cli, "lib", "search", q, "--format", "json"], text=True)
                data = json.loads(res)
                libs = data.get("libraries", [])
                def ui():
                    self.tree.delete(*self.tree.get_children())
                    for lib in libs[:80]:
                        nom = lib.get("name", "")
                        rel = lib.get("latest", {})
                        ver = rel.get("version", "?")
                        aut = rel.get("author", "Comunidad")[:30]
                        est = f"Instalada ({self.instaladas[nom]})" if nom in self.instaladas else "Disponible"
                        self.tree.insert("", "end", values=(nom, ver, aut, est))
                    self.lbl_info.config(text=f"Mostrando {min(len(libs), 80)} resultados para '{q}'.")
                self.after(0, ui)
            except Exception as e:
                self.after(0, lambda: self.lbl_info.config(text=f"Error buscando: {e}"))
        threading.Thread(target=t, daemon=True).start()

    def _accion_cli(self, args, msg):
        self.lbl_info.config(text=msg)
        def t():
            p = subprocess.Popen([self.cli] + args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for l in p.stdout: self.after(0, self.log, l.rstrip())
            p.wait()
            self.after(0, self.cargar_instaladas)
        threading.Thread(target=t, daemon=True).start()

    def instalar(self):
        sel = self.tree.selection()
        if not sel: return messagebox.showinfo("Aviso", "Selecciona una libreria de la lista.")
        nom = self.tree.item(sel[0])["values"][0]
        self._accion_cli(["lib", "install", str(nom)], f"Instalando {nom}...")

    def desinstalar(self):
        sel = self.tree.selection()
        if not sel: return
        nom = self.tree.item(sel[0])["values"][0]
        self._accion_cli(["lib", "uninstall", str(nom)], f"Desinstalando {nom}...")

    def actualizar_todas(self):
        self._accion_cli(["lib", "upgrade"], "Actualizando todas las librerias...")


class VentanaGestorPlacas(tk.Toplevel):
    def __init__(self, parent, cli_bin, log_callback):
        super().__init__(parent)
        self.title("Gestor de Placas (Boards Manager) - Ciberspar IDE")
        self.geometry("760x530")
        self.configure(bg=BG_APP)
        self.cli = cli_bin
        self.log = log_callback

        # Panel de URLs rápidas de placas populares
        urls_box = tk.Frame(self, bg=BG_CARD, padx=14, pady=8, highlightbackground=BORDER, highlightthickness=1)
        urls_box.pack(fill="x")
        tk.Label(urls_box, text="Agregar soporte con 1 clic:", bg=BG_CARD, fg=MUTED, font=("Sans", 8, "bold")).pack(side="left", padx=(0, 8))
        for nom, url in URLS_RAPIDAS.items():
            tk.Button(urls_box, text=f"+ {nom.split()[0]}", bg=TEAL_BG, fg=TEAL, font=("Sans", 8, "bold"), relief="flat", padx=8, pady=3,
                      command=lambda u=url, n=nom: self.agregar_url(u, n)).pack(side="left", padx=3)

        top = tk.Frame(self, bg=BG_APP, padx=14, pady=8)
        top.pack(fill="x")
        tk.Label(top, text="Buscar placa o arquitectura:", bg=BG_APP, fg=TXT, font=("Sans", 9, "bold")).pack(side="left")
        self.ent_q = tk.Entry(top, bg=BG_CARD, fg=TXT, font=("Sans", 10), relief="flat", width=30)
        self.ent_q.pack(side="left", padx=8, ipady=4)
        self.ent_q.bind("<Return>", lambda e: self.buscar())
        tk.Button(top, text="Buscar Nucleos", bg=TEAL, fg="white", font=("Sans", 9, "bold"), relief="flat", padx=12, pady=4, command=self.buscar).pack(side="left", padx=3)

        mid = tk.Frame(self, bg=BG_APP, padx=14, pady=4)
        mid.pack(fill="both", expand=True)

        cols = ("id", "nombre", "version", "estado")
        self.tree = ttk.Treeview(mid, columns=cols, show="headings", height=14)
        self.tree.heading("id", text="ID del Nucleo (Core)")
        self.tree.heading("nombre", text="Plataforma / Placas")
        self.tree.heading("version", text="Version")
        self.tree.heading("estado", text="Estado")
        self.tree.column("id", width=180)
        self.tree.column("nombre", width=320)
        self.tree.column("version", width=95, anchor="center")
        self.tree.column("estado", width=120, anchor="center")
        self.tree.pack(fill="both", expand=True)

        bot = tk.Frame(self, bg=BG_CARD, padx=14, pady=10, highlightbackground=BORDER, highlightthickness=1)
        bot.pack(fill="x")
        self.lbl_st = tk.Label(bot, text="Listo.", bg=BG_CARD, fg=MUTED, font=("Sans", 9))
        self.lbl_st.pack(side="left")
        tk.Button(bot, text="Desinstalar", bg="#FEE2E2", fg="#DC2626", font=("Sans", 9, "bold"), relief="flat", padx=12, pady=5, command=self.desinstalar).pack(side="right", padx=4)
        self.buscar()

    def agregar_url(self, url, nombre):
        self.lbl_st.config(text=f"Agregando indice de {nombre} y actualizando...")
        def t():
            subprocess.call([self.cli, "config", "add", "board_manager.additional_urls", url])
            p = subprocess.Popen([self.cli, "core", "update-index"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for l in p.stdout:
                self.after(0, self.log, l.rstrip())
            p.wait()
            self.after(0, self.buscar)
        threading.Thread(target=t, daemon=True).start()

    def buscar(self):
        q = self.ent_q.get().strip()
        self.lbl_st.config(text="Consultando plataformas...")
        def t():
            try:
                cmd = [self.cli, "core", "search", "--format", "json"] + ([q] if q else [])
                res = subprocess.check_output(cmd, text=True)
                data = json.loads(res)
                plats = data.get("platforms", data) if isinstance(data, dict) else data
                def ui():
                    self.tree.delete(*self.tree.get_children())
                    for p in plats:
                        pid = p.get("id", "")
                        rel = p.get("releases", {})
                        ult_v = p.get("latest_version", "")
                        nom = rel.get(ult_v, {}).get("name", pid) if isinstance(rel, dict) else pid
                        inst = p.get("installed_version", "")
                        est = f"Instalada ({inst})" if inst else "Disponible"
                        self.tree.insert("", "end", values=(pid, nom, ult_v, est))
                    self.lbl_st.config(text=f"{len(plats)} plataformas encontradas.")
                self.after(0, ui)
            except Exception as e:
                self.after(0, lambda: self.lbl_st.config(text=f"Error: {e}"))
        threading.Thread(target=t, daemon=True).start()

    def instalar(self):
        sel = self.tree.selection()
        if not sel: return
        pid = self.tree.item(sel[0])["values"][0]
        self.lbl_st.config(text=f"Instalando {pid} (puede tardar un minuto)...")
        def t():
            p = subprocess.Popen([self.cli, "core", "install", str(pid)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for l in p.stdout:
                self.after(0, self.log, l.rstrip())
            p.wait()
            self.after(0, self.buscar)
        threading.Thread(target=t, daemon=True).start()

    def desinstalar(self):
        sel = self.tree.selection()
        if not sel: return
        pid = self.tree.item(sel[0])["values"][0]
        self.lbl_st.config(text=f"Desinstalando {pid}...")
        def t():
            subprocess.call([self.cli, "core", "uninstall", str(pid)])
            self.after(0, self.buscar)
        threading.Thread(target=t, daemon=True).start()


class VentanaGestorEjemplos(tk.Toplevel):
    def __init__(self, parent, ejemplos_base, cargar_callback):
        super().__init__(parent)
        self.title("Biblioteca de Ejemplos - Ciberspar IDE")
        self.geometry("920x560")
        self.configure(bg=BG_APP)
        self.cargar_cb = cargar_callback
        self.rutas = {}
        self.sel_actual = None

        st = ttk.Style(self)
        st.theme_use("clam")
        st.configure("Ej.Treeview", rowheight=32, font=("Sans", 10), background="#FFFFFF", fieldbackground="#FFFFFF", foreground="#0F172A", borderwidth=0)
        st.map("Ej.Treeview", background=[("selected", "#E6F4F5")], foreground=[("selected", "#00878F")])

        hdr = tk.Frame(self, bg=BG_CARD, padx=18, pady=12, highlightbackground=BORDER, highlightthickness=1)
        hdr.pack(fill="x")
        tk.Label(hdr, text="📚 Biblioteca de Ejemplos", bg=BG_CARD, fg=TEAL, font=("Sans", 11, "bold")).pack(side="left", padx=(0, 16))
        tk.Label(hdr, text="Buscar:", bg=BG_CARD, fg=MUTED, font=("Sans", 9, "bold")).pack(side="left")
        self.ent_b = tk.Entry(hdr, bg=BG_APP, fg=TXT, font=("Sans", 10), relief="flat", width=32)
        self.ent_b.pack(side="left", padx=8, ipady=5)
        self.ent_b.bind("<KeyRelease>", lambda e: self.poblar(self.ent_b.get().lower()))

        self.btn_abrir = tk.Button(hdr, text="✨ Abrir en Editor", bg=TEAL, fg="white", font=("Sans", 9, "bold"), relief="flat", padx=14, pady=5, cursor="hand2", command=self._abrir_sel)
        self.btn_abrir.pack(side="right")

        cuerpo = tk.Frame(self, bg=BG_APP, padx=16, pady=14)
        cuerpo.pack(fill="both", expand=True)

        # Columna Izquierda: Lista ordenada
        izq = tk.Frame(cuerpo, bg=BG_CARD, padx=6, pady=6, highlightbackground=BORDER, highlightthickness=1)
        izq.pack(side="left", fill="both", expand=True, padx=(0, 12))

        self.tree = ttk.Treeview(izq, show="tree", style="Ej.Treeview")
        sb = ttk.Scrollbar(izq, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        # Columna Derecha: Vista previa del código
        der = tk.Frame(cuerpo, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1, width=380)
        der.pack(side="right", fill="both")
        der.pack_propagate(False)
        tk.Label(der, text="VISTA PREVIA DEL CODIGO", bg="#F8FAFC", fg=MUTED, font=("Sans", 8, "bold"), pady=7, padx=12, anchor="w").pack(fill="x")
        self.prev = tk.Text(der, bg=BG_CARD, fg="#334155", font=("Monospace", 9), relief="flat", padx=12, pady=10, state="disabled")
        self.prev.pack(fill="both", expand=True)

        self.plantillas = {
            "Reloj y Pantallas -> Pantalla OLED Mini I2C": "#include <Wire.h>\n#include <U8g2lib.h>\nU8G2_SSD1306_64X32_1F_1_HW_I2C u8g2(U8G2_R0, U8X8_PIN_NONE);\nvoid setup() { u8g2.begin(); }\nvoid loop() {\n  u8g2.firstPage();\n  do {\n    u8g2.setFont(u8g2_font_7x14B_tr);\n    u8g2.drawStr(2, 20, \"HOLA OLED\");\n  } while (u8g2.nextPage());\n  delay(1000);\n}\n",
            "Reloj y Pantallas -> LCD 16x2 con Chip 74HC595": "const int DAT=11, LAT=10, CLK=13;\nvoid send595(byte v){ digitalWrite(LAT,LOW); shiftOut(DAT,CLK,MSBFIRST,v); digitalWrite(LAT,HIGH); }\nvoid setup(){ pinMode(DAT,OUTPUT); pinMode(LAT,OUTPUT); pinMode(CLK,OUTPUT); }\nvoid loop(){ send595(0xFF); delay(500); send595(0x00); delay(500); }\n",
            "Monitoreo Ambiental -> Sensor DHT11": "#include <DHT.h>\nDHT dht(3, DHT11);\nvoid setup() { Serial.begin(9600); dht.begin(); }\nvoid loop() {\n  float t = dht.readTemperature();\n  if (!isnan(t)) { Serial.print(\"Temp: \"); Serial.println(t); }\n  delay(2000);\n}\n",
            "Robotica -> Servomotor SG90 Barrido": "#include <Servo.h>\nServo s;\nvoid setup() { s.attach(9); }\nvoid loop() {\n  for(int a=0; a<=180; a+=5){ s.write(a); delay(20); }\n  for(int a=180; a>=0; a-=5){ s.write(a); delay(20); }\n}\n",
            "Seguridad -> Sensor Ultrasonico HC-SR04": "const int TRIG=9, ECHO=10;\nvoid setup(){ Serial.begin(9600); pinMode(TRIG,OUTPUT); pinMode(ECHO,INPUT); }\nvoid loop(){\n  digitalWrite(TRIG,LOW); delayMicroseconds(2);\n  digitalWrite(TRIG,HIGH); delayMicroseconds(10); digitalWrite(TRIG,LOW);\n  long cm = pulseIn(ECHO,HIGH) * 0.034 / 2;\n  Serial.print(\"Distancia cm: \"); Serial.println(cm); delay(200);\n}\n",
            "Audio y Juegos -> Melodia Buzzer Pin 9": "int notas[] = {262, 294, 330, 349, 392, 440, 494, 523};\nvoid setup() {\n  for(int i=0; i<8; i++){ tone(9, notas[i], 200); delay(250); }\n}\nvoid loop() {}\n",
            "Telemetria -> Puente Serie Bidireccional": "void setup(){ Serial.begin(9600); pinMode(LED_BUILTIN, OUTPUT); }\nvoid loop(){\n  if(Serial.available()){\n    String cmd = Serial.readStringUntil('\\n'); cmd.trim();\n    if(cmd == \"ON\") digitalWrite(LED_BUILTIN, HIGH);\n    if(cmd == \"OFF\") digitalWrite(LED_BUILTIN, LOW);\n    Serial.println(\"ACK: \" + cmd);\n  }\n}\n"
        }

        self.poblar("")
        self.tree.bind("<<TreeviewSelect>>", self._al_seleccionar)
        self.tree.bind("<Double-1>", lambda e: self._abrir_sel())

    def poblar(self, filtro):
        self.tree.delete(*self.tree.get_children())
        self.rutas.clear()

        n_prac = self.tree.insert("", "end", text="  📁  Aplicaciones Practicas Ciberspar", open=True)
        for nom, cod in self.plantillas.items():
            if not filtro or filtro in nom.lower():
                nid = self.tree.insert(n_prac, "end", text=f"      📄  {nom}")
                self.rutas[nid] = ("texto", nom.split("-> ")[-1], cod)

        of_dir = os.path.expanduser("~/.local/share/ciberspar-ide/ejemplos-oficiales/examples")
        if os.path.isdir(of_dir):
            n_of = self.tree.insert("", "end", text="  📁  Ejemplos Oficiales Arduino (01 - 11)", open=True)
            for cat in sorted(os.listdir(of_dir)):
                cat_p = os.path.join(of_dir, cat)
                if not os.path.isdir(cat_p): continue
                n_cat = None
                for root_d, _, files in os.walk(cat_p):
                    for f in sorted(files):
                        if f.endswith(".ino") and (not filtro or filtro in f.lower() or filtro in cat.lower()):
                            if n_cat is None:
                                n_cat = self.tree.insert(n_of, "end", text=f"      📂  {cat}", open=bool(filtro))
                            nid = self.tree.insert(n_cat, "end", text=f"            📄  {f}")
                            self.rutas[nid] = ("archivo", f, os.path.join(root_d, f))

        libs_dir = os.path.expanduser("~/Arduino/libraries")
        if os.path.isdir(libs_dir):
            n_libs = self.tree.insert("", "end", text="  📁  Ejemplos de Librerias Instaladas", open=bool(filtro))
            for lib_nom in sorted(os.listdir(libs_dir)):
                ej_dir = os.path.join(libs_dir, lib_nom, "examples")
                if not os.path.isdir(ej_dir): continue
                n_lib = None
                for root_d, _, files in os.walk(ej_dir):
                    for f in sorted(files):
                        if f.endswith(".ino") and (not filtro or filtro in f.lower() or filtro in lib_nom.lower()):
                            if n_lib is None:
                                n_lib = self.tree.insert(n_libs, "end", text=f"      📂  {lib_nom}", open=bool(filtro))
                            nid = self.tree.insert(n_lib, "end", text=f"            📄  {f}")
                            self.rutas[nid] = ("archivo", f, os.path.join(root_d, f))

    def _al_seleccionar(self, e):
        sel = self.tree.selection()
        if not sel or sel[0] not in self.rutas: return
        self.sel_actual = self.rutas[sel[0]]
        tipo, nom, dato = self.sel_actual
        cod = dato if tipo == "texto" else open(dato, encoding="utf-8", errors="replace").read()
        self.prev.config(state="normal")
        self.prev.delete("1.0", "end")
        self.prev.insert("1.0", cod)
        self.prev.config(state="disabled")

    def _abrir_sel(self):
        if not self.sel_actual: return
        tipo, nom, dato = self.sel_actual
        cod = dato if tipo == "texto" else open(dato, encoding="utf-8", errors="replace").read()
        self.cargar_cb(nom, cod)
        self.destroy()
