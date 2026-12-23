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
.PHONY: all generate mag verilog lib prepare-eda gds lvs drc magic klayout_drc clean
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

klayout_drc: gds
	$(EDA_GEN) --eda $@

magic:
	$(EDA_GEN) --eda magic

clean:
	@if [ -f "$(BUILD_DIR)/.generator-stage.json" ]; then \
		cd "$(BUILD_DIR)" && rm -rf -- mag gds lef src lib lvs xschem \
			config.resolved.yaml manifest.json .generator-stage.json; \
	fi

# Family-local operations do not require array generation.
.PHONY: lvs-netlists parax verify verify-plan sim-netlist clean-family
lvs-netlists parax verify verify-plan sim-netlist clean-family:
	$(EDA_GEN) --family-target $@
