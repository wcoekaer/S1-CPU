# Cmod A7 Rev B package assignments from Digilent.
# https://github.com/Digilent/digilent-xdc/blob/master/Cmod-A7-Master.xdc

set_property -dict {PACKAGE_PIN L17 IOSTANDARD LVCMOS33} [get_ports {clk12}] ;# 12 MHz oscillator
set_property -dict {PACKAGE_PIN A18 IOSTANDARD LVCMOS33} [get_ports {reset_button}] ;# BTN0 / schematic BTN1
set_property -dict {PACKAGE_PIN A17 IOSTANDARD LVCMOS33} [get_ports {led_pass}] ;# schematic LED1
set_property -dict {PACKAGE_PIN C16 IOSTANDARD LVCMOS33} [get_ports {led_fail}] ;# schematic LED2
set_property -dict {PACKAGE_PIN M3 IOSTANDARD LVCMOS33} [get_ports {address[0]}] ;# DIP 1
set_property -dict {PACKAGE_PIN L3 IOSTANDARD LVCMOS33} [get_ports {address[1]}] ;# DIP 2
set_property -dict {PACKAGE_PIN A16 IOSTANDARD LVCMOS33} [get_ports {address[2]}] ;# DIP 3
set_property -dict {PACKAGE_PIN K3 IOSTANDARD LVCMOS33} [get_ports {address[3]}] ;# DIP 4
set_property -dict {PACKAGE_PIN C15 IOSTANDARD LVCMOS33} [get_ports {address[4]}] ;# DIP 5
set_property -dict {PACKAGE_PIN H1 IOSTANDARD LVCMOS33} [get_ports {address[5]}] ;# DIP 6
set_property -dict {PACKAGE_PIN A15 IOSTANDARD LVCMOS33} [get_ports {address[6]}] ;# DIP 7
set_property -dict {PACKAGE_PIN B15 IOSTANDARD LVCMOS33} [get_ports {address[7]}] ;# DIP 8
set_property -dict {PACKAGE_PIN A14 IOSTANDARD LVCMOS33} [get_ports {address[8]}] ;# DIP 9
set_property -dict {PACKAGE_PIN J3 IOSTANDARD LVCMOS33} [get_ports {address[9]}] ;# DIP 10
set_property -dict {PACKAGE_PIN J1 IOSTANDARD LVCMOS33} [get_ports {address[10]}] ;# DIP 11
set_property -dict {PACKAGE_PIN K2 IOSTANDARD LVCMOS33} [get_ports {address[11]}] ;# DIP 12
set_property -dict {PACKAGE_PIN L1 IOSTANDARD LVCMOS33} [get_ports {address[12]}] ;# DIP 13
set_property -dict {PACKAGE_PIN L2 IOSTANDARD LVCMOS33} [get_ports {address[13]}] ;# DIP 14
set_property -dict {PACKAGE_PIN M1 IOSTANDARD LVCMOS33} [get_ports {address[14]}] ;# DIP 17
set_property -dict {PACKAGE_PIN N3 IOSTANDARD LVCMOS33} [get_ports {address[15]}] ;# DIP 18
set_property -dict {PACKAGE_PIN P3 IOSTANDARD LVCMOS33} [get_ports {data[0]}] ;# DIP 19
set_property -dict {PACKAGE_PIN M2 IOSTANDARD LVCMOS33} [get_ports {data[1]}] ;# DIP 20
set_property -dict {PACKAGE_PIN N1 IOSTANDARD LVCMOS33} [get_ports {data[2]}] ;# DIP 21
set_property -dict {PACKAGE_PIN N2 IOSTANDARD LVCMOS33} [get_ports {data[3]}] ;# DIP 22
set_property -dict {PACKAGE_PIN P1 IOSTANDARD LVCMOS33} [get_ports {data[4]}] ;# DIP 23
set_property -dict {PACKAGE_PIN R3 IOSTANDARD LVCMOS33} [get_ports {data[5]}] ;# DIP 26
set_property -dict {PACKAGE_PIN T3 IOSTANDARD LVCMOS33} [get_ports {data[6]}] ;# DIP 27
set_property -dict {PACKAGE_PIN R2 IOSTANDARD LVCMOS33} [get_ports {data[7]}] ;# DIP 28
set_property -dict {PACKAGE_PIN T1 IOSTANDARD LVCMOS33} [get_ports {rd_n}] ;# DIP 29
set_property -dict {PACKAGE_PIN T2 IOSTANDARD LVCMOS33} [get_ports {wr_n}] ;# DIP 30
set_property -dict {PACKAGE_PIN U1 IOSTANDARD LVCMOS33} [get_ports {rw}] ;# DIP 31
set_property -dict {PACKAGE_PIN W2 IOSTANDARD LVCMOS33} [get_ports {sync}] ;# DIP 32
set_property -dict {PACKAGE_PIN V2 IOSTANDARD LVCMOS33} [get_ports {phi1}] ;# DIP 33
set_property -dict {PACKAGE_PIN W3 IOSTANDARD LVCMOS33} [get_ports {phi2}] ;# DIP 34
set_property -dict {PACKAGE_PIN V3 IOSTANDARD LVCMOS33} [get_ports {irq_n}] ;# DIP 35
set_property -dict {PACKAGE_PIN W5 IOSTANDARD LVCMOS33} [get_ports {reset_n}] ;# DIP 36
set_property -dict {PACKAGE_PIN V4 IOSTANDARD LVCMOS33} [get_ports {extclk}] ;# DIP 37
set_property -dict {PACKAGE_PIN U4 IOSTANDARD LVCMOS33} [get_ports {external_bus_select}] ;# DIP 38
set_property -dict {PACKAGE_PIN V5 IOSTANDARD LVCMOS33} [get_ports {external_clock_select}] ;# DIP 39
set_property -dict {PACKAGE_PIN W4 IOSTANDARD LVCMOS33} [get_ports {data_xcvr_oe_n}] ;# DIP 40

create_clock -name clk12 -period 83.333 [get_ports clk12]
set_property PULLUP true [get_ports {reset_n irq_n}]
set_property PULLDOWN true [get_ports {extclk external_bus_select external_clock_select}]
set_property DRIVE 4 [get_ports {address[*] data[*] rd_n wr_n rw sync phi1 phi2 data_xcvr_oe_n}]
set_property SLEW SLOW [get_ports {address[*] data[*] rd_n wr_n rw sync phi1 phi2 data_xcvr_oe_n}]

# External memory follows the S1 strobes asynchronously. Reserve part of the
# nominal 1 us access window for the FPGA routes at either end of the board bus.
set_max_delay -datapath_only 40 -from [get_ports {data[*]}] -to [all_registers]
set_max_delay -datapath_only 40 -from [all_registers] -to [get_ports {address[*] data[*] rd_n wr_n rw sync phi1 phi2 data_xcvr_oe_n}]
