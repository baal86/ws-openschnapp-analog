CONFIG ?= config.yaml
PYTHON ?= python
BUILD_DIR ?= build
TECHNOLOGY_ROOT ?= technologies
PROJECT_NAME ?=
GEN = $(PYTHON) scripts/generate.py --config "$(CONFIG)" --output "$(BUILD_DIR)" --technology-root "$(TECHNOLOGY_ROOT)"
EDA_GEN = $(GEN) $(if $(strip $(PROJECT_NAME)),--project-name "$(PROJECT_NAME)")

.NOTPARALLEL:
.PHONY: all generate mag verilog lib prepare-eda gds lvs gdslvs drc clean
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

gdslvs: gds
	$(EDA_GEN) --eda gdslvs

clean:
	$(PYTHON) scripts/clean_build.py --output "$(BUILD_DIR)"
