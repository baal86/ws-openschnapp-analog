CONFIG ?= config.yaml
PYTHON ?= python
BUILD_DIR ?= build
TECHNOLOGY_ROOT ?= technologies
PROJECT_NAME ?=
TECHNOLOGY ?=
FAMILY ?=
GEN = $(PYTHON) scripts/generate.py --config "$(CONFIG)" --output "$(BUILD_DIR)" --technology-root "$(TECHNOLOGY_ROOT)"
EDA_GEN = $(GEN) $(if $(strip $(PROJECT_NAME)),--project-name "$(PROJECT_NAME)") $(if $(strip $(TECHNOLOGY)),--technology "$(TECHNOLOGY)") $(if $(strip $(FAMILY)),--family "$(FAMILY)")

.NOTPARALLEL:
.PHONY: all generate mag verilog lib prepare-eda gds lvs gdslvs drc magic klayout_drc gds2png clean
all: gds lvs

generate:
	$(GEN)

mag:
	$(GEN) --views mag

verilog:
	$(GEN) --views v nl

lib:
	$(GEN) --views lib

prepare-eda:
	$(EDA_GEN)

gds lvs drc: prepare-eda
	$(EDA_GEN) --eda $@

gdslvs klayout_drc gds2png: gds
	$(EDA_GEN) --eda $@

magic:
	$(EDA_GEN) --eda magic

clean:
	$(PYTHON) scripts/clean_build.py --output "$(BUILD_DIR)"
