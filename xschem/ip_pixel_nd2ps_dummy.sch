v {xschem version=3.4.7 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
N 60 -10 160 -10 {lab=col_reset}
N 360 10 400 10 {lab=dummy}
N -50 110 90 110 {lab=vss}
N -50 -90 230 -90 {lab=vdd}
N 230 -90 400 -90 {lab=vdd}
N 130 30 160 30 {lab=vdd}
N 130 -90 130 20 {lab=vdd}
N 130 20 130 30 {lab=vdd}
N 90 110 400 110 {lab=vss}
N -50 -50 160 -50 {lab=col_select}
N -50 -130 80 -130 {lab=signal}
C {iopin.sym} -50 -90 2 0 {name=p1 lab=vdd}
C {iopin.sym} -50 110 2 0 {name=p2 lab=vss}
C {ipin.sym} 60 -10 0 0 {name=p4 lab=col_reset}
C {opin.sym} 400 10 0 0 {name=p7 lab=dummy}
C {ip_pixel_nd2ps.sym} 260 10 0 0 {name=x1}
C {ipin.sym} -50 -50 0 0 {name=p3 lab=col_select}
C {ipin.sym} -50 -130 0 0 {name=p5 lab=signal}
C {noconn.sym} 80 -130 2 0 {name=l1}
