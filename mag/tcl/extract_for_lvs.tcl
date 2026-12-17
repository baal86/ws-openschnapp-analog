# Load the cell
set project [lindex $argv $argc-1]
box 0 0 0 0

addpath cells

if {[string match "*.gds" $project]} {
    gds read $project
} else {
    load $project.mag
}

set cell [file rootname [file tail $project]]
flatten __flat
load __flat
cellname delete $cell
cellname rename __flat $cell

extract do local
extract warn all
extract unique notopports
extract all

# Convert to spice
ext2spice lvs
ext2spice cthresh infinite
ext2spice short resistor
ext2spice -d -o $project.lvs.spice

# Save any warnings
feedback save $project.fb.txt

# Done
quit -noprompt
