#!/bin/bash
# poses.sh name "look options" : photographs one outfit walking, riding and fighting
cd "$(dirname "$0")"; n=$1; shift
(./go.sh look $n ${n}_i front pose=idle samples=10 size=700 "$@" & ./go.sh look $n ${n}_w three threeback pose=stride samples=10 size=700 "$@" & wait)
(./go.sh look $n ${n}_r three left pose=ride samples=10 size=700 "$@" & ./go.sh look $n ${n}_f front threeback pose=fight samples=10 size=700 "$@" & wait)
./go.sh sheet ${n}_p ${n}_i_front ${n}_w_three ${n}_w_threeback ${n}_r_three ${n}_r_left ${n}_f_front ${n}_f_threeback
