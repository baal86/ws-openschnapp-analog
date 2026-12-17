v {xschem version=3.4.7 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
N -140 -0 -30 -0 {lab=cl}
N 30 -0 140 0 {lab=bus}
N -0 40 0 100 {lab=en}
N -140 100 -0 100 {lab=en}
N -140 260 -80 260 {lab=vss}
N 0 100 0 150 {lab=en}
N -80 260 -0 260 {lab=vss}
N 0 210 0 260 {lab=vss}
N -60 210 -60 260 {lab=vss}
N -60 0 -60 150 {lab=cl}
N -140 -150 -80 -150 {lab=vdd}
N -80 -150 0 -150 {lab=vdd}
N -140 -120 -0 -120 {lab=reset}
C {lab_wire.sym} -90 260 0 0 {name=p1 sig_type=std_logic lab=vss}
C {lab_wire.sym} -110 0 0 0 {name=p2 sig_type=std_logic lab=cl}
C {lab_wire.sym} 110 0 0 0 {name=p3 sig_type=std_logic lab=bus}
C {lab_wire.sym} -110 100 0 0 {name=p4 sig_type=std_logic lab=en}
C {ipin.sym} -140 0 0 0 {name=p6 lab=cl}
C {ipin.sym} -140 100 0 0 {name=p7 lab=en}
C {iopin.sym} -140 260 2 0 {name=p8 lab=vss}
C {opin.sym} 140 0 0 0 {name=p9 lab=bus}
C {symbols/diode_nd2ps_03v3.sym} 0 180 2 0 {name=D2
model=diode_nd2ps_03v3
r_w=0.5u
r_l=0.5u
m=1}
C {symbols/nfet3_03v3.sym} 0 20 3 0 {name=M2
L=0.7u
W=0.5u
body=vss
nf=1
m=2
ad="'int((nf+1)/2) * W/nf * 0.18u'"
pd="'2*int((nf+1)/2) * (W/nf + 0.18u)'"
as="'int((nf+2)/2) * W/nf * 0.18u'"
ps="'2*int((nf+2)/2) * (W/nf + 0.18u)'"
nrd="'0.18u / W'" nrs="'0.18u / W'"
sa=0 sb=0 sd=0
model=nfet_03v3
spiceprefix=X
}
C {symbols/diode_nd2ps_03v3.sym} -60 180 2 0 {name=D1
model=diode_nd2ps_03v3
r_w=0.5u
r_l=0.5u
m=1}
C {lab_wire.sym} -40 -150 0 0 {name=p5 sig_type=std_logic lab=vdd}
C {iopin.sym} -140 -150 2 0 {name=p10 lab=vdd}
C {noconn.sym} 0 -150 2 0 {name=l1}
C {lab_wire.sym} -40 -120 0 0 {name=p11 sig_type=std_logic lab=reset}
C {ipin.sym} -140 -120 0 0 {name=p12 lab=reset}
C {noconn.sym} 0 -120 2 0 {name=l2}
