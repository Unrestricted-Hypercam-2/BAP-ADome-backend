% What the nodes really read at the dome's radius. The patterns of antenna_patterns_arrays.m are far-field patterns; the nodes
% sit 78.5 cm from the antenna, and the far field of the larger arrays only starts beyond that (2 D^2 / wavelength).
% Here MATLAB's phased.SphericalWavefrontArrayResponse gives the same arrays' response at that distance, in the same
% directions, written to sampling_study/data/near_field.mat. near_vs_far_field_table.py compares the two.
%   matlab -batch "run('sampling_study/pattern_at_dome_radius.m')"
here = fileparts(mfilename('fullpath'));
pts = load(fullfile(here, 'data', 'points.mat'));
fc = 28e9; lambda = physconst('LightSpeed') / fc;
radius = 0.785;                                 % m, the slots of the final layout are 78.2 to 78.8 cm from the centre
sizes = [3 4 5 6 7 8 9 10 11 12];
out = struct('radius', radius, 'sizes', sizes);
element = phased.CosineAntennaElement('CosinePower', [0.5 0.5]);
azel = @(tp) [mod(tp(:, 2)' + 180, 360) - 180; 90 - tp(:, 1)'];
nd = size(pts.directions, 1); nt = numel(pts.turns);

for n = sizes
    array = phased.URA('Size', [n n], 'ElementSpacing', [lambda lambda] / 2, 'ArrayNormal', 'z', 'Element', element);
    weights = phased.SteeringVector('SensorArray', array);
    near = phased.SphericalWavefrontArrayResponse('SensorArray', array, 'WeightsInputPort', true);
    far = phased.SteeringVector('SensorArray', array, 'IncludeElementResponse', true);
    bare = phased.SteeringVector('SensorArray', array);
    power = @(tp, w, r) at_range(near, fc, azel(tp), r, w);
    slots = zeros(size(pts.slots, 1), nd, nt); even = zeros(size(pts.even, 1), nd); cuts = nan(nd, 2, size(pts.cuts, 3));
    for d = 1:nd
        w = weights(fc, azel(pts.directions(d, :)));
        for t = 1:nt
            slots(:, d, t) = power(squeeze(pts.slots_turned(t, :, :)), w, radius);
        end
        even(:, d) = power(pts.even, w, radius);
        for c = 1:2
            tp = squeeze(pts.cuts(d, c, :, :)); ok = ~isnan(tp(:, 1));
            cuts(d, c, ok) = power(tp(ok, :), w, radius);
        end
    end
    out.(sprintf('slots_%d', n)) = slots; out.(sprintf('even_%d', n)) = even; out.(sprintf('cuts_%d', n)) = cuts;

    % check: very far away the same object must give the far-field pattern of antenna_patterns_arrays.m (three directions off the nulls)
    w = weights(fc, [0; 90]); tp = [20 0; 50 0; 40 90; 0 0];
    a = power(tp, w, 1e4); b = 20 * log10(abs(w' * far(fc, azel(tp))))'; c = 20 * log10(abs(w' * bare(fc, azel(tp))))';
    fprintf('%2dx%-2d  at 10 km against the far field with the element pattern: %.4f dB, without it: %.4f dB;  far field starts at %.0f cm\n', n, n, ...
            max(abs((a(1:3) - a(4)) - (b(1:3) - b(4)))), max(abs((a(1:3) - a(4)) - (c(1:3) - c(4)))), 100 * 2 * (n / 2 * lambda * sqrt(2))^2 / lambda);
end
save(fullfile(here, 'data', 'near_field.mat'), '-struct', 'out', '-v7');

% Power in dB of the array at range r in the directions ang; the object is reset first, as it does not accept
% another number of directions or a change from real to complex weights between calls
function p = at_range(near, fc, ang, r, w)
    release(near);
    p = 20 * log10(max(abs(near(fc, ang, r, complex(w))), 1e-10));
end
