CONFIG ?= config.yaml
PYTHON ?= python
BUILD_DIR ?= .
TECHNOLOGY_ROOT ?= technologies
GEN = $(PYTHON) scripts/generate.py --config "$(CONFIG)" --output "$(BUILD_DIR)" --technology-root "$(TECHNOLOGY_ROOT)"

.NOTPARALLEL:
.PHONY: all generate mag verilog lib gds lvs gdslvs drc clean test
all: gds lvs

generate:
	$(GEN)

mag:
	$(GEN) --views mag

verilog:
	$(GEN) --views v nl

lib:
	$(GEN) --views lib

gds lvs drc: generate
	$(GEN) --eda $@

gdslvs: gds
	$(GEN) --eda gdslvs

test:
	$(PYTHON) -m unittest discover -s tests -v

clean:
	$(PYTHON) scripts/clean_build.py --output "$(BUILD_DIR)" --config "$(CONFIG)" --technology-root "$(TECHNOLOGY_ROOT)"
