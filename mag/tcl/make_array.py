import time
ts=int(time.time())

X = 24
Y = 24

P = 15
sc = 0.05
Psc = int(P / sc)

frame_r_w = 100
frame_b_h = 600

with open("pixel_array_xxxxxx.mag","w") as f:
    f.write(f"magic\n")
    f.write(f"tech gf180mcuD\n")
    #f.write(f"magscale 1 5\n")
    f.write(f"timestamp {ts}\n")

    # 1. Main 24x24 pixel array: spans (0, 0) to (7200, 7200)
    f.write("use ip_pixel_nd2ps pixel_array\n")
    f.write(f"array 0 {X-1} {Psc} 0 {Y-1} {Psc}\n")
    f.write(f"timestamp {ts}\n")
    f.write("transform 1 0 0 0 1 0\n")
    f.write(f"box 0 0 300 300\n")

    # 2. Right frame: starts at X = 7200, spans (7200, 0) to (7300, 7200)
    f.write("use aux_frame_right frame_right_array\n")
    f.write(f"array 0 0 0 0 {Y-1} {Psc}\n")
    f.write(f"timestamp {ts}\n")
    f.write(f"transform 1 0 {X*Psc} 0 1 0\n")
    f.write(f"box 0 0 100 300\n")

    # 3. Bottom frame: starts at Y = -600, spans (0, -600) to (7200, 0)
    # (If aux_frame_bottom already extends from -600 to 0 internally, change -frame_b_h to 0)
    f.write("use aux_frame_bottom frame_bottom_array\n")
    f.write(f"array 0 {X-1} {Psc} 0 0 0\n")
    f.write(f"timestamp {ts}\n")
    f.write(f"transform 1 0 0 0 1 -400\n")
    f.write(f"box 0 0 300 400\n")

    f.write(f"<< labels >>\n")

    f.write(f"rlabel metal4 s 0 0 300 300 0 VSS\n")
    f.write(f"port 1 nsew default power\n")

    f.write("<< end >>\n")