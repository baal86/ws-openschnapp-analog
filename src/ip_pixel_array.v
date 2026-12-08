(* blackbox *)
module ip_pixel_array (
   `ifdef USE_POWER_PINS
   inout  wire vdd,
   inout  wire vss,
   `endif
   output wire [8:0] sf_out,
   output wire [8:0] buf_out,
   output wire [256:0] col_reset,
   output wire [256:0] col_select,
   output wire [192:0] row_select,
);
endmodule
