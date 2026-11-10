# One file per reconstruction method, all with the signature method(theta, phi, values, q_theta, q_phi, **kw).
# METHODS is the table the comparison scripts iterate; its order is the order of the columns and the chart colours.
from dome.interpolation._common import PAD_DB
from dome.interpolation.cubic_old import cubic_old
from dome.interpolation.linear import linear
from dome.interpolation.lobe_rbf import lobe_rbf
from dome.interpolation.rbf import rbf
from dome.interpolation.sh_fit import sh_fit
from dome.interpolation.slepian import slepian

METHODS = {"Linear": linear, "Old cubic": cubic_old, "RBF": rbf, "SH fit": sh_fit, "Slepian": slepian, "Lobe+RBF": lobe_rbf}
