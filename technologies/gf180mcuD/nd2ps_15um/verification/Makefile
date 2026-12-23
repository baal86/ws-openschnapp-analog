PDK ?= gf180mcuD
export PDK PDK_ROOT

.PHONY: verify netlist plan

verify: netlist
	averif run amplifier --sim ngspice

plan: netlist
	averif plan amplifier

netlist:
	@test -n "$(PDK_ROOT)" || { echo "Set PDK_ROOT"; exit 1; }
	cd ../xschem && rm -f simulation/averif_noise.spice && \
		xschem -x -q tb_amplifier_noise.sch --command \
		"set lvs_netlist 0; set top_is_subckt 0; xschem netlist -file averif_noise.spice"
	python3 split.py ../xschem/simulation/averif_noise.spice
