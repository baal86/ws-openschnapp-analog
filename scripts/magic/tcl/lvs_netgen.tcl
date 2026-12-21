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

foreach var {PDK_ROOT PDK} {
    if {![info exists env($var)] || $env($var) eq ""} {
        error "Set $var before running Netgen"
    }
}
set setup [file join $env(PDK_ROOT) $env(PDK) libs.tech netgen $env(PDK)_setup.tcl]
if {[info exists env(ARRAY_NETGEN_SETUP)]} {
    set setup $env(ARRAY_NETGEN_SETUP)
}
lvs "$layout $project" "$source $project" $setup lvs.report -blackbox
