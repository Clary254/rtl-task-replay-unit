// Starter: accepts and transmits packets, but ignores all feedback.
// Replace the body; keep the module name and ports unchanged.
module replay_unit (
    input  logic       clk,
    input  logic       rst,
    input  logic       in_valid,
    input  logic [7:0] in_data,
    output logic       in_ready,
    output logic       tx_valid,
    output logic [7:0] tx_data,
    output logic [2:0] tx_seq,
    input  logic       tx_ready,
    input  logic       fb_valid,
    input  logic       fb_nak,
    input  logic [2:0] fb_seq,
    output logic [2:0] occupancy,
    output logic       fb_drop
);
    logic [2:0] base, send, tail;
    logic [7:0] mem [0:3];

    assign occupancy = tail - base;
    assign in_ready  = (occupancy != 3'd4);
    assign tx_valid  = (send != tail);
    assign tx_seq    = send;
    assign tx_data   = mem[send[1:0]];
    assign fb_drop   = 1'b0;

    always_ff @(posedge clk) begin
        if (rst) begin
            base <= 3'd0;
            send <= 3'd0;
            tail <= 3'd0;
        end else begin
            if (in_valid && in_ready) begin
                mem[tail[1:0]] <= in_data;
                tail <= tail + 3'd1;
            end
            if (tx_valid && tx_ready)
                send <= send + 3'd1;
            // TODO: use fb_valid / fb_nak / fb_seq
        end
    end
endmodule
