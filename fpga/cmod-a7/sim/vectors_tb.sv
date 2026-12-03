`timescale 1ns/1ps
// Start each independent reference case at an instruction boundary. Exercise
// the actual control ROM and serial datapath, returning data from its bus trace.
module vectors_tb;
    reg clk = 0, run = 0, irq_n = 1;
    always #5 clk = !clk;
    reg [7:0] data_in;
    wire [15:0] address;
    wire [7:0] data_out;
    wire drive, rd_n, wr_n, sync, phi1, phi2;
    s1_serial dut(.clk(clk), .run(run), .advance(1'b1), .irq_n(irq_n),
        .data_in(data_in), .address(address), .data_out(data_out),
        .data_drive(drive), .rd_n(rd_n), .wr_n(wr_n), .sync(sync), .phi1(phi1), .phi2(phi2));

    integer fd, boundary, cases, n, length, i, seen, clocks, irq;
    reg [103:0] state_in, state_out;
    reg [27:0] events [0:15]; // kind (0=read, 1=fetch, 2=write), address, byte
    reg done;
    initial begin
        fd = $fopen("vectors.txt", "r");
        if (!fd || $fscanf(fd, "%d %d", boundary, cases) != 2) $fatal(1, "Vector header");
        for (n = 0; n < cases; n = n + 1) begin
            if ($fscanf(fd, "%h %h %d %d", state_in, state_out, irq, length) != 4
                || length > 16) $fatal(1, "Vector format");
            for (i = 0; i < length; i = i + 1)
                if ($fscanf(fd, "%h", events[i]) != 1) $fatal(1, "Bus fixture");
            @(negedge clk); run = 0;
            @(negedge clk); run = 1; irq_n = !irq;
            for (i = 0; i < 256; i = i + 1)
                dut.scratch[i] = i < 104 ? state_in[i] : 1'b0;
            dut.word_q = dut.control_store[boundary];
            seen = 0; clocks = 0; done = 0;
            while (!done) begin
                #1;
                if (dut.phase[1] && !rd_n) begin
                    if (seen >= length || address !== events[seen][23:8] ||
                        events[seen][27:24] !== {3'b0, sync} || drive)
                        $fatal(1, "Case %0d unexpected read/fetch at %h", n, address);
                    data_in = events[seen][7:0];
                    seen = seen + 1;
                end
                if (!wr_n) begin
                    if (seen >= length || {4'd2,address,data_out} !== events[seen] || !drive || !rd_n)
                        $fatal(1, "Case %0d unexpected write at %h", n, address);
                    seen = seen + 1;
                end
                done = dut.phase[3] && dut.next_micro[13:0] == boundary;
                @(negedge clk);
                clocks = clocks + 1;
                if (clocks > 80000) $fatal(1, "Case %0d timed out", n);
            end
            if (seen != length) $fatal(1, "Case %0d missing bus transfers", n);
            for (i = 0; i < 104; i = i + 1)
                if (dut.scratch[i] !== state_out[i]) $fatal(1, "Case %0d register bit %0d", n, i);
        end
        $display("S1 RTL PASS: %0d instruction/interrupt cases with register state and ordered bus traffic.", cases);
        $finish;
    end
endmodule
