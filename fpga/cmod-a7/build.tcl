# Run with Vivado in batch mode. The tool is only required for implementation.
set here [file dirname [file normalize [info script]]]
set out [file join $here build]
file mkdir $out
cd $out
foreach image {s1-control.mem s1-demo.mem} {
    if {![file exists $image]} {
        error "Missing $image. Run python3 [file join $here prepare_roms.py] first."
    }
}
read_verilog [file join $here rtl s1_serial.v]
read_verilog [file join $here rtl s1_cmod_a7.v]
read_xdc [file join $here cmod-a7.xdc]
synth_design -top s1_cmod_a7 -part xc7a35tcpg236-1
opt_design
place_design
route_design
report_utilization -file utilization.rpt
report_timing_summary -report_unconstrained -file timing.rpt
report_drc -file drc.rpt
foreach kind {max min} {
    set worst [get_timing_paths -delay_type $kind -max_paths 1]
    if {![llength $worst] || [get_property SLACK $worst] < 0} {
        error "Check $kind path slack in $out/timing.rpt"
    }
}
write_bitstream -force s1-cmod-a7.bit
