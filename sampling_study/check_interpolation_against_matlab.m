% check_interpolation_against_matlab.py, MATLAB's part: the node readings written by check_interpolation_against_matlab.py, interpolated with MATLAB's own
% functions for scattered data. The dome is laid flat first (a node at theta degrees from the top and azimuth phi goes
% to x = theta cos(phi), y = theta sin(phi)), since these functions work in a plane. As in our own method, the
% quantity that is interpolated is the root of the amplitude, 10^(dB/40) relative to the strongest reading.
%   matlab -batch "run('sampling_study/check_interpolation_against_matlab.m')"
here = fileparts(mfilename('fullpath'));
c = load(fullfile(here, 'data', 'interpolation_cases.mat'));
out = struct();
for i = 0:double(c.cases) - 1
    get = @(name) double(c.(sprintf('%s_%d', name, i))(:));
    t = get('theta'); p = get('phi'); v = get('values'); qt = get('q_theta'); qp = get('q_phi');
    top = max(v); y = 10 .^ ((v - top) / 40);
    x1 = t .* cosd(p); x2 = t .* sind(p); q1 = qt .* cosd(qp); q2 = qt .* sind(qp);
    back = @(z) top + 40 * log10(max(z, 10 ^ (-60 / 40)));          % to dB, with the same floor of 60 dB as our method
    natural = scatteredInterpolant(x1, x2, y, 'natural', 'linear');
    out.(sprintf('natural_%d', i)) = back(natural(q1, q2));
    out.(sprintf('v4_%d', i)) = back(griddata(x1, x2, y, q1, q2, 'v4'));
    fprintf('case %d: %d nodes, %d directions\n', i, numel(v), numel(qt));
end
save(fullfile(here, 'data', 'interpolation_matlab.mat'), '-struct', 'out', '-v7');
