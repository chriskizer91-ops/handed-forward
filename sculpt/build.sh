#!/bin/sh
# Sculpt all three again and write their game files into ../models. Needs gcc, and: pip install numpy scipy scikit-image opencv-python pillow xatlas fast-simplification
set -e; cd "$(dirname "$0")"; F="-O3 -march=native -ffast-math -shared -fPIC"
gcc $F -fopenmp clay.c -o libclay.so -lm; gcc $F ras.c -o libras.so -lm; gcc $F ao.c -o libao.so -lm
python3 wick.py 1.0 low; python3 bake.py eli 1.05; python3 bake.py june 1.05; cp out/* ../models/
