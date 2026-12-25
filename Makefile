CONFIG ?= config.yaml
PYTHON ?= python
BUILD_DIR ?= build
TECHNOLOGY_ROOT ?= technologies
PROJECT_NAME ?=
TECHNOLOGY ?=
FAMILY ?=
GEN = $(PYTHON) scripts/generate.py \
	--config "$(CONFIG)" --output "$(BUILD_DIR)" --technology-root "$(TECHNOLOGY_ROOT)" \
	$(if $(strip $(PROJECT_NAME)),--project-name "$(PROJECT_NAME)") \
	$(if $(strip $(TECHNOLOGY)),--technology "$(TECHNOLOGY)") \
	$(if $(strip $(FAMILY)),--family "$(FAMILY)")

.NOTPARALLEL:
.PHONY: all generate mag verilog lib prepare gds lvs drc magic klayout_drc clean
all: gds lvs verify

generate: prepare

.PHONY: test-rnm
test-rnm: generate
	@test -z "$(PROJECT_NAME)" || { echo "test-rnm requires an array configuration"; exit 1; }
	@grep -q '"rnm/' "$(BUILD_DIR)/manifest.json" || { echo "Missing RNM for this topology. Run make rnm-calibrate for the family."; exit 1; }
	name=$$($(PYTHON) -c 'import json, sys; print(json.load(sys.stdin)["config"]["name"])' < "$(BUILD_DIR)/manifest.json") && \
		cd "$(BUILD_DIR)/rnm" && \
		verilator --binary --timing --top-module tb "$$name.rnm.sv" "$$name.rnm_tb.sv" && ./obj_dir/Vtb

mag:
	$(GEN) --views mag

verilog:
	$(GEN) --views v nl

lib:
	$(GEN) --views lib

prepare:
	$(GEN)

gds lvs drc: prepare
	$(GEN) --eda $@

klayout_drc: gds
	$(GEN) --eda $@

magic:
	$(GEN) --eda magic

clean:
	@if [ -d "$(BUILD_DIR)" ]; then \
		cd "$(BUILD_DIR)" && rm -rf -- mag gds lef src lib lvs xschem rnm \
			config.resolved.yaml manifest.json .generator-stage.json; \
	fi

# Family-local operations do not require array generation.
.PHONY: lvs-netlists parax rnm-calibrate verify verify-plan verify-view sim-netlist clean-family
lvs-netlists parax rnm-calibrate verify verify-plan verify-view sim-netlist clean-family:
	$(GEN) --family-target $@
