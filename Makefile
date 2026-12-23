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
	$(PYTHON) scripts/clean_build.py --output "$(BUILD_DIR)"

# Standalone schematic verification does not require array generation.
SIM_ROOT = $(TECHNOLOGY_ROOT)/$(or $(TECHNOLOGY),gf180mcuD)/$(or $(FAMILY),nd2ps_15um)/sim
.PHONY: verify verify-plan sim-netlist
verify verify-plan sim-netlist:
	$(MAKE) -C "$(SIM_ROOT)" $@
