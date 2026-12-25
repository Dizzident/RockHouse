#!/bin/sh
# v3 study: every test of the stones, seven lines side by side (one GPU, about 40 minutes). Results in out/v3/battery.
cd "$(dirname "$0")/../.." || exit 1; P=${PY:-python}; V=concepts/v3; export WH_OUT=$PWD/out/v3 OMP_NUM_THREADS=2; O=$WH_OUT/battery; mkdir -p "$O"; A=0,1,2,3,4,5,6
($P $V/moved.py "dict()" $A 2.1 > $O/new_2.1.txt 2>&1; $P $V/moved.py "dict()" 0,1,2 1 > $O/new_1.txt 2>&1; $P $V/moved.py "dict(flank=1.5)" $A 7 > $O/fill_7.txt 2>&1) &
($P $V/moved.py "dict()" $A 4.2 > $O/new_4.2.txt 2>&1; $P $V/moved.py "dict()" $A 5.25 > $O/new_5.25.txt 2>&1) &
($P $V/moved.py "dict(worn=.82)" $A 2.1 > $O/worn250_2.1.txt 2>&1; $P $V/moved.py "dict(worn=.82)" $A 3.15 > $O/worn250_3.15.txt 2>&1; $P $V/moved.py "dict(worn=.29)" 0,1,2 2.1 > $O/worn87_2.1.txt 2>&1) &
($P $V/moved.py "dict()" $A 6.3 > $O/new_6.3.txt 2>&1; $P $V/moved.py "dict(mu=.5)" 0,1,2,3 3.15 > $O/friction0.5_3.15.txt 2>&1; $P $V/moved.py "dict()" 0,1,2 7 > $O/new_7.txt 2>&1) &
($P $V/lose.py 0 2 > $O/lose0.txt 2>&1) &
($P $V/lose.py 1 2 > $O/lose1.txt 2>&1) &
($P $V/whatif.py > $O/whatif.txt 2>&1) &
wait; $P $V/stages.py > $O/stages.txt 2>&1; echo done
