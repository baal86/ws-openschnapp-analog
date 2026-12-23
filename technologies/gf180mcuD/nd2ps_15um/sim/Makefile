PDK ?= gf180mcuD
AVERIF ?= averif
export PDK PDK_ROOT

projects := amplifier current_source
selected := $(if $(DUT),$(patsubst ip_%,%,$(DUT)),$(projects))
ifneq ($(filter-out $(projects),$(selected)),)
$(error Unknown DUT. Choose one of $(projects))
endif
ifneq ($(strip $(CHECK)$(TAG)),)
ifneq ($(words $(selected)),1)
$(error Select a single DUT with CHECK or TAG)
endif
endif

.PHONY: verify verify-plan sim-netlist $(projects)
verify: action = run
verify-plan: action = plan
verify verify-plan sim-netlist: $(selected)

.PHONY: models
models:
	$(MAKE) -C ../../models nom.cir

$(projects): models
	$(MAKE) -C ../xschem simulation/ip_$@.spice
	@awk -v cell="ip_$@" 'NR == FNR {ports = tolower($$0); next} \
		tolower($$1) == ".subckt" && tolower($$2) == cell { \
			$$1 = $$2 = ""; sub(/^ +/, ""); found++; actual = tolower($$0) \
		} END { if (found != 1 || actual != ports) { \
			print cell ": expected ports [" ports "], found [" actual "]"; exit 1 \
		} }' $@/ports.txt ../xschem/simulation/ip_$@.spice
	$(if $(action),cd $@ && $(AVERIF) $(action) schematic $(if $(CHECK),--only "$(CHECK)") $(if $(TAG),--tags "$(TAG)"))
