puts "START"
puts $project

set layout [readnet spice $project.lvs.spice]
set source [readnet spice /dev/null]

# top level GL verilog
readnet verilog ../src/ip_pixel_column_w.v $source
readnet verilog ../src/ip_pixel_block.v $source

# add any spice files of your analog blocks:
# add any spice files of your analog blocks:
foreach f [lsort [glob -nocomplain ../xschem/lvs/*.lvs.spice]] {
    puts "LVS source: $f"
    readnet spice $f $source
}

set project [file rootname $project]

lvs "$layout $project" "$source $project" ../../gf180mcu/gf180mcuD/libs.tech/netgen/gf180mcuD_setup.tcl lvs.report -blackbox
