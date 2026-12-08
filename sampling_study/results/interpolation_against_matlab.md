| Case | Interpolation | RMSE | Beamwidth error | Sidelobe level error | Peak level error | RMSE against our RBF |
|---|---|---|---|---|---|---|
| 4x4, 100 nodes, beam 0° from the top | our RBF (Python, on the sphere) | 1.51 % | 8.2 % | 0.03 dB | 0.06 dB |  |
| 4x4, 100 nodes, beam 0° from the top | MATLAB scatteredInterpolant, natural neighbour | 4.31 % | 37.1 % | 0.08 dB | 0.07 dB | 3.21 % |
| 4x4, 100 nodes, beam 0° from the top | MATLAB griddata, biharmonic spline (v4) | 1.58 % | 8.7 % | 0.04 dB | 0.06 dB | 0.11 % |
| 6x6, 200 nodes, beam 30° from the top | our RBF (Python, on the sphere) | 1.73 % | 9.0 % | 1.06 dB | 0.37 dB |  |
| 6x6, 200 nodes, beam 30° from the top | MATLAB scatteredInterpolant, natural neighbour | 1.95 % | 20.5 % | 3.51 dB | 2.12 dB | 2.51 % |
| 6x6, 200 nodes, beam 30° from the top | MATLAB griddata, biharmonic spline (v4) | 1.72 % | 9.0 % | 0.96 dB | 0.36 dB | 0.08 % |
| 6x6, 200 nodes, beam 45° from the top | our RBF (Python, on the sphere) | 0.96 % | 5.4 % | 0.10 dB | 0.59 dB |  |
| 6x6, 200 nodes, beam 45° from the top | MATLAB scatteredInterpolant, natural neighbour | 1.76 % | 2.7 % | 0.35 dB | 0.97 dB | 1.73 % |
| 6x6, 200 nodes, beam 45° from the top | MATLAB griddata, biharmonic spline (v4) | 0.95 % | 6.1 % | 0.09 dB | 0.60 dB | 0.13 % |
| 8x8, 400 nodes, beam 0° from the top | our RBF (Python, on the sphere) | 2.22 % | 27.8 % | 2.07 dB | 0.31 dB |  |
| 8x8, 400 nodes, beam 0° from the top | MATLAB scatteredInterpolant, natural neighbour | 3.04 % | 51.6 % | 1.06 dB | 0.29 dB | 1.06 % |
| 8x8, 400 nodes, beam 0° from the top | MATLAB griddata, biharmonic spline (v4) | 2.23 % | 27.9 % | 2.11 dB | 0.31 dB | 0.01 % |
| 8x8, 747 nodes, beam 45° from the top | our RBF (Python, on the sphere) | 0.80 % | 4.0 % | 0.33 dB | 0.19 dB |  |
| 8x8, 747 nodes, beam 45° from the top | MATLAB scatteredInterpolant, natural neighbour | 0.88 % | 6.2 % | 2.34 dB | 0.29 dB | 0.45 % |
| 8x8, 747 nodes, beam 45° from the top | MATLAB griddata, biharmonic spline (v4) | 0.76 % | 4.0 % | 0.37 dB | 0.18 dB | 0.06 % |
| 12x12, 747 nodes, beam 60° from the top | our RBF (Python, on the sphere) | 0.85 % | 4.1 % | 0.07 dB | 0.25 dB |  |
| 12x12, 747 nodes, beam 60° from the top | MATLAB scatteredInterpolant, natural neighbour | 0.90 % | 5.5 % | 3.04 dB | 0.28 dB | 0.53 % |
| 12x12, 747 nodes, beam 60° from the top | MATLAB griddata, biharmonic spline (v4) | 0.83 % | 3.9 % | 0.50 dB | 0.28 dB | 0.16 % |
