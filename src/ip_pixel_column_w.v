module ip_pixel_column_w (
    inout  wire vdd,
    inout  wire vss,
    inout  wire         sf_out,
    inout  wire         buf_out,
    input  wire [31:0]  col_reset,
    input  wire [31:0]  col_read,
    input  wire [191:0] row_read
);

    inout wire [31:0] cols;

    ip_pixel_block i_pixel_block0 (.vdd(vdd), .vss(vss), .reset(col_reset), .col_select(col_read), .read(row_read[31:0]),    .cl(cols));
    ip_pixel_block i_pixel_block1 (.vdd(vdd), .vss(vss), .reset(col_reset), .col_select(col_read), .read(row_read[63:32]),   .cl(cols));
    ip_pixel_block i_pixel_block2 (.vdd(vdd), .vss(vss), .reset(col_reset), .col_select(col_read), .read(row_read[95:64]),   .cl(cols));
    ip_pixel_block i_pixel_block3 (.vdd(vdd), .vss(vss), .reset(col_reset), .col_select(col_read), .read(row_read[127:96]),  .cl(cols));
    ip_pixel_block i_pixel_block4 (.vdd(vdd), .vss(vss), .reset(col_reset), .col_select(col_read), .read(row_read[159:128]), .cl(cols));
    ip_pixel_block i_pixel_block5 (.vdd(vdd), .vss(vss), .reset(col_reset), .col_select(col_read), .read(row_read[191:160]), .cl(cols));


endmodule

