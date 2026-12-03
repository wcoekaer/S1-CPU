`timescale 1ns/1ps
// Rev A bit-serial microsequencer. All storage uses the board system clock.
module s1_serial (
    input wire clk, run, advance, irq_n,
    input wire [7:0] data_in,
    output reg [15:0] address,
    output reg [7:0] data_out,
    output reg data_drive, rd_n, wr_n, sync,
    output wire phi1, phi2
);
    localparam STORE = 3'd1, ADDR_LOW = 3'd2, ADDR_HIGH = 3'd3, DATA_OUT = 3'd4,
               READ = 3'd5, WRITE = 3'd6, FETCH = 3'd7;

    (* rom_style = "block" *) reg [27:0] control_store [0:32767];
    initial $readmemh("s1-control.mem", control_store);

    reg [27:0] word_q;
    wire [2:0] command = word_q[26:24];
    wire literal = word_q[27];
    wire [7:0] bit_address = word_q[23:16];
    wire [2:0] bit_index = bit_address[2:0];
    reg [7:0] read_latch;
    reg [3:0] phase;
    assign phi1 = phase[0];
    assign phi2 = phase[2];

    // Only DQ0 and 256 addresses of the board's private SRAM are used.
    (* ram_style = "distributed" *) reg scratch [0:255];
    integer k;
    initial for (k = 0; k < 256; k = k + 1) scratch[k] = 1'b0;
    always @(posedge clk)
        if (run && advance && phase[1] && command == STORE)
            scratch[bit_address] <= literal;

    wire scratch_bit = scratch[bit_address];
    reg test_bit;
    always @* begin
        case (word_q[15:14])
            2'd0: test_bit = scratch_bit;
            2'd1: test_bit = read_latch[bit_index];
            2'd2: test_bit = irq_n;
            2'd3: test_bit = 1'b0;
        endcase
    end
    wire [14:0] next_micro = {test_bit, word_q[13:0]};
    // Read the successor on the retirement edge. Its registered BRAM word is
    // available throughout phase zero, including with consecutive advance ticks.
    always @(posedge clk)
        if (!run || (advance && phase[3]))
            word_q <= control_store[run ? next_micro : 15'd0];

    always @(posedge clk) begin
        if (!run) begin
            phase <= 4'b0001;
            address <= 16'd0;
            data_out <= 8'd0;
            read_latch <= 8'd0;
            data_drive <= 1'b0;
            rd_n <= 1'b1;
            wr_n <= 1'b1;
            sync <= 1'b0;
        end else if (advance) begin
            phase <= {phase[2:0], phase[3]};
            case (phase)
                4'b0001: begin
                    rd_n <= !(command == READ || command == FETCH);
                    sync <= command == FETCH;
                    data_drive <= command == WRITE;
                end
                4'b0010: begin
                    wr_n <= !data_drive;
                    case (command)
                        READ, FETCH: read_latch <= data_in;
                        ADDR_LOW:    address[{1'b0, bit_index}] <= literal;
                        ADDR_HIGH:   address[{1'b1, bit_index}] <= literal;
                        DATA_OUT:    data_out[bit_index] <= literal;
                        default: ;
                    endcase
                end
                4'b0100: begin
                    rd_n <= 1'b1;
                    wr_n <= 1'b1;
                    sync <= 1'b0;
                end
                4'b1000: data_drive <= 1'b0;
                default: phase <= 4'b0001;
            endcase
        end
    end
endmodule
