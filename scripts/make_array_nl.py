import yaml

with open("config.yaml", "r", encoding="utf-8") as file:
    config = yaml.safe_load(file)

SCALE       = config["scale"]
PITCH       = int(config["pitch"] / SCALE)
OUTPUTS     = config["outputs"]
X           = config["columns"]
Y           = config["rows"]
PIXEL_IP          = config["pixel"]["ip"]
COLUMN_SW_IP      = config["column_switch"]["ip"]
COLUMN_SW_IP_1ST  = config["column_switch"]["ip_first"]
SIGPROC_IP        = config["sigproc"]["ip"]
CURRENT_SOURCE_IP = config["current_source"]["ip"]
DUMMY_PIXEL_IP    = config["pixel"]["ip_dummy"]


with open(f"src/ip_pixel_array.nl.v","w") as f:
    f.write(f"module ip_pixel_array (\n")
    #f.write(f"   `ifdef USE_POWER_PINS\n")
    f.write(f"   inout  wire VDD,\n")
    f.write(f"   inout  wire VSS,\n")
    #f.write(f"   `endif\n")
    f.write(f"   inout wire [{OUTPUTS-1}:0] sf_out,\n")
    f.write(f"   inout wire [{OUTPUTS-1}:0] buf_out,\n")
    f.write(f"   input wire [{OUTPUTS*X-1}:0] col_reset,\n")
    f.write(f"   input wire [{OUTPUTS*X-1}:0] col_select,\n")
    f.write(f"   input wire [{Y-1}:0] row_select\n")
    f.write(f");\n")

    f.write(f"    wire [{OUTPUTS-1}:0] dummy;\n")
    f.write(f"    wire [{OUTPUTS*X-1}:0] col;\n")
    f.write(f"\n")

    for i in range(OUTPUTS):
        f.write(f"    // === OUTPUT{i} ===\n")
        f.write(f"    {SIGPROC_IP} sigproc_{i}(.vdd(VDD), .vss(VSS), .REF(dummy[{i}]), .SIG(sf_out[{i}]), .OUTP(buf_out[{i}]));\n")
        f.write(f"    {CURRENT_SOURCE_IP} current_source_{i}(.vdd(VDD), .vss(VSS), .src_a(sf_out[{i}]), .src_b(dummy[{i}]));\n")
        f.write(f"    {DUMMY_PIXEL_IP} dummy_pixel_{i}(.vdd(VDD), .vss(VSS), .dummy(dummy[{i}]), .signal(sf_out[{i}]), .col_reset(col_reset[{i*X+1}]), .col_select(col_select[{i*X+1}]));\n")
        f.write(f"\n")

        for x in range(X):
            for y in range(Y):
                f.write(f"    {PIXEL_IP} pixel_{i}_{x}_{y}(.vdd(VDD), .vss(VSS), .col_reset(col_reset[{i*X+x}]), .row_select(row_select[{y}]), .col(col[{i*X+x}]), .col_select(col_select[{i*X+x}]));\n")

        f.write(f"    {COLUMN_SW_IP_1ST} column_switch_first_{i}(.vdd(VDD), .vss(VSS), .bus(sf_out[{i}]), .col(col[{i*X}]), .col_select(col_select[{i*X}]), .col_reset(col_reset[{i*X}]) );\n")
        for x in range(1,X):
            f.write(f"    {COLUMN_SW_IP} column_switch_{i}_{x}(.vdd(VDD), .vss(VSS), .bus(sf_out[{i}]), .col(col[{i*X+x}]), .col_select(col_select[{i*X+x}]), .col_reset(col_reset[{i*X+x}]) );\n")
        f.write(f"\n")
    f.write(f"endmodule\n")
