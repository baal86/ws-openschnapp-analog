PDK ?= gf180mcuD
MODEL ?= $(PDK_ROOT)/$(PDK)/libs.tech/ngspice/sm141064.ngspice
SIM ?= ../nd2ps_15um/sim
PYTHON ?= python

.PHONY: all clean
all:
	$(PYTHON) corners.py "$(MODEL)" "$(SIM)"

clean:
	rm -f $(shell $(PYTHON) -c 'from corners import DECKS; print(" ".join(k+".cir" for k in DECKS))')
