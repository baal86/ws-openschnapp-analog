import time
import yaml
import hashlib
ts=int(time.time())

#with open("config.yaml", "rb") as f:
#    short_hash = hashlib.file_digest(f, "sha256").hexdigest()[:8]

with open("config.yaml", "r", encoding="utf-8") as file:
    config = yaml.safe_load(file)


SCALE       = config["scale"]
PITCH       = int(config["pitch"] / SCALE)
OUTPUTS     = config["outputs"]
X           = config["columns"]
Y           = config["rows"]
PIXEL_IP    = config["pixel"]["ip"]

BOTTOM_IP       = config["bottom"]["ip"]
BOTTOM_HEIGHT   = int(config["bottom"]["height"] / SCALE)

RIGHT_IP       = config["right"]["ip"]
RIGHT_WIDTH    = int(config["right"]["width"] / SCALE)

COLUMN_SW_IP    = config["column_switch"]["ip"]
COLUMN_SW_IP_1ST= config["column_switch"]["ip_first"]
COLUMN_SW_HEIGHT= int(config["column_switch"]["height"] / SCALE)

with open(f"lib/ip_pixel_array.lib","w") as f:
    f.write(f'library (ip_pixel_column_w) {{\n')

    f.write(f'delay_model : table_lookup;\n')
    f.write(f'time_unit : "1ns";\n')
    f.write(f'voltage_unit : "1V";\n')
    f.write(f'current_unit : "1mA";\n')
    f.write(f'pulling_resistance_unit : "1kohm";\n')
    f.write(f'capacitive_load_unit (1, pf);\n')
    f.write(f'voltage_map (vdd, 3.3);\n')
    f.write(f'voltage_map (vss, 0.0);\n')

    f.write(f'type (col_bus) {{\n')
    f.write(f'  base_type : array;\n')
    f.write(f'  data_type : bit;\n')
    f.write(f'  bit_width : {X*OUTPUTS};\n')
    f.write(f'  bit_from  : {X*OUTPUTS-1};\n')
    f.write(f'  bit_to    : 0;\n')
    f.write(f'  downto    : true;\n')
    f.write(f'}}\n')

    f.write(f'type (row_bus) {{\n')
    f.write(f'  base_type : array;\n')
    f.write(f'  data_type : bit;\n')
    f.write(f'  bit_width : {Y};\n')
    f.write(f'  bit_from  : {Y-1};\n')
    f.write(f'  bit_to    : 0;\n')
    f.write(f'  downto    : true;\n')
    f.write(f'}}\n')

    f.write(f'type (out_bus) {{\n')
    f.write(f'  base_type : array;\n')
    f.write(f'  data_type : bit;\n')
    f.write(f'  bit_width : {OUTPUTS};\n')
    f.write(f'  bit_from  : {OUTPUTS-1};\n')
    f.write(f'  bit_to    : 0;\n')
    f.write(f'  downto    : true;\n')
    f.write(f'}}\n')

    f.write(f'cell (ip_pixel_array) {{\n')
    f.write(f'    dont_touch : true;\n')
    f.write(f'    dont_use   : true;\n')

    f.write(f'pg_pin (vdd) {{\n')
    f.write(f'  pg_type : primary_power;\n')
    f.write(f'  voltage_name : vdd;\n')
    f.write(f'}}\n')

    f.write(f'pg_pin (vss) {{\n')
    f.write(f'  pg_type : primary_ground;\n')
    f.write(f'  voltage_name : vss;\n')
    f.write(f'}}\n')

    f.write(f'bus (col_reset) {{\n')
    f.write(f'  bus_type : col_bus;\n')
    f.write(f'  direction : input;\n')
    f.write(f'  capacitance : 0.70;     /* pF per bit */\n')
    f.write(f'  max_transition : 5.0;   /* ns, design choice */\n')
    f.write(f'}}\n')

    f.write(f'bus (col_select) {{\n')
    f.write(f'  bus_type : col_bus;\n')
    f.write(f'  direction : input;\n')
    f.write(f'  capacitance : 0.70;     /* pF per bit */\n')
    f.write(f'  max_transition : 5.0;   /* ns, design choice */\n')
    f.write(f'}}\n')

    f.write(f'bus (row_select) {{\n')
    f.write(f'  bus_type : row_bus;\n')
    f.write(f'  direction : input;\n')
    f.write(f'  capacitance : 1.4;     /* pF per bit */\n')
    f.write(f'  max_transition : 5.0;   /* ns, design choice */\n')
    f.write(f'}}\n')

    f.write(f'bus (sf_out) {{\n')
    f.write(f'  bus_type : out_bus;\n')
    f.write(f'  direction : output;\n')
    f.write(f'  capacitance : 0.0;     /* pF per bit */\n')
    f.write(f'}}\n')

    f.write(f'bus (bus_out) {{\n')
    f.write(f'  bus_type : out_bus;\n')
    f.write(f'  direction : output;\n')
    f.write(f'  capacitance : 0.0;     /* pF per bit */\n')
    f.write(f'}}\n')

    f.write(f'}}\n')
    f.write(f'}}\n')