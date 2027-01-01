# Ciberspar IDE

IDE nativo y ultraliviano para **Arduino, ESP32, Raspberry Pi Pico y STM32** basado en `arduino-cli`, con colores de sintaxis C++, biblioteca completa de ejemplos con vista previa, gestor gráfico de librerías y placas, quemador de bootloader y **Ciberspar Serial Studio** integrado.

## Descargas Multiplataforma (Releases)
* **Windows:** Instalador con selector de carpeta (`Ciberspar-IDE-Windows-Setup.exe`) y versión portátil (`Ciberspar-IDE-Windows-Portable.zip`).
* **macOS:** Imagen de disco portátil (`Ciberspar-IDE-macOS.dmg`).
* **Linux:** Paquetes nativos (`ciberspar-ide_1.0.0_amd64.deb`, `ciberspar-ide-1.0.0.rpm`) y binario portátil (`Ciberspar-IDE-x86_64.AppImage`).

## Instalación desde Código Fuente (Gentoo, Arch, Void u otras distros Linux)
Requisitos: `python3`, `tkinter`, `pyserial` y `arduino-cli`.

```bash
git clone https://github.com
cd ciberspar-ide
sudo make install
```
*(En Gentoo asegúrate de tener habilitada la USE flag `tk` en `dev-lang/python` e instalado `dev-python/pyserial`).*
