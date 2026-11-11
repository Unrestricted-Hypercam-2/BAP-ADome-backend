# Detector model: raw ADC counts of the two antennas to dBm, and the two-channel sum. Used on real frames by the
# pipeline; the constants are placeholders until subgroup 2 supplies the measured curve.
import numpy as np

# placeholder detector/ADC model until subgroup 2 gives the real numbers
PLACEHOLDER = True    # set to False when the four constants below are the measured ones; the hub warns while it is True
V_PER_DB = 0.029      # LTC5596 slope
V_AT_0DBM = 2.0
VREF, ADC_MAX = 3.3, 4095


def dbm_to_counts(dbm):
    return (V_AT_0DBM + V_PER_DB * np.asarray(dbm)) / VREF * ADC_MAX


def counts_to_dbm(counts):
    return (np.asarray(counts) / ADC_MAX * VREF - V_AT_0DBM) / V_PER_DB


# Add the two antenna powers in linear units, return dB per reading
def total_power_db(located):
    a1 = counts_to_dbm([r["antenna_1_avg"] for r in located])
    a2 = counts_to_dbm([r["antenna_2_avg"] for r in located])
    return 10 * np.log10(10 ** (a1 / 10) + 10 ** (a2 / 10))
