import yaml

with open("config.yaml", "r", encoding="utf-8") as file:
    config = yaml.safe_load(file)

SCALE       = config["scale"]
PITCH       = int(config["pitch"] / SCALE)
OUTPUTS     = config["outputs"]
X           = config["columns"]
Y           = config["rows"]
PIXEL_IP    = config["pixel"]["ip"]

with open(f"src/ip_pixel_array.v","w") as f:
    f.write(f"(* blackbox *)\n")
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
    f.write(f"endmodule\n")
    
