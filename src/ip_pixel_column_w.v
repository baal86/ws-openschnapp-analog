(* blackbox *)
module ip_pixel_column_w (
    inout  wire vdd,
    inout  wire vss,
    inout  wire         sf_out,
    inout  wire         buf_out,
    input  wire [31:0]  col_reset,
    input  wire [31:0]  col_read,
    input  wire [191:0] row_read
);

endmodule
