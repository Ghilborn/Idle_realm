cd /home/claude/idle_realm; rm -f $1; o=$1; r=$2; shift 2
timeout 110 xvfb-run -a -s "-screen 0 1280x1280x24" ~/w3cloud/godot --path . --audio-driver Dummy --resolution $r --script /tmp/cmp.gd -- --look=m_blacksmith --out=$o "$@" 2>&1 | grep SCRIPT; ls -la $o
