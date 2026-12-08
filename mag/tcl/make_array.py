import time
ts=int(time.time())

X = 24
Y = 24

P = 15
sc = 0.05
Psc = int(P / sc)

with open("pixel_array_xxxxxx.mag","w") as f:
    f.write(f"magic\n")
    f.write(f"tech gf180mcuD\n")
    f.write(f"timestamp {ts}\n")

    f.write(f"use ip_pixel_nd2ps pixel_array\n")
    f.write(f"array 0 {X-1} {Psc} 0 {Y-1} {Psc}\n")
    f.write(f"timestamp {ts}\n")
    f.write(f"transform 1 0 0 0 1 0\n")
    f.write(f"box 0 0 {X*Psc} {Y*Psc}\n")

    f.write(f"use aux_frame_right frame_right_array\n")
    f.write(f"array 0 0 0 0 {Y-1} {Psc}\n")
    f.write(f"timestamp {ts}\n")
    f.write(f"transform 1 0 {(X-1)*Psc} 0 1 0\n")
    f.write(f"box {X*Psc} 0 {X*Psc+100} {Y*Psc}\n")

    f.write(f"use aux_frame_bottom frame_bottom_array\n")
    f.write(f"array 0 {X-1} {Psc} 0 0 0\n")
    f.write(f"timestamp {ts}\n")
    f.write(f"transform 1 0 0 0 1 0\n")
    f.write(f"box 0 -600 {X*Psc} 0\n")

    f.write(f"<< labels >>\n")

    f.write(f"rlabel metal4 s 0 0 300 300 0 VSS\n")
    f.write(f"port 0 nsew default power\n")

    f.write("<< end >>\n")