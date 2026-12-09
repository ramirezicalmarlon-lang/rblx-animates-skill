#!/bin/bash
# reanuda si Blender se cae: use_overwrite=False salta los cuadros ya hechos
cd /root/rai
for i in $(seq 1 100); do
  n=$(ls frames | wc -l)
  [ "$n" -ge 586 ] && break
  /root/bvenv/bin/python scene.py anim 50 0 585 >> render.log 2>&1
done
echo DONE >> render.log
