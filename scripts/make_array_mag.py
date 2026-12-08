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

with open(f"mag/ip_pixel_array.mag","w") as f:
    f.write(f"magic\n")
    f.write(f"tech gf180mcuD\n")
    f.write(f"timestamp {ts}\n")

    for o in range(OUTPUTS):
        f.write(f"use {PIXEL_IP} pixel_array_{o}\n")
        f.write(f"array 0 {X-1} {PITCH} 0 {Y-1} {PITCH}\n")
        f.write(f"timestamp {ts}\n")
        f.write(f"transform 1 0 {o*X*PITCH} 0 1 0\n")
        f.write(f"box 0 0 {PITCH} {PITCH}\n")

        f.write(f"use {BOTTOM_IP} frame_bottom_array_{o}\n")
        f.write(f"array 0 {X-1} {PITCH} 0 0 0\n")
        f.write(f"timestamp {ts}\n")
        f.write(f"transform 1 0 {o*X*PITCH} 0 1 {-1*BOTTOM_HEIGHT}\n")
        f.write(f"box 0 0 {PITCH} {BOTTOM_HEIGHT}\n")

        f.write(f"use {COLUMN_SW_IP_1ST} column_switch_first_{o}\n")
        f.write(f"timestamp {ts}\n")
        f.write(f"transform 1 0 {o*X*PITCH} 0 1 {Y*PITCH}\n")
        f.write(f"box 0 0 {PITCH} {COLUMN_SW_HEIGHT}\n")   

        f.write(f"use {COLUMN_SW_IP} column_switch_array_{o}\n")
        f.write(f"array 1 {X-1} {PITCH} 0 0 0\n")
        f.write(f"timestamp {ts}\n")
        f.write(f"transform 1 0 {(o*X+1)*PITCH} 0 1 {Y*PITCH}\n")
        f.write(f"box 0 0 {PITCH} {COLUMN_SW_HEIGHT}\n")

        f.write(f"use ip_current_source current_source_{o}\n")
        f.write(f"timestamp {ts}\n")
        f.write(f"transform 1 0 {o*X*PITCH} 0 1 {Y*300+60}\n")
        f.write(f"box 0 0 300 400\n")

    f.write(f"use {RIGHT_IP} frame_right_array\n")
    f.write(f"array 0 0 0 0 {Y-1} {PITCH}\n")
    f.write(f"timestamp {ts}\n")
    f.write(f"transform 1 0 {X*OUTPUTS*PITCH} 0 1 0\n")
    f.write(f"box 0 0 {RIGHT_WIDTH} {PITCH}\n")

    f.write(f"use aux_frame_bottom_right frame_bottom_right\n")
    f.write(f"timestamp {ts}\n")
    f.write(f"transform 1 0 {X*OUTPUTS*PITCH} 0 1 -400\n")
    f.write(f"box 0 0 100 400\n")

    f.write(f"<< labels >>\n")

    f.write(f"flabel metal4 s 0 -400 {X*OUTPUTS*PITCH+100} -360 0 FreeSans 10 0 0 0 VSS\n")
    f.write(f"port 1 nsew ground default\n")
    
    f.write(f"flabel metal4 s 0 -340 {X*OUTPUTS*PITCH+100} -300 0 FreeSans 10 0 0 0 VDD\n")
    f.write(f"port 2 nsew power default\n")

    for i in range(X*OUTPUTS):
        f.write(f"flabel metal2 s {20+i*300} -400 {60+i*300} -360 0 FreeSans 10 0 0 0 col_reset[{i}]\n")
        f.write(f"port {3+i} nsew signal input\n")

    for i in range(X*OUTPUTS):
        f.write(f"flabel metal2 s {80+i*300} -400 {120+i*300} -360 0 FreeSans 10 0 0 0 col_select[{i}]\n")
        f.write(f"port {3+X*OUTPUTS+i} nsew signal input\n")

    for i in range(Y):
        f.write(f"flabel metal2 s {OUTPUTS*X*300+60} {i*300} {OUTPUTS*X*300+100} {i*300+40} 0 FreeSans 10 0 0 0 row_select[{i}]\n")
        f.write(f"port {3+2*X*OUTPUTS+i} nsew signal input\n")

    f.write("<< end >>\n")