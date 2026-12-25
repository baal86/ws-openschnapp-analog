# Family-specific settings; common rules live in scripts/eda/family.mk.
include ../technology.mk
SCRIPTS_DIR := $(abspath ../../../scripts)
LVS_EXTRA := lvs/ip_column_switch_first.lvs.spice

include $(SCRIPTS_DIR)/eda/family.mk

# The 3T corner removes 7 x 3 um from the 13.5 um square. Perimeter stays 54 um.
# Both exports include the diode in the dummy's nested pixel definition.
pixel_sim := $(call schematic,pixel_nd2ps) $(call schematic,pixel_nd2ps_dummy)
$(pixel_sim): SIM_FILTER = awk -v simulation=1 -f pixel_area.awk
lvs/ip_pixel_nd2ps.lvs.spice lvs/ip_pixel_nd2ps_dummy.lvs.spice: LVS_FILTER = awk -f pixel_area.awk
$(pixel_sim) lvs/ip_pixel_nd2ps.lvs.spice lvs/ip_pixel_nd2ps_dummy.lvs.spice: pixel_area.awk

# Both column-switch layouts share one schematic.
lvs/ip_column_switch_first.lvs.spice: lvs/ip_column_switch.lvs.spice
	sed 's/ip_column_switch/ip_column_switch_first/g' "$<" > "$@.tmp"
	mv "$@.tmp" "$@"

# The pixel bench biases both columns with the schematic current mirror.
pixel_nd2ps: $(call schematic,current_source)

# The switch drives a matching-view signal processor in the readout bench.
column_switch: $(foreach v,$(views),$(call $(v),sigproc) $(call $(v),current_source) $(call $(v),pixel_nd2ps))

.PHONY: rnm-calibrate
rnm-calibrate: models $(foreach cell,column_switch sigproc current_source pixel_nd2ps,$(call parax,$(cell)))
	PYTHONPATH="$(SCRIPTS_DIR):$$PYTHONPATH" $(PYTHON) calibrate_rnm.py
