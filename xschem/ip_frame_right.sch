v {xschem version=3.4.7 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
N -110 100 0 100 {lab=row_read}
N 0 100 0 150 {lab=row_read}
N -80 260 -0 260 {lab=vss}
N 0 210 0 260 {lab=vss}
N -110 20 -70 20 {lab=vdd}
N -110 260 -80 260 {lab=vss}
N -70 20 -0 20 {lab=vdd}
C {lab_wire.sym} -40 260 0 0 {name=p1 sig_type=std_logic lab=vss}
C {lab_wire.sym} -20 100 0 0 {name=p2 sig_type=std_logic lab=row_read}
C {ipin.sym} -110 100 0 0 {name=p6 lab=row_read}
C {iopin.sym} -110 260 2 0 {name=p8 lab=vss}
C {symbols/diode_nd2ps_03v3.sym} 0 180 2 0 {name=D2
model=diode_nd2ps_03v3
r_w=0.5u
r_l=0.5u
m=1}
C {lab_wire.sym} -30 20 0 0 {name=p3 sig_type=std_logic lab=vdd}
C {iopin.sym} -110 20 2 0 {name=p4 lab=vdd}
C {noconn.sym} 0 20 2 0 {name=l1}
