#!/bin/bash
# all.sh name "look options" : shapes, paints and photographs one outfit
cd "$(dirname "$0")"; n=$1; shift; ./go.sh shape $n $Q || exit; ./go.sh paint $n || exit
(./go.sh look $n ${n}_a front three samples=12 size=900 "$@" & ./go.sh look $n ${n}_b back threeback samples=12 size=900 "$@" & ./go.sh look $n ${n}_c chest arm legs hand shoulder samples=12 size=800 "$@" & wait)
./go.sh sheet ${n}_s1 ${n}_a_front ${n}_a_three ${n}_b_threeback ${n}_b_back; ./go.sh sheet ${n}_s2 ${n}_c_chest ${n}_c_arm ${n}_c_legs ${n}_c_hand ${n}_c_shoulder
