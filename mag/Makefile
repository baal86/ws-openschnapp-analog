PROJECT_NAME ?= ip_pixel_column_w
MAGIC_RC := .magicrc

.PHONY: lvs magic gds

###################################################################################
# Defaults - start commented out to prevent accidental re-running
###################################################################################

magic:
	magic -d CAIRO -rcfile $(MAGIC_RC) $(PROJECT_NAME).mag


###################################################################################
# LVS and GDS LVS targets
###################################################################################

%.lvs.spice: %.mag
	magic -rcfile $(MAGIC_RC) -noconsole -dnull tcl/extract_for_lvs.tcl $*
	rm -f *.ext

$(PROJECT_NAME).gds.lvs.spice: ../gds/$(PROJECT_NAME).gds
	magic -rcfile $(MAGIC_RC) -noconsole -dnull tcl/extract_for_lvs.tcl $<
	mv ../gds/$(PROJECT_NAME).gds.lvs.spice .
	rm -f *.ext

%.lvs.report: %.lvs.spice
	netgen -batch eval "set project $* ; source tcl/lvs_netgen.tcl"
	mv lvs.report $@
	./tcl/check_lvs_report.sh $@

$(PROJECT_NAME).gds.lvs.report: $(PROJECT_NAME).gds.lvs.spice
	netgen -batch eval "set project $(PROJECT_NAME).gds ; source tcl/lvs_netgen.tcl"
	mv lvs.report $@
	mv ../gds/$(PROJECT_NAME).gds.fb.txt .
	./tcl/check_lvs_report.sh $@

lvs: $(PROJECT_NAME).lvs.report

gdslvs: $(PROJECT_NAME).gds.lvs.report



###################################################################################
# DRC and Antenna Checks
###################################################################################

antenna:
	magic -rcfile $(MAGIC_RC) -noconsole -dnull tcl/antenna.tcl $(PROJECT_NAME)
	rm -f *.ext

drc:
	magic -rcfile $(MAGIC_RC) -noconsole -dnull tcl/drc.tcl $(PROJECT_NAME)

klayout_drc:
	klayout -b -r $(PDK_ROOT)/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc -rd input=../gds/$(PROJECT_NAME).gds -rd report=../gds/$(PROJECT_NAME).lyrdb

klayout_density:
	klayout -b -r tcl/check_density.py -rd gdsfile=../gds/tt_um_baal86_openschnapp.gds

###################################################################################
# GDS Export
###################################################################################

../gds/$(PROJECT_NAME).gds:
	mkdir -p ../gds ../lef
	magic -rcfile $(MAGIC_RC) -noconsole -dnull tcl/update_gds_lef.tcl $(PROJECT_NAME)

gds:  ../gds/$(PROJECT_NAME).gds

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
