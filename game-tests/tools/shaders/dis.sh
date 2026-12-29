#!/bin/bash
exec env -i HOME=/root PATH=/usr/bin:/bin WINEPREFIX=/tmp/claude-0/s/906597951745/scratchpad/at/fxc/pfx WINEDEBUG=-all WINEDLLOVERRIDES=d3dcompiler_47=n /usr/lib/wine/wine64 /tmp/claude-0/s/906597951745/scratchpad/at/fxc/dis.exe "$@"
