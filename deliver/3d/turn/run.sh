#!/bin/bash
J=/home/user/wrong-nebula/jolteon/target/release/jolteon
cd /home/user/ruslan0524/deliver/3d/turn
for i in $(seq 0 71); do
  f=$(printf "f%03d" $i); [ -f $f.png ] && continue
  az=$((i*5))
  sed -e "s/az=0, el=18/az=$az, el=18/" -e 's/spp=32/spp=40/' t0.jolt > $f.jolt
  $J eval --no-strict $f.jolt --out $f.png >/dev/null 2>&1
done
echo DONE > done.txt
