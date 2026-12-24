# Match the Xschem diode record only. Fail if the model or export format drifts.
simulation && tolower($1) == ".end" { next }
tolower($1) ~ /^d/ && tolower($4) == "diode_nd2ps_03v3" {
    diodes++
    corrected += sub(/area='13[.]5u[[:space:]]*[*][[:space:]]*13[.]5u[[:space:]]*'/, "area=0.16125n")
}
{ print }
END {
    if (diodes != 1 || corrected != 1) {
        print "Expected one 13.5 um square ND2PS diode in pixel export" > "/dev/stderr"
        exit 1
    }
}
