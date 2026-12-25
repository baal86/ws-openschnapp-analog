PROJECT_NAME ?= ip_pixel_array
MAGIC_RC := .magicrc

.PHONY: lvs magic gds drc antenna klayout_drc
.DELETE_ON_ERROR:

###################################################################################
# Defaults - start commented out to prevent accidental re-running
###################################################################################

magic: $(PROJECT_NAME).mag .magicrc $(ARRAY_MAGICRC)
	magic -d CAIRO -rcfile $(MAGIC_RC) $(PROJECT_NAME).mag


###################################################################################
# LVS and GDS LVS targets
###################################################################################

CELL_LAYOUTS := $(filter-out $(PROJECT_NAME).mag,$(wildcard *.mag)) $(wildcard cells/*.mag)
LVS_SOURCES := $(wildcard ../lvs/*.lvs.spice) $(wildcard ../src/$(PROJECT_NAME).nl.v)

%.lvs.spice: %.mag $(CELL_LAYOUTS) tcl/extract_for_lvs.tcl .magicrc $(ARRAY_MAGICRC)
	magic -rcfile $(MAGIC_RC) -noconsole -dnull tcl/extract_for_lvs.tcl $*
	test -s "$@"
	rm -f *.ext

%.lvs.report: %.lvs.spice $(LVS_SOURCES) tcl/lvs_netgen.tcl $(ARRAY_NETGEN_SETUP)
	rm -f lvs.report
	netgen -batch eval "set project $* ; source tcl/lvs_netgen.tcl"
	mv lvs.report $@

lvs: $(PROJECT_NAME).lvs.report
	./tcl/check_lvs_report.sh $<


###################################################################################
# DRC and Antenna Checks
###################################################################################

antenna:
	magic -rcfile $(MAGIC_RC) -noconsole -dnull tcl/antenna.tcl $(PROJECT_NAME)
	rm -f *.ext

drc: $(PROJECT_NAME).mag .magicrc $(ARRAY_MAGICRC) tcl/drc.tcl
	magic -rcfile $(MAGIC_RC) -noconsole -dnull tcl/drc.tcl $(PROJECT_NAME) > drc.log 2>&1 || { cat drc.log; exit 1; }
	cat drc.log
	grep -Fxq "Magic DRC: $(PROJECT_NAME) 0 rule groups" drc.log

klayout_drc: gds $(ARRAY_KLAYOUT_DRC)
	klayout -b -r "$${ARRAY_KLAYOUT_DRC:?Set ARRAY_KLAYOUT_DRC via the technology profile}" -rd input=../gds/$(PROJECT_NAME).gds -rd report=../gds/$(PROJECT_NAME).lyrdb

###################################################################################
# GDS Export
###################################################################################

../gds/$(PROJECT_NAME).gds ../lef/$(PROJECT_NAME).lef &: $(PROJECT_NAME).mag $(CELL_LAYOUTS) tcl/update_gds_lef.tcl .magicrc $(ARRAY_MAGICRC)
	mkdir -p ../gds ../lef
	magic -rcfile $(MAGIC_RC) -noconsole -dnull tcl/update_gds_lef.tcl $(PROJECT_NAME)
	test -s ../gds/$(PROJECT_NAME).gds && test -s ../lef/$(PROJECT_NAME).lef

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
