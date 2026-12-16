# data/optimization-l2

Results of the L2 pages of the optimization deep dive (L2-1 least squares, L2-2 KKT, SQP and interior point), standard library Python only, no random numbers.

- How: `python3 src/Python/figures/fig_optimization_l2.py` (a few seconds). Code: src/Python/optimization/lsq.py and kkt.py.
- lsq_poly.csv: the polynomial response surface of L1-10 on its 16 points (lhs16) and on a 10 x 10 grid (grid100); errors are against a 90 digit decimal reference.
- lsq_rank.csv keeps no numbers for the normal equations and QR on the rank deficient matrix: they are decided by rounding and change with the platform. Only whether the result is sane is stored.
- kkt_room_*.csv: the room of L3-4 (data/optimization-om/, read only) solved by a log barrier and by one KKT solve.
