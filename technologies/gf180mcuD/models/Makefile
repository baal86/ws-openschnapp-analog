include ../technology.mk
SIM ?= ../nd2ps_15um/sim
PYTHON ?= python

.PHONY: all clean
all:
	$(PYTHON) corners.py "$(MODEL)" "$(SIM)"

clean:
	rm -f $(shell $(PYTHON) -c 'from corners import DECKS; print(" ".join(k+".cir" for k in DECKS))')
