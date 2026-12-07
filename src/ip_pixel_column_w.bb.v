(* blackbox *)
module ip_pixel_column_w (
    `ifdef USE_POWER_PINS
        inout  wire vdd,
        inout  wire vss,
    `endif
    inout  wire         sf_out,
    inout  wire         buf_out,
    input  wire [31:0]  col_reset,
    input  wire [31:0]  col_read,
    input  wire [191:0] row_read
);

endmodule
