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
.PHONY: all generate prepare mag verilog lib magic clean
all: gds lvs verify

generate: prepare
prepare:
	$(GEN)

mag:
	$(GEN) --views mag

verilog:
	$(GEN) --views v nl

lib:
	$(GEN) --views lib

# Use a private, per-invocation include. Keep stdin available to interactive Magic.
run = set -e; settings=$$(mktemp); trap 'rm -f "$$settings"' EXIT; \
	$(GEN) --settings $(1) > "$$settings"; \
	$(MAKE) -f "$$settings" -f scripts/eda/targets.mk $(2)

# One generation for a multi-goal request such as test-rnm lvs drc.
layout_targets := test-rnm gds lvs drc klayout_drc
goals := $(or $(MAKECMDGOALS),all)
requested := $(filter $(layout_targets),$(patsubst all,gds lvs,$(goals)))

.PHONY: $(layout_targets) layout
$(layout_targets): layout
layout:
	@$(call run,layout,$(requested))

magic:
	@$(call run,editor,$@)

clean:
	@if [ -d "$(BUILD_DIR)" ]; then \
		cd "$(BUILD_DIR)" && rm -rf -- mag gds lef src lib lvs xschem rnm \
			config.resolved.yaml manifest.json .generator-stage.json; \
	fi

# Family-local operations do not require array generation.
.PHONY: lvs-netlists parax rnm-calibrate verify verify-plan verify-view sim-netlist clean-family
lvs-netlists parax rnm-calibrate verify verify-plan verify-view sim-netlist clean-family:
	@$(call run,family,$@)
