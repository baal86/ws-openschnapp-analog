set project [lindex $argv $argc-1]
load $project.mag
select top cell
drc euclidean on
drc style drc(full)
drc check
drc catchup
set drcresult [drc listall why]
puts "Magic DRC: $project [llength $drcresult] rule groups"
if {[llength $drcresult]} {
    puts stderr $drcresult
    exit 1
}
quit -noprompt
