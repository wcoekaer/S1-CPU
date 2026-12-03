`timescale 1ns/1ps
module board_tb;
    reg clk = 0;
    always #41.667 clk = !clk;
    reg button = 0, reset_n = 1, irq_n = 1;
    reg bus_select = 0, clk_select = 0, extclk = 0, corrupt_read = 0;
    wire [15:0] addr;
    tri [7:0] data;
    wire rd_n, wr_n, rw, sync, phi1, phi2, oe_n, pass, fail_flag;
    s1_cmod_a7 dut(
        .clk12(clk), .reset_button(button), .reset_n(reset_n), .irq_n(irq_n),
        .external_bus_select(bus_select), .external_clock_select(clk_select), .extclk(extclk),
        .address(addr), .data(data), .rd_n(rd_n), .wr_n(wr_n), .rw(rw),
        .sync(sync), .phi1(phi1), .phi2(phi2), .data_xcvr_oe_n(oe_n),
        .led_pass(pass), .led_fail(fail_flag)
    );

    reg [7:0] host [0:65535];
    initial $readmemh("s1-demo.mem", host);
    assign data = !rd_n ? host[addr] ^ {7'b0, corrupt_read && addr == 16'h0207} : 8'bz;
    always @(posedge wr_n)
        if (dut.pins_active && !rw) begin
            if (addr[15] || $isunknown(data)) $fatal(1, "Invalid write at %h", addr);
            host[addr] = data;
        end

    integer reads = 0, read_ticks = 0, drive_ticks = 0;
    reg [15:0] held_addr;
    reg [7:0] held_write_data;
    always @(negedge clk) begin
        if (!dut.pins_active) begin
            reads = 0;
            read_ticks = 0;
            drive_ticks = 0;
            if ({rd_n, wr_n, rw, oe_n, sync} !== 5'b11110 || data !== 8'bz)
                $fatal(1, "External bus active during demo/reset");
        end else if (!dut.external_clock) begin
            if (phi1 && phi2 || (!rd_n && !rw) || (sync && rd_n))
                $fatal(1, "Phase, ownership or SYNC error");
            if (oe_n !== (rd_n && rw) || (oe_n && data !== 8'bz))
                $fatal(1, "Transceiver ownership error");
            if (!rd_n) begin
                if (read_ticks == 0) begin
                    held_addr = addr;
                    case (reads)
                        0: if (addr !== 16'hfffc || sync) $fatal(1, "Reset vector low byte");
                        1: if (addr !== 16'hfffd || sync) $fatal(1, "Reset vector high byte");
                        2: if (addr !== 16'h8000 || !sync) $fatal(1, "First opcode");
                    endcase
                    reads = reads + 1;
                end
                if (addr !== held_addr) $fatal(1, "Address changed during read");
                read_ticks = read_ticks + 1;
            end else if (read_ticks != 0) begin
                if (read_ticks != 24) $fatal(1, "Read width %0d", read_ticks);
                read_ticks = 0;
            end
            if (!rw) begin
                if (drive_ticks == 0) begin held_addr = addr; held_write_data = data; end
                if (addr !== held_addr || data !== held_write_data)
                    $fatal(1, "Write bus changed");
                if (wr_n !== !(drive_ticks >= 12 && drive_ticks < 24))
                    $fatal(1, "Write setup, pulse or hold");
                drive_ticks = drive_ticks + 1;
            end else if (drive_ticks != 0) begin
                if (drive_ticks != 36) $fatal(1, "Write drive width");
                drive_ticks = 0;
            end
        end
    end

    task reset_with(input bit use_bus, input bit use_ext);
        begin
            @(negedge clk); reset_n = 0;
            bus_select = use_bus; clk_select = use_ext; extclk = 0;
            repeat (6) @(negedge clk);
            reset_n = 1; repeat (5) @(negedge clk);
        end
    endtask
    task external_edge;
        begin
            extclk = 1; repeat (5) @(negedge clk);
            extclk = 0; repeat (5) @(negedge clk);
        end
    endtask
    integer i;
    initial begin
        wait (pass || fail_flag); @(negedge clk);
        if (!pass || fail_flag) $fatal(1, "Built-in diagnostic failed");
        // Straps take effect at reset. Stopping external pulses freezes the phases.
        bus_select = 1; repeat (30) @(negedge clk);
        if (dut.pins_active) $fatal(1, "Bus strap changed live");
        button = 1; repeat (4) @(negedge clk);
        if (pass || fail_flag || !phi1) $fatal(1, "Onboard reset button");
        button = 0;
        reset_with(1, 1);
        repeat (60) @(negedge clk);
        if (!phi1 || phi2) $fatal(1, "External clock ran without an edge");
        external_edge(); if (phi1 || phi2) $fatal(1, "Phase 1 gap");
        external_edge(); if (!phi2 || phi1) $fatal(1, "Phase 2");
        external_edge(); if (phi1 || phi2) $fatal(1, "Phase 2 gap");
        external_edge(); if (!phi1 || phi2) $fatal(1, "Phase 1");
        reset_with(1, 0);
        wait (pass || fail_flag); @(negedge clk);
        if (!pass || fail_flag || host[16'h6000] !== 8'ha5) $fatal(1, "External diagnostic");
        for (i = 0; i < 16; i = i + 1)
            if (host[16'h0200 + i] !== i[7:0]) $fatal(1, "RAM pattern");
        corrupt_read = 1;
        reset_with(1, 0);
        wait (pass || fail_flag); @(negedge clk);
        if (pass || !fail_flag || host[16'h6000] !== 8'h5a) $fatal(1, "Failure signature");
        // EI; idle: BRA idle. IRQ at $9000 stores $42 at $6001 and returns.
        corrupt_read = 0;
        {host[16'h8000],host[16'h8001],host[16'h8002]} = 24'hf8e8fe;
        {host[16'hfffe],host[16'hffff]} = 16'h0090;
        {host[16'h9000],host[16'h9001],host[16'h9002],
         host[16'h9003],host[16'h9004],host[16'h9005]} = 48'h9042ac0160fa;
        reset_with(1, 0);
        wait (sync && !rd_n && addr == 16'h8001);
        @(negedge clk); irq_n = 0;
        wait (sync && !rd_n && addr == 16'h9000);
        @(negedge clk); irq_n = 1;
        wait (!wr_n && addr == 16'h6001);
        @(posedge wr_n); @(negedge clk);
        if (host[16'h6001] !== 8'h42) $fatal(1, "IRQ handler result");
        wait (sync && !rd_n && addr == 16'h8001);
        $display("Cmod board PASS: demo, external boot, bus timing, clock stepping, reset, failure LED and IRQ/RTI.");
        $finish;
    end
    initial begin repeat (7000000) @(posedge clk); $fatal(1, "Board test timed out"); end
endmodule
