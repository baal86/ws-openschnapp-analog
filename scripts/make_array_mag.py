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

BB = (0, -400, X*OUTPUTS*PITCH+100, Y*PITCH+60+600)

ROT = config.get("rotate", 0) % 360          # 0, 90, 180 or 270 (CCW)
_R =    {  
            0:      ( 1,  0,  0,  1 ), 
            90:     ( 0, -1,  1,  0 ),
            180:    (-1,  0,  0, -1 ), 
            270:    ( 0,  1, -1,  0 )
        }[ROT]

a, b, d, e = _R

OX = -min(a*x + b*y for x in (BB[0], BB[2]) for y in (BB[1], BB[3]))
OY = -min(d*x + e*y for x in (BB[0], BB[2]) for y in (BB[1], BB[3]))

def T(c, f_):
    a, b, d, e = _R
    return f"{a} {b} {a*c + b*f_ + OX} {d} {e} {d*c + e*f_ + OY}"

def L(x1, y1, x2, y2):
    a, b, d, e = _R
    xa, ya, xb, yb = a*x1 + b*y1, d*x1 + e*y1, a*x2 + b*y2, d*x2 + e*y2
    return f"{min(xa, xb)+OX} {min(ya, yb)+OY} {max(xa, xb)+OX} {max(ya, yb)+OY}"

with open(f"mag/ip_pixel_array.mag","w") as f:
    f.write(f"magic\n")
    f.write(f"tech gf180mcuD\n")
    f.write(f"timestamp {ts}\n")

    f.write(f"<< metal4 >>\n")
    f.write(f"rect {L(0, -400, X*OUTPUTS*PITCH+100, -360)}\n")
    f.write(f"rect {L(0, Y*PITCH+60+560, X*OUTPUTS*PITCH+100, Y*PITCH+60+600)}\n")
    f.write(f"rect {L(0, -340, X*OUTPUTS*PITCH+100, -300)}\n")
    f.write(f"rect {L(0, Y*PITCH+60+500, X*OUTPUTS*PITCH+100, Y*PITCH+60+540)}\n")

    for o in range(OUTPUTS):
        f.write(f"use {PIXEL_IP} pixel_array_{o}\n")
        f.write(f"array 0 {X-1} {PITCH} 0 {Y-1} {PITCH}\n")
        f.write(f"timestamp {ts}\n")
        f.write(f"transform {T(o*X*PITCH, 0)}\n")    
        f.write(f"box 0 0 {PITCH} {PITCH}\n")

        f.write(f"use {BOTTOM_IP} frame_bottom_array_{o}\n")
        f.write(f"array 0 {X-1} {PITCH} 0 0 0\n")
        f.write(f"timestamp {ts}\n")
        f.write(f"transform {T(o*X*PITCH, -BOTTOM_HEIGHT)}\n") 
        f.write(f"box 0 0 {PITCH} {BOTTOM_HEIGHT}\n")

        f.write(f"use {COLUMN_SW_IP_1ST} column_switch_first_{o}\n")
        f.write(f"timestamp {ts}\n")
        f.write(f"transform {T(o*X*PITCH, Y*PITCH)}\n") 
        f.write(f"box 0 0 {PITCH} {COLUMN_SW_HEIGHT}\n")   

        f.write(f"use {COLUMN_SW_IP} column_switch_array_{o}\n")
        f.write(f"array 1 {X-1} {PITCH} 0 0 0\n")
        f.write(f"timestamp {ts}\n")
        f.write(f"transform {T((o*X+1)*PITCH, Y*PITCH)}\n")
        f.write(f"box 0 0 {PITCH} {COLUMN_SW_HEIGHT}\n")

        f.write(f"use ip_current_source current_source_{o}\n")
        f.write(f"timestamp {ts}\n")
        f.write(f"transform {T(o*X*PITCH, Y*PITCH+60)}\n") 
        f.write(f"box 0 0 300 600\n")

        f.write(f"use ip_pixel_nd2ps_dummy dummy_pixel_{o}\n")
        f.write(f"timestamp {ts}\n")
        f.write(f"transform {T(o*X*PITCH+PITCH, Y*PITCH+60)}\n") 
        f.write(f"box 0 0 300 600\n")

        f.write(f"use ip_sigproc sigproc_{o}\n")
        f.write(f"timestamp {ts}\n")
        f.write(f"transform {T(o*X*PITCH+2*PITCH, Y*PITCH+60)}\n") 
        f.write(f"box 0 0 3300 600\n")

        f.write(f"use aux_frame_top frame_top_array_{o}\n")
        f.write(f"array 13 {X-1} {PITCH} 0 0 0\n")
        f.write(f"timestamp {ts}\n")
        f.write(f"transform {T(o*X*PITCH+13*PITCH, Y*PITCH+60)}\n")
        f.write(f"box 0 0 {PITCH} 600\n")


    f.write(f"use {RIGHT_IP} frame_right_array\n")
    f.write(f"array 0 0 0 0 {Y-1} {PITCH}\n")
    f.write(f"timestamp {ts}\n")
    f.write(f"transform {T(X*OUTPUTS*PITCH, 0)}\n")   
    f.write(f"box 0 0 {RIGHT_WIDTH} {PITCH}\n")

    f.write(f"use aux_frame_bottom_right frame_bottom_right\n")
    f.write(f"timestamp {ts}\n")
    f.write(f"transform {T(X*OUTPUTS*PITCH, -400)}\n")  
    f.write(f"box 0 0 100 400\n")

    f.write(f"<< labels >>\n")

    f.write(f"flabel metal4 s {L(0, -400, X*OUTPUTS*PITCH+100, -360)} 0 FreeSans 10 {ROT} 0 0 VSS\n")
    f.write(f"port 1 nsew ground default\n")

    f.write(f"flabel metal4 s {L(0, Y*PITCH+60+560, X*OUTPUTS*PITCH+100, Y*PITCH+60+600)} 0 FreeSans 10 {ROT} 0 0 VSS\n")
    f.write(f"port 1 nsew ground default\n")
    
    f.write(f"flabel metal4 s {L(0, -340, X*OUTPUTS*PITCH+100, -300)} 0 FreeSans 10 {ROT} 0 0 VDD\n")
    f.write(f"port 2 nsew power default\n")

    f.write(f"flabel metal4 s {L(0, Y*PITCH+60+500, X*OUTPUTS*PITCH+100, Y*PITCH+60+540)} 0 FreeSans 10 {ROT} 0 0 VDD\n")
    f.write(f"port 2 nsew power default\n")

    for i in range(X*OUTPUTS):
        f.write(f"flabel metal2 s {L(20+i*PITCH, -400, 60+i*PITCH, -360)} 0 FreeSans 10 {ROT} 0 0 col_reset[{i}]\n")
        f.write(f"port {3+i} nsew signal input\n")

    for i in range(X*OUTPUTS):
        f.write(f"flabel metal2 s {L(80+i*PITCH, -400, 120+i*PITCH, -360)} 0 FreeSans 10 {ROT} 0 0 col_select[{i}]\n")
        f.write(f"port {3+X*OUTPUTS+i} nsew signal input\n")

    for i in range(Y):
        f.write(f"flabel metal2 s {L(OUTPUTS*X*PITCH+60, i*PITCH, OUTPUTS*X*PITCH+100, i*PITCH+40)} 0 FreeSans 10 {ROT} 0 0 row_select[{i}]\n")
        f.write(f"port {3+2*X*OUTPUTS+i} nsew signal input\n")

    for i in range(OUTPUTS):
        f.write(f"flabel metal2 s {L(10+i*X*PITCH, Y*PITCH+60+560, 30+i*X*PITCH, Y*PITCH+60+600)} 0 FreeSans 10 {ROT} 0 0 sf_out[{i}]\n")
        f.write(f"port {3+2*X*OUTPUTS+Y+i} nsew signal bidirectional\n")

    for i in range(OUTPUTS):
        f.write(f"flabel metal2 s {L(i*X*PITCH+13*PITCH-30, Y*PITCH+60+560, i*X*PITCH+13*PITCH, Y*PITCH+60+600)} 0 FreeSans 10 {ROT} 0 0 buf_out[{i}]\n")
        f.write(f"port {3+2*X*OUTPUTS+Y+OUTPUTS+i} nsew signal bidirectional\n")

    f.write(f"<< properties >>\n")
    f.write(f"string FIXED_BBOX {L(*BB)}\n")
    f.write(f"<< end >>\n")