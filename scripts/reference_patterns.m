% The test antennas of the dome study, computed by MATLAB's own antenna models, so that the true patterns are not
% formulas we wrote ourselves. Needs the Phased Array System Toolbox (the arrays) and the Antenna Toolbox (the rest).
% Run from the config folder:  matlab -batch "addpath('../scripts'); reference_patterns"
% Writes dome_reference_patterns.mat, read by reference_patterns() in backend/synthetic.py. Every pattern is in dB with
% one row per elevation and one column per azimuth; an array has one such page per beam direction.
fc = 28e9;                         % frequency, Hz
lambda = physconst('LightSpeed') / fc;
az = -180:2:180;                   % degrees, from the x axis towards the y axis
el = -90:2:90;                     % degrees, from the xy plane towards the z axis (el = 90 is the top of the dome)
directions = [0 0; 20 45; 20 225; 40 100; 40 280; 55 160];  % theta0, phi0: the beam directions of scripts/sweep_nodes.py
out = struct('fc', fc, 'az', az, 'el', el, 'directions', directions);

% Arrays: half a wavelength apart, flat in the xy plane with the beam along z, steered electronically to every
% direction. Element field (cos az cos el)^0.5, a cos(theta) power pattern as in array_db of backend/synthetic.py.
% Size is [elements along y, elements along x]
arrays = {'array_3x3', [3 3]; 'array_4x4', [4 4]; 'array_5x5', [5 5]; 'array_6x6', [6 6]; 'array', [8 8]; 'array_10x10', [10 10]; ...
          'array_12x12', [12 12]; 'fan', [2 8]};
element = phased.CosineAntennaElement('CosinePower', [0.5 0.5]);
for k = 1:size(arrays, 1)
    array = phased.URA('Size', arrays{k, 2}, 'ElementSpacing', [lambda lambda] / 2, 'ArrayNormal', 'z', 'Element', element);
    steer = phased.SteeringVector('SensorArray', array);
    pat = zeros(numel(el), numel(az), size(directions, 1));
    for d = 1:size(directions, 1)
        to = [mod(directions(d, 2) + 180, 360) - 180; 90 - directions(d, 1)];  % azimuth in -180..180, elevation
        pat(:, :, d) = pattern(array, fc, az, el, 'Type', 'powerdb', 'CoordinateSystem', 'rectangular', 'Weights', steer(fc, to));
    end
    out.(arrays{k, 1}) = single(max(pat, -200));
    report(arrays{k, 1}, pat(:, :, 1), az, el);
end

% Single antennas, full-wave solutions at MATLAB's default design for this frequency; Python turns them to the beam
% direction. Three are resized to fill the range of beamwidths: a horn with a 30 % smaller flare (41 degrees, between the
% horn and the patch), a corner reflector with plates of two wavelengths (50 degrees; the default is as wide as the
% patch), and a dish of 8 wavelengths across, not 10 (9 degrees)
singles = {'horn', @() design(horn, fc); 'small_horn', @() small_horn(fc); 'waveguide', @() design(waveguide, fc); ...
           'patch', @() design(patchMicrostrip, fc); 'dipole', @() design(dipole, fc); 'vivaldi', @() design(vivaldi, fc); ...
           'corner_reflector', @() corner(fc, lambda); 'dish', @() dish(fc, lambda)};
for k = 1:size(singles, 1)
    try
        tic;
        pat = pattern(singles{k, 2}(), fc, az, el);  % directivity, dBi
        out.(singles{k, 1}) = single(max(pat, -200));
        report(singles{k, 1}, pat, az, el);
        fprintf('   (%.0f s)\n', toc);
    catch err
        fprintf('%s FAILED: %s\n', singles{k, 1}, err.message);
    end
end

save('dome_reference_patterns.mat', '-struct', 'out', '-v7');
disp('wrote dome_reference_patterns.mat');

% Parabolic dish with its default dipole feed at the focus, 8 wavelengths across
function ant = dish(fc, lambda)
    ant = design(reflectorParabolic, fc);
    ant.Radius = 4 * lambda;
    ant.FocalLength = 2 * lambda;
end

% Horn with every flare dimension at 70 % of the default design
function ant = small_horn(fc)
    ant = design(horn, fc);
    ant.FlareWidth = 0.7 * ant.FlareWidth; ant.FlareHeight = 0.7 * ant.FlareHeight; ant.FlareLength = 0.7 * ant.FlareLength;
end

% Corner reflector with its default dipole feed half a wavelength from the corner, plates of two wavelengths
function ant = corner(fc, lambda)
    ant = design(reflectorCorner, fc);
    ant.GroundPlaneLength = 2 * lambda; ant.GroundPlaneWidth = 2 * lambda; ant.Spacing = 0.5 * lambda;
end

% Size of the pattern and where its peak is, to check the orientation afterwards
function report(name, pat, az, el)
    [peak, i] = max(pat(:));
    [row, col] = ind2sub(size(pat), i);
    fprintf('%s: size %d x %d, peak %.1f dB at azimuth %g, elevation %g\n', name, size(pat, 1), size(pat, 2), peak, az(col), el(row));
end
