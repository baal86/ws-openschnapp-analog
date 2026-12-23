PDK ?= gf180mcuD
PYTHON ?= python3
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

$(projects):
	$(PYTHON) ../../../../verification/netlist.py ip_$@ ../xschem \
		../../models/nom.cir.in $@/generated
	$(if $(action),cd $@ && $(AVERIF) $(action) schematic $(if $(CHECK),--only "$(CHECK)") $(if $(TAG),--tags "$(TAG)"))
