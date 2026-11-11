# One file per reconstruction method, all with the signature method(theta, phi, values, q_theta, q_phi, **kw).
# METHODS is the table the comparison scripts iterate; its order is the order of the columns and the chart colours.
from backend.interpolation._common import PAD_DB
from backend.interpolation.cubic_old import cubic_old
from backend.interpolation.lobe_rbf import lobe_rbf
from backend.interpolation.rbf import rbf
from backend.interpolation.sh_fit import sh_fit
from backend.interpolation.slepian import slepian

METHODS = {"Old cubic": cubic_old, "RBF": rbf, "SH fit": sh_fit, "Slepian": slepian, "Lobe+RBF": lobe_rbf}
