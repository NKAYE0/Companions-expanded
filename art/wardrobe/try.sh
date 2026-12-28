#!/bin/bash
# try.sh name : quick shape, paint and skin check
cd "$(dirname "$0")"; ./go.sh shape $1 quick > local/$1.log; ./go.sh paint $1 >> local/$1.log
"/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe" -b --factory-startup --python check.py -- $1 2>&1 | grep -E "covered|spots|Error|line" > local/chk_$1.txt
