puts "START"
puts $project

set layout [readnet spice $project.lvs.spice]
set source [readnet spice /dev/null]

# top level GL verilog
set top [file rootname $project]
if {[file exists ../src/$top.nl.v]} {
    readnet verilog ../src/$top.nl.v $source
}

# add any spice files of your analog blocks:
foreach f [lsort [glob -nocomplain ../xschem/lvs/*.lvs.spice]] {
    puts "LVS source: $f"
    readnet spice $f $source
}

set project [file rootname $project]

if {![info exists env(PDK_ROOT)]} {
    set root [file normalize .]
    while {![file isdirectory [file join $root technologies]] &&
           $root ne [file dirname $root]} {
        set root [file dirname $root]
    }
    if {![file isdirectory [file join $root technologies]]} {
        error "Set PDK_ROOT when working outside the openschnapp repository"
    }
    set env(PDK_ROOT) [file join [file dirname $root] gf180mcu]
}
if {![info exists env(PDK)]} {
    set env(PDK) gf180mcuD
}
set setup [file join $env(PDK_ROOT) $env(PDK) libs.tech netgen $env(PDK)_setup.tcl]
if {[info exists env(ARRAY_NETGEN_SETUP)]} {
    set setup $env(ARRAY_NETGEN_SETUP)
}
lvs "$layout $project" "$source $project" $setup lvs.report -blackbox
