PDK ?= gf180mcuD
AVERIF ?= averif
MC ?= 0
SEED ?= 42
export MC SEED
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
	$(MAKE) -C ../../models nom.cir mismatch.cir

VIEW ?= schematic
ifeq ($(VIEW),both)
views := schematic parax
else ifeq ($(VIEW),schematic)
views := schematic
else ifeq ($(VIEW),parax)
views := parax
else
$(error VIEW must be schematic, parax or both)
endif

schematic = simulation/ip_$(1).spice
parax = parax/ip_$(1).sim.spice
filters = $(if $(CHECK),--only "$(CHECK)") $(if $(TAG),--tags "$(TAG)")

$(projects): models
	$(MAKE) -C ../xschem $(foreach v,$(views),$(call $(v),$@))
	$(if $(action),cd $@ && { status=0; for view in $(views); do \
		$(AVERIF) $(action) "$$view" $(filters) \
			$(if $(filter run,$(action)),--as "$$view" --force) || status=1; \
	done; exit $$status; })
