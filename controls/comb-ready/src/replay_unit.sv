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

    wire [2:0] sent_n   = send - base;
    wire [2:0] fb_dist  = fb_seq - base;
    wire       in_range = fb_valid && (fb_dist <= sent_n);
    wire       hs       = tx_valid && tx_ready;
    wire       accept   = in_valid && in_ready;

    assign occupancy = tail - base;
    // Lets a same-edge ACK/NAK that frees an entry open the input this cycle
    assign in_ready  = (occupancy != 3'd4) || (in_range && fb_seq != base);
    assign tx_valid  = (send != tail);
    assign tx_seq    = send;
    assign tx_data   = mem[send[1:0]];

    always_ff @(posedge clk) begin
        if (rst) begin
            base    <= 3'd0;
            send    <= 3'd0;
            tail    <= 3'd0;
            fb_drop <= 1'b0;
        end else begin
            fb_drop <= fb_valid && !in_range;
            if (accept) begin
                mem[tail[1:0]] <= in_data;
                tail <= tail + 3'd1;
            end
            if (in_range) begin
                base <= fb_seq;
                send <= fb_nak ? fb_seq : send + {2'b00, hs};
            end else begin
                send <= send + {2'b00, hs};
            end
        end
    end
endmodule
