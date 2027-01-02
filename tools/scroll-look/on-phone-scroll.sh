# runs ON the phone, only reads: set -- <seconds> <package>; then this file. Every 0.2 s, without starting a program but sleep (and pidof until the app is there).
# It ends after that time, or when the app is closed.
# S uptime  cN=speed,most  gpu=speed,most,busy  heat=zone=value,...  threads=number.name:core:ticks,...   "-" = the phone does not let us read it. main = the first thread (Flutter draws its pages there)
R=${ROOT_INVENTED:-}; C=$R/sys/devices/system/cpu; APP=$2; PID=""; GS=""; GM=""; GB=""
can() { [ -r "$1" ] && read x < "$1" && [ -n "$x" ]; }
for g in $R/sys/class/kgsl/kgsl-3d0 $R/sys/kernel/gpu $R/sys/class/misc/mali0/device $R/sys/class/devfreq/*gpu* $R/sys/class/devfreq/*mali*; do
  for f in gpuclk gpu_clock clock cur_freq devfreq/cur_freq; do [ -n "$GS" ] || ! can $g/$f || GS=$g/$f; done
  for f in max_gpuclk gpu_max_clock max_clock max_freq devfreq/max_freq; do [ -n "$GM" ] || ! can $g/$f || GM=$g/$f; done
  for f in gpu_busy_percentage gpu_busy utilization; do [ -n "$GB" ] || ! can $g/$f || GB=$g/$f; done
done 2>/dev/null
echo "gpu speed ${GS:-not readable} most ${GM:-not readable} busy ${GB:-not readable}"
read U x < /proc/uptime; echo "E $U $(date +%s%3N)"; END=$((${U%.*} + $1)); N=0
while :; do
  read U x < /proc/uptime; [ "${U%.*}" -lt $END ] || break; N=$((N+1)); L="S $U"
  for c in 0 1 2 3 4 5 6 7; do f=-; m=-; read f < $C/cpu$c/cpufreq/scaling_cur_freq; read m < $C/cpu$c/cpufreq/scaling_max_freq; L="$L c$c=$f,$m"; done 2>/dev/null
  s=-; m=-; b=-; { [ -z "$GS" ] || read s x < $GS; [ -z "$GM" ] || read m x < $GM; [ -z "$GB" ] || read b x < $GB; } 2>/dev/null; L="$L gpu=$s,$m,${b%\%}"
  T=""; for z in $R/sys/class/thermal/thermal_zone*; do t=-; read t < $z/temp; T="$T${z##*zone}=$t,"; done 2>/dev/null; L="$L heat=$T"
  [ -n "$PID" ] || PID=$(pidof $APP)
  [ -z "$PID" ] || [ -d /proc/$PID ] || break
  if [ -n "$PID" ]; then K=""; for t in /proc/$PID/task/*/stat; do if read s < $t; then
    i=${s%% *}; n=${s#*\(}; n=${n%\)*}; n=${n//[ :,]/_}; [ "$i" != "$PID" ] || n=main; s=${s##*) }; set -- $s; K="$K$i.$n:${37}:$((${12}+${13})),"; fi; done 2>/dev/null; L="$L threads=$K"; fi
  echo "$L"; sleep 0.2
done; read U x < /proc/uptime; echo "E $U $(date +%s%3N)"; echo "looks $N"
