# Checks the per-case evaluation the comparison scripts share: every error measure of one method on one case.
import numpy as np

from backend.evaluate import METRICS, case_errors
from backend.synthetic import beam_db
from backend.positions import load_positions
from backend.metrics import hemisphere_grid, rbf


# One method on one noise-free case: every metric is present and finite, the estimate has the grid's shape,
# and RBF through noise-free samples of a cos^20 beam is close where the dome has points
def test_case_errors():
    pos = load_positions("config/slots_old36.csv")
    th = np.array([pos[k][0] for k in pos]); ph = np.array([pos[k][1] for k in pos])
    gt, gp = hemisphere_grid(2)
    truth = beam_db(gt, gp, 30, 45, 20)
    est, err = case_errors(rbf, th, ph, beam_db(th, ph, 30, 45, 20), truth, gt, gp)
    assert est.shape == gt.shape
    assert list(err) == METRICS
    assert all(np.isfinite(v) for v in err.values())
    assert err["RMS dB <=60"] < 2.5 and err["peak off deg"] < 5 and abs(err["HPBW err deg"]) < 5
