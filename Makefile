CONFIG ?=
PYTHON ?= python

.PHONY: all dirs mag verilog lib gds clean lvs

all: gds verilog lib lvs

dirs:
	mkdir -p src gds lef lib

# copy the config in only when a source is given and it is newer
ifneq ($(CONFIG),)
config.yaml: $(CONFIG)
	cp $< $@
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
ifneq ($(CONFIG),)
	rm -f config.yaml
endif
