CONFIG ?= config.yaml
PYTHON ?= python

.PHONY: all dirs mag verilog lib gds clean lvs

all: gds verilog lib lvs

dirs:
	mkdir -p src gds lef lib

ifneq ($(abspath $(CONFIG)),$(abspath config.yaml))
.PHONY: config.yaml
config.yaml: $(CONFIG)
	cmp -s $< $@ || cp $< $@
endif


mag: config.yaml | dirs
	$(PYTHON) scripts/make_array_mag.py

verilog: config.yaml | dirs
	$(PYTHON) scripts/make_array_v.py
	$(PYTHON) scripts/make_array_nl.py

lib: config.yaml | dirs
	$(PYTHON) scripts/make_array_lib.py

gds: mag
	$(MAKE) -C mag cleangds gds

lvs: mag verilog
	$(MAKE) -C mag cleanlvs lvs

clean:
	rm -rf src gds lef lib
	rm -f mag/ip_pixel_array.mag
	$(MAKE) -C mag cleangds
ifneq ($(abspath $(CONFIG)),$(abspath config.yaml))
	rm -f config.yaml
endif
