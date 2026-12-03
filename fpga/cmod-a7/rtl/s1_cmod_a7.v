`timescale 1ns/1ps
module s1_cmod_a7 (
    input wire clk12, reset_button, reset_n, irq_n,
    input wire external_bus_select, external_clock_select, extclk,
    output wire [15:0] address,
    inout wire [7:0] data,
    output wire rd_n, wr_n, rw, sync, phi1, phi2,
    output wire data_xcvr_oe_n,
    output reg led_pass, led_fail
);
    wire reset_request = reset_button || !reset_n;
    (* ASYNC_REG = "TRUE" *) reg [1:0] reset_release = 2'b00;
    always @(posedge clk12 or posedge reset_request)
        if (reset_request) reset_release <= 2'b00;
        else reset_release <= {reset_release[0], 1'b1};
    wire run = reset_release[1];

    // Configuration straps must be stable through reset and its release.
    reg external_bus = 1'b0, external_clock = 1'b0;
    reg [3:0] divider;
    (* ASYNC_REG = "TRUE" *) reg [1:0] external_samples;
    (* ASYNC_REG = "TRUE" *) reg [1:0] irq_samples;
    reg previous_external;
    always @(posedge clk12) begin
        if (!run) begin
            external_bus <= external_bus_select;
            external_clock <= external_clock_select;
            divider <= 0;
            external_samples <= 0;
            previous_external <= 0;
            irq_samples <= 2'b11;
        end else begin
            divider <= divider == 11 ? 0 : divider + 1'b1;
            external_samples <= {external_samples[0], extclk};
            previous_external <= external_samples[1];
            irq_samples <= {irq_samples[0], irq_n};
        end
    end
    wire advance = external_clock ? external_samples[1] && !previous_external : divider == 11;

    wire [7:0] write_data;
    wire drive, core_rd_n, core_wr_n, core_sync;
    wire pins_active = external_bus && run;
    assign data = pins_active && drive ? write_data : 8'bz;
    assign rd_n = pins_active ? core_rd_n : 1'b1;
    assign wr_n = pins_active ? core_wr_n : 1'b1;
    assign rw = !(pins_active && drive);
    assign sync = pins_active && core_sync;
    assign data_xcvr_oe_n = !(pins_active && (drive || !core_rd_n));

    // With both straps open the module boots the shipped diagnostic on USB
    // power alone. The external memory strobes and data drivers stay idle.
    (* ram_style = "block" *) reg [7:0] demo_memory [0:65535];
    initial $readmemh("s1-demo.mem", demo_memory);
    reg [7:0] demo_data;
    wire write_commit = run && advance && !core_wr_n;
    always @(posedge clk12) begin
        if (!external_bus) begin
            demo_data <= demo_memory[address];
            if (write_commit && !address[15])
                demo_memory[address] <= write_data;
        end
    end

    s1_serial cpu (
        .clk(clk12), .run(run), .advance(advance), .irq_n(irq_samples[1]),
        .data_in(external_bus ? data : demo_data), .address(address),
        .data_out(write_data), .data_drive(drive), .rd_n(core_rd_n),
        .wr_n(core_wr_n), .sync(core_sync), .phi1(phi1), .phi2(phi2)
    );

    always @(posedge clk12) begin
        if (!run) begin
            led_pass <= 1'b0;
            led_fail <= 1'b0;
        end else if (write_commit && address == 16'h6000) begin
            led_pass <= write_data == 8'ha5;
            led_fail <= write_data == 8'h5a;
        end
    end
endmodule
