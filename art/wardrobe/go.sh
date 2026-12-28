#!/bin/bash
# go.sh shape|paint|look|sheet ...
cd "$(dirname "$0")"; B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"
case $1 in
shape) "$B" -b --factory-startup --python "$2_shape.py" -- "${@:3}" 2>&1 | grep -viE "^(blender|quit|Fra:|Saved|Info|$)|^[0-9:.]+ +(bake|render|scene|image)" | tail -n 60;;
paint) python "$2_paint.py";;
look) "$B" -b --factory-startup --python look.py -- "${@:2}" 2>&1 | grep -iE "error|traceback|line " ;;
sheet) python - "${@:2}" <<'P'
import sys
from PIL import Image
o,*f=sys.argv[1:]; I=[Image.open('local/'+x+'.png').convert('RGB') for x in f]; h=min(i.height for i in I); I=[i.resize((i.width*h//i.height,h)) for i in I]
W=Image.new('RGB',(sum(i.width for i in I),h)); x=0
for i in I: W.paste(i,(x,0)); x+=i.width
W.save('local/'+o+'.png')
P
;;
esac
