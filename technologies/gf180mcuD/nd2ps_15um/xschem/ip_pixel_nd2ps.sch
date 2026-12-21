v {xschem version=3.4.7 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
N -80 -80 20 -80 {lab=col_reset}
N 60 60 60 120 {lab=vss}
N 60 -50 60 0 {lab=siminj}
N -80 -30 60 -30 {lab=siminj}
N 60 -160 60 -110 {lab=vdd}
N 60 -30 160 -30 {lab=siminj}
N 200 -190 200 -60 {lab=vdd}
N 200 -0 200 20 {lab=sfout}
N 200 20 340 20 {lab=sfout}
N 400 20 440 20 {lab=col}
N -80 80 370 80 {lab=row_select}
N 370 60 370 80 {lab=row_select}
N -80 120 60 120 {lab=vss}
N -80 -190 200 -190 {lab=vdd}
N 60 -190 60 -160 {lab=vdd}
N -80 -260 60 -260 {lab=col_select}
C {iopin.sym} -80 -190 2 0 {name=p1 lab=vdd}
C {iopin.sym} -80 120 2 0 {name=p2 lab=vss}
C {ipin.sym} -80 -80 0 0 {name=p4 lab=col_reset}
C {ipin.sym} -80 80 0 0 {name=p5 lab=row_select}
C {opin.sym} 440 20 0 0 {name=p7 lab=col
}
C {lab_wire.sym} 280 20 0 0 {name=p8 sig_type=std_logic lab=sfout}
C {lab_wire.sym} -20 -30 0 0 {name=p6 sig_type=std_logic lab=siminj}
C {symbols/nfet3_03v3.sym} 40 -80 0 0 {name=M3
L=1.3u
W=0.3u
body=vss
nf=1
m=1
ad="'int((nf+1)/2) * W/nf * 0.18u'"
pd="'2*int((nf+1)/2) * (W/nf + 0.18u)'"
as="'int((nf+2)/2) * W/nf * 0.18u'"
ps="'2*int((nf+2)/2) * (W/nf + 0.18u)'"
nrd="'0.18u / W'" nrs="'0.18u / W'"
sa=0 sb=0 sd=0
model=nfet_03v3
spiceprefix=X
}
C {symbols/nfet3_03v3.sym} 180 -30 0 0 {name=M2
L=1.9u
W=3.5u
body=vss
nf=1
m=1
ad="'int((nf+1)/2) * W/nf * 0.18u'"
pd="'2*int((nf+1)/2) * (W/nf + 0.18u)'"
as="'int((nf+2)/2) * W/nf * 0.18u'"
ps="'2*int((nf+2)/2) * (W/nf + 0.18u)'"
nrd="'0.18u / W'" nrs="'0.18u / W'"
sa=0 sb=0 sd=0
model=nfet_03v3
spiceprefix=X
}
C {symbols/nfet3_03v3.sym} 370 40 3 0 {name=M4
L=0.7u
W=0.3u
body=vss
nf=1
m=1
ad="'int((nf+1)/2) * W/nf * 0.18u'"
pd="'2*int((nf+1)/2) * (W/nf + 0.18u)'"
as="'int((nf+2)/2) * W/nf * 0.18u'"
ps="'2*int((nf+2)/2) * (W/nf + 0.18u)'"
nrd="'0.18u / W'" nrs="'0.18u / W'"
sa=0 sb=0 sd=0
model=nfet_03v3
spiceprefix=X
}
C {symbols/diode_nd2ps_03v3.sym} 60 30 2 0 {name=D1
model=diode_nd2ps_03v3
r_w=13.5u
r_l=13.5u
m=1}
C {ipin.sym} -80 -260 0 0 {name=p3 lab=col_select}
C {lab_wire.sym} 0 -260 0 0 {name=p9 sig_type=std_logic lab=col_select}
C {noconn.sym} 60 -260 2 0 {name=l1}
