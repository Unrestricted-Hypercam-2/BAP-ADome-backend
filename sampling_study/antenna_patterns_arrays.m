% The true patterns of the test antennas, from MATLAB's Phased Array System Toolbox, in exactly the directions
% listed by evaluation_directions.py. Square arrays, elements half a wavelength apart, cosine element, steered electronically.
% The pattern is array factor times element pattern. Run from the repo root:
%   matlab -batch "run('sampling_study/antenna_patterns_arrays.m')"
% Writes sampling_study/data/true_patterns.mat: per array the power in dB (not normalised) at the slots, at the even
% directions and along the cuts, one column or page per beam direction; the slots also per turn of the antenna.
fc = 28e9;                              % Hz; only the size in wavelengths matters
lambda = physconst('LightSpeed') / fc;
here = fileparts(mfilename('fullpath'));
pts = load(fullfile(here, 'data', 'points.mat'));
sizes = [3 4 5 6 7 8 9 10 11 12];
out = struct('directions', pts.directions, 'sizes', sizes);
element = phased.CosineAntennaElement('CosinePower', [0.5 0.5]);  % field (cos)^0.5, so the power falls as cos(theta)
azel = @(tp) [mod(tp(:, 2)' + 180, 360) - 180; 90 - tp(:, 1)'];   % dome theta, phi to MATLAB azimuth, elevation

for n = sizes
    array = phased.URA('Size', [n n], 'ElementSpacing', [lambda lambda] / 2, 'ArrayNormal', 'z', 'Element', element);
    weights = phased.SteeringVector('SensorArray', array);                                   % phases that steer the beam
    response = phased.SteeringVector('SensorArray', array, 'IncludeElementResponse', true);  % what each element receives from a direction
    power = @(tp, w) 20 * log10(max(abs(w' * response(fc, azel(tp))), 1e-10))';
    nd = size(pts.directions, 1);
    nt = numel(pts.turns); slots = zeros(size(pts.slots, 1), nd, nt); placed = zeros(size(pts.placed_turned, 2), nd, nt); even = zeros(size(pts.even, 1), nd); cuts = nan(nd, 2, size(pts.cuts, 3));
    for d = 1:nd
        w = weights(fc, azel(pts.directions(d, :)));
        for t = 1:nt
            slots(:, d, t) = power(squeeze(pts.slots_turned(t, :, :)), w);
            placed(:, d, t) = power(squeeze(pts.placed_turned(t, :, :)), w);
        end
        even(:, d) = power(pts.even, w);
        for c = 1:2
            tp = squeeze(pts.cuts(d, c, :, :));
            ok = ~isnan(tp(:, 1));
            cuts(d, c, ok) = power(tp(ok, :), w);
        end
    end
    out.(sprintf('slots_%d', n)) = slots; out.(sprintf('placed_%d', n)) = single(placed); out.(sprintf('even_%d', n)) = even; out.(sprintf('cuts_%d', n)) = cuts;

    % check against MATLAB's own pattern() and beamwidth() for the beam at the top
    w = weights(fc, [0; 90]);
    mine = power([20 0; 50 0; 40 90], w) - power([0 0], w);  % three directions that are not in a null
    full = pattern(array, fc, [0 90], [40 50 70 90], 'Type', 'powerdb', 'CoordinateSystem', 'rectangular', 'Weights', w);  % rows elevation, columns azimuth
    theirs = [full(3, 1); full(1, 1); full(2, 2)] - full(4, 1);
    cut = squeeze(cuts(1, 1, :)); cut = cut - max(cut); a = (-90:0.25:90)';
    inside = a(cut >= -3);
    fprintf('%2dx%-2d  largest difference with pattern(): %.4f dB;  beamwidth on our cut %.2f deg\n', n, n, max(abs(mine - theirs)), max(inside) - min(inside) + 0.25);
end
save(fullfile(here, 'data', 'true_patterns.mat'), '-struct', 'out', '-v7');
