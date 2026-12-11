`timescale 1ns/1ps
// Vector-driven bench. Per rising edge one row:
//   rst in_valid in_data tx_ready fb_valid fb_nak fb_seq | in_ready tx_valid tx_data tx_seq occupancy fb_drop
// in_ready, tx_valid, tx_data, tx_seq are checked BEFORE the edge with that row's inputs applied
// (they must depend on registered state only; tx_data/tx_seq are checked only when tx_valid is 1;
// the very first row is not checked before the edge). occupancy and fb_drop are checked after the edge
// and must then hold until the next edge, including across the falling clock edge.
module replay_tb;
    logic clk = 0;
    logic rst, in_valid, tx_ready, fb_valid, fb_nak;
    logic [7:0] in_data;
    logic [2:0] fb_seq;
    wire in_ready, tx_valid, fb_drop;
    wire [7:0] tx_data;
    wire [2:0] tx_seq, occupancy;

    string case_path;
    reg [2047:0] row;
    integer case_file, cycle;
    integer v_rst, v_inv, v_data, v_rdy, v_fbv, v_nak, v_fbs;
    integer e_inr, e_txv, e_txd, e_txs, e_occ, e_drop;
    integer p_occ, p_drop;

    replay_unit dut (.*);

    task automatic fail(input string why);
        $display("edge %0d: %s", cycle + 1, why);
        $fatal(1, "case failed");
    endtask

    initial begin
        if (!$value$plusargs("case=%s", case_path))
            $fatal(1, "missing case path");
        case_file = $fopen(case_path, "r");
        if (!case_file)
            $fatal(1, "could not open case");
        cycle = 0;
        while ($fgets(row, case_file)) begin
            if ($sscanf(row, "%d %d %h %d %d %d %d | %d %d %h %d %d %d",
                        v_rst, v_inv, v_data, v_rdy, v_fbv, v_nak, v_fbs,
                        e_inr, e_txv, e_txd, e_txs, e_occ, e_drop) != 13)
                $fatal(1, "invalid vector at edge %0d", cycle + 1);
            if (cycle == 0 && v_rst != 1)
                $fatal(1, "first vector must reset the design");

            rst = v_rst[0];
            in_valid = v_inv[0];
            in_data = v_data[7:0];
            tx_ready = v_rdy[0];
            fb_valid = v_fbv[0];
            fb_nak = v_nak[0];
            fb_seq = v_fbs[2:0];
            #5;
            if (cycle > 0) begin
                if (in_ready !== e_inr[0])
                    fail($sformatf("in_ready expected %0d got %b", e_inr, in_ready));
                if (tx_valid !== e_txv[0])
                    fail($sformatf("tx_valid expected %0d got %b", e_txv, tx_valid));
                if (e_txv != 0) begin
                    if (tx_data !== e_txd[7:0])
                        fail($sformatf("tx_data expected %0h got %h", e_txd, tx_data));
                    if (tx_seq !== e_txs[2:0])
                        fail($sformatf("tx_seq expected %0d got %b", e_txs, tx_seq));
                end
                if (occupancy !== p_occ[2:0] || fb_drop !== p_drop[0])
                    fail("occupancy or fb_drop changed before the clock edge");
            end
            clk = 1;
            #1;
            cycle = cycle + 1;
            if (occupancy !== e_occ[2:0])
                fail($sformatf("occupancy expected %0d got %b", e_occ, occupancy));
            if (fb_drop !== e_drop[0])
                fail($sformatf("fb_drop expected %0d got %b", e_drop, fb_drop));
            p_occ = e_occ;
            p_drop = e_drop;
            #4 clk = 0;
            #1;
            if (occupancy !== p_occ[2:0] || fb_drop !== p_drop[0])
                fail("outputs changed on the falling edge");
        end
        $fclose(case_file);
        if (cycle == 0)
            $fatal(1, "empty case");
        $display("CASE_COMPLETE");
        $finish;
    end
endmodule
