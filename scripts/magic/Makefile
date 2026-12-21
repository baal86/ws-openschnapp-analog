PROJECT_NAME ?= ip_pixel_array
MAGIC_RC := .magicrc

.PHONY: lvs gdslvs magic gds drc antenna klayout_drc gds2png
.DELETE_ON_ERROR:

###################################################################################
# Defaults - start commented out to prevent accidental re-running
###################################################################################

magic:
	magic -d CAIRO -rcfile $(MAGIC_RC) $(PROJECT_NAME).mag


###################################################################################
# LVS and GDS LVS targets
###################################################################################

CELL_LAYOUTS := $(filter-out $(PROJECT_NAME).mag,$(wildcard *.mag)) $(wildcard cells/*.mag)
LVS_SOURCES := $(wildcard ../xschem/lvs/*.lvs.spice) $(wildcard ../src/$(PROJECT_NAME).nl.v)

%.lvs.spice: %.mag $(CELL_LAYOUTS) tcl/extract_for_lvs.tcl .magicrc $(ARRAY_MAGICRC)
	magic -rcfile $(MAGIC_RC) -noconsole -dnull tcl/extract_for_lvs.tcl $*
	rm -f *.ext

$(PROJECT_NAME).gds.lvs.spice: ../gds/$(PROJECT_NAME).gds tcl/extract_for_lvs.tcl .magicrc $(ARRAY_MAGICRC)
	magic -rcfile $(MAGIC_RC) -noconsole -dnull tcl/extract_for_lvs.tcl $<
	mv ../gds/$(PROJECT_NAME).gds.lvs.spice .
	rm -f *.ext

%.lvs.report: %.lvs.spice $(LVS_SOURCES) tcl/lvs_netgen.tcl $(ARRAY_NETGEN_SETUP)
	netgen -batch eval "set project $* ; source tcl/lvs_netgen.tcl"
	mv lvs.report $@
	./tcl/check_lvs_report.sh $@

$(PROJECT_NAME).gds.lvs.report: $(PROJECT_NAME).gds.lvs.spice $(LVS_SOURCES) tcl/lvs_netgen.tcl $(ARRAY_NETGEN_SETUP)
	netgen -batch eval "set project $(PROJECT_NAME).gds ; source tcl/lvs_netgen.tcl"
	mv lvs.report $@
	mv ../gds/$(PROJECT_NAME).gds.fb.txt .
	./tcl/check_lvs_report.sh $@

lvs: $(PROJECT_NAME).lvs.report
	./tcl/check_lvs_report.sh $<

gdslvs: $(PROJECT_NAME).gds.lvs.report
	./tcl/check_lvs_report.sh $<



###################################################################################
# DRC and Antenna Checks
###################################################################################

antenna:
	magic -rcfile $(MAGIC_RC) -noconsole -dnull tcl/antenna.tcl $(PROJECT_NAME)
	rm -f *.ext

drc:
	magic -rcfile $(MAGIC_RC) -noconsole -dnull tcl/drc.tcl $(PROJECT_NAME)

klayout_drc: gds
	klayout -b -r "$${ARRAY_KLAYOUT_DRC:?Set ARRAY_KLAYOUT_DRC via the technology profile}" -rd input=../gds/$(PROJECT_NAME).gds -rd report=../gds/$(PROJECT_NAME).lyrdb

gds2png: gds
	klayout -b -r tcl/gds2png.py -rd gdsfile=../gds/$(PROJECT_NAME).gds -rd output=../gds/$(PROJECT_NAME).png -rd layer_props="$${ARRAY_KLAYOUT_LAYER_PROPS:?Set ARRAY_KLAYOUT_LAYER_PROPS via the technology profile}"

###################################################################################
# GDS Export
###################################################################################

../gds/$(PROJECT_NAME).gds ../lef/$(PROJECT_NAME).lef &: $(PROJECT_NAME).mag $(CELL_LAYOUTS) tcl/update_gds_lef.tcl .magicrc $(ARRAY_MAGICRC)
	mkdir -p ../gds ../lef
	magic -rcfile $(MAGIC_RC) -noconsole -dnull tcl/update_gds_lef.tcl $(PROJECT_NAME)

gds: ../gds/$(PROJECT_NAME).gds ../lef/$(PROJECT_NAME).lef

###################################################################################
# Clean target
###################################################################################

cleanlvs:
	rm -f *.fb.txt *.lvs.report *.lvs.spice *.nodes

cleangds:
	rm -f ../gds/$(PROJECT_NAME).gds
	rm -f ../lef/$(PROJECT_NAME).lef

###################################################################################
# Check primitive components
###################################################################################

checkusage:
	python tcl/check_usage.py
