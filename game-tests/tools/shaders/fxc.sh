#!/bin/bash
# fxc.sh FILE [ENTRY]: the errors of FXC (output goes through a file: the server of wine keeps a pipe open)
o=$(mktemp); timeout 60 /tmp/claude-0/s/906597951745/scratchpad/at/fxc/d3dold.sh compile "Z:$(realpath $1)" cs_5_0 ${2:-go} >$o 2>&1 </dev/null; c=$?; grep -v warning $o | tr -d '\r' | sed 's/.*shader(/(/' | grep . ; rm $o; exit $c
