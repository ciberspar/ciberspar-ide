PREFIX ?= /usr/local
BINDIR = $(PREFIX)/bin
DATADIR = $(PREFIX)/share/ciberspar-ide
APPDIR = $(PREFIX)/share/applications
ICONDIR = $(PREFIX)/share/icons/hicolor/scalable/apps

all:
	@echo "Ciberspar IDE listo para instalar (no requiere compilacion binaria)."

install:
	install -d "$(DESTDIR)$(BINDIR)" "$(DESTDIR)$(DATADIR)" "$(DESTDIR)$(APPDIR)" "$(DESTDIR)$(ICONDIR)"
	install -m 755 ciberspar_ide.py "$(DESTDIR)$(DATADIR)/ciberspar_ide.py"
	install -m 644 gestores.py "$(DESTDIR)$(DATADIR)/gestores.py"
	[ -f icon.svg ] && install -m 644 icon.svg "$(DESTDIR)$(ICONDIR)/ciberspar-ide.svg" || true
	printf '#!/bin/sh\nexec python3 "$(DATADIR)/ciberspar_ide.py" "$$@"\n' > "$(DESTDIR)$(BINDIR)/ciberspar-ide"
	chmod 755 "$(DESTDIR)$(BINDIR)/ciberspar-ide"
	printf '[Desktop Entry]\nType=Application\nName=Ciberspar IDE\nComment=IDE nativo y ultraliviano para Arduino\nExec=ciberspar-ide\nIcon=ciberspar-ide\nCategories=Development;Electronics;\n' > "$(DESTDIR)$(APPDIR)/ciberspar-ide.desktop"

uninstall:
	rm -f "$(DESTDIR)$(BINDIR)/ciberspar-ide" "$(DESTDIR)$(APPDIR)/ciberspar-ide.desktop" "$(DESTDIR)$(ICONDIR)/ciberspar-ide.svg"
	rm -rf "$(DESTDIR)$(DATADIR)"
