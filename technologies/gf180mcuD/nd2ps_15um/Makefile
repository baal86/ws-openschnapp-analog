# Family-specific settings; common rules live in scripts/family.mk.
PDK ?= gf180mcuD
SCRIPTS_DIR := $(abspath ../../../scripts)
LVS_EXTRA := lvs/ip_column_switch_first.lvs.spice

include $(SCRIPTS_DIR)/family.mk

# The layout uses a custom photodiode area for these two LVS references.
lvs/ip_pixel_nd2ps.lvs.spice lvs/ip_pixel_nd2ps_dummy.lvs.spice: LVS_FILTER = sed "s/area='13.5u \* 13.5u '/area=0.16125n/"

# Both column-switch layouts share one schematic.
lvs/ip_column_switch_first.lvs.spice: lvs/ip_column_switch.lvs.spice
	sed 's/ip_column_switch/ip_column_switch_first/g' "$<" > "$@.tmp"
	mv "$@.tmp" "$@"

# The pixel bench biases both columns with the schematic current mirror.
pixel_nd2ps: $(call schematic,current_source)
