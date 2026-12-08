% True patterns of six more antennas, to check that the number of nodes depends on the beamwidth and not on
% the kind of antenna. Same directions as antenna_patterns_arrays.m, added to sampling_study/data/true_patterns.mat under the antenna's name.
%   rect4x8    4 x 8 elements, fed evenly: a beam that is narrow in one plane and wide in the other
%   taylor8x8  8 x 8 elements with a Taylor taper for -25 dB sidelobes: how real arrays are usually fed
%   taylor8x8_20, taylor8x8_30  the same with tapers for -20 and -30 dB: how the sidelobe level changes the answer
%   horn       MATLAB's horn designed for the frequency (Antenna Toolbox, full-wave solution)
%   patch      MATLAB's microstrip patch designed for the frequency: a wide beam
% The arrays are steered electronically; the horn and the patch are tilted as a whole towards the beam direction.
%   matlab -batch "run('sampling_study/antenna_patterns_horn_patch_taper.m')"
here = fileparts(mfilename('fullpath'));
pts = load(fullfile(here, 'data', 'points.mat'));
fc = 28e9; lambda = physconst('LightSpeed') / fc;
nd = size(pts.directions, 1); nt = numel(pts.turns);
azel = @(tp) [mod(tp(:, 2)' + 180, 360) - 180; 90 - tp(:, 1)'];
unit = @(tp) [sind(tp(:, 1)) .* cosd(tp(:, 2)), sind(tp(:, 1)) .* sind(tp(:, 2)), cosd(tp(:, 1))];  % N x 3
out = struct();

% the two arrays: 'power' gives dB in the directions tp (theta, phi) for the beam steered to direction d
element = phased.CosineAntennaElement('CosinePower', [0.5 0.5]);
arrays = {'rect4x8', [4 8], ones(4, 8); 'taylor8x8', [8 8], taylorwin(8, 4, -25) * taylorwin(8, 4, -25)'; ...
          'taylor8x8_20', [8 8], taylorwin(8, 4, -20) * taylorwin(8, 4, -20)'; 'taylor8x8_30', [8 8], taylorwin(8, 4, -30) * taylorwin(8, 4, -30)'};
for k = 1:size(arrays, 1)
    array = phased.URA('Size', arrays{k, 2}, 'ElementSpacing', [lambda lambda] / 2, 'ArrayNormal', 'z', 'Element', element, 'Taper', arrays{k, 3});
    plain = phased.URA('Size', arrays{k, 2}, 'ElementSpacing', [lambda lambda] / 2, 'ArrayNormal', 'z', 'Element', element);
    weights = phased.SteeringVector('SensorArray', plain);
    response = phased.SteeringVector('SensorArray', plain, 'IncludeElementResponse', true);
    taper = arrays{k, 3}(:);
    power = @(tp, d) 20 * log10(max(abs((taper .* weights(fc, azel(pts.directions(d, :))))' * response(fc, azel(tp))), 1e-10))';
    out = fill(out, arrays{k, 1}, power, pts, nd, nt);
    w = taper .* weights(fc, [0; 90]);  % check against MATLAB's pattern() of the tapered array, beam at the top
    full = pattern(plain, fc, [0 90], [40 50 70 90], 'Type', 'powerdb', 'CoordinateSystem', 'rectangular', 'Weights', w);
    mine = power([20 0; 50 0; 40 90], 1) - power([0 0], 1);
    fprintf('%-10s largest difference with pattern(): %.4f dB\n', arrays{k, 1}, max(abs(mine - ([full(3, 1); full(1, 1); full(2, 2)] - full(4, 1)))));
end

% the horn and the patch: solved once, then the field far away in every direction, with the antenna tilted so that
% its own beam direction points at the wanted one
singles = {'horn', design(horn, fc); 'patch', design(patchMicrostrip, fc)};
for k = 1:size(singles, 1)
    ant = singles{k, 2}; tic;
    [coarse, caz, cel] = pattern(ant, fc, -180:5:180, -90:5:90);
    [~, i] = max(coarse(:)); [ie, ia] = ind2sub(size(coarse), i);
    own = round([cosd(cel(ie)) * cosd(caz(ia)), cosd(cel(ie)) * sind(caz(ia)), sind(cel(ie))]);  % the axis the antenna radiates along
    power = @(tp, d) far_field(ant, fc, unit(tp) * tilt(own, unit(pts.directions(d, :))));
    out = fill(out, singles{k, 1}, power, pts, nd, nt);
    if strcmp(singles{k, 1}, 'patch')  % the patch pointing at the top is also the reference antenna the nodes' offsets are taken from
        up = tilt(own, [0 0 1]);
        out.reference_slots = far_field(ant, fc, unit(pts.slots) * up);
        out.reference_placed = far_field(ant, fc, unit(squeeze(pts.placed_turned(1, :, :))) * up);
    end
    fprintf('%-10s radiates along [%d %d %d], %.0f s\n', singles{k, 1}, own, toc);
end
save(fullfile(here, 'data', 'true_patterns.mat'), '-struct', 'out', '-append');

% Power in dB at the slots (per turn of the antenna), at the even directions and along the cuts, for every beam direction
function out = fill(out, name, power, pts, nd, nt)
    slots = zeros(size(pts.slots, 1), nd, nt); even = zeros(size(pts.even, 1), nd); cuts = nan(nd, 2, size(pts.cuts, 3));
    for d = 1:nd
        for t = 1:nt
            slots(:, d, t) = power(squeeze(pts.slots_turned(t, :, :)), d);
        end
        even(:, d) = power(pts.even, d);
        for c = 1:2
            tp = squeeze(pts.cuts(d, c, :, :)); ok = ~isnan(tp(:, 1));
            cuts(d, c, ok) = power(tp(ok, :), d);
        end
    end
    out.(['slots_' name]) = slots; out.(['even_' name]) = even; out.(['cuts_' name]) = cuts;
end

% Rotation matrix R with (direction in the dome) * R = direction in the antenna's own frame, for an antenna whose own
% beam axis `own` is tilted to point at `to` (both unit row vectors): the shortest turn that brings `own` to `to`
function R = tilt(own, to)
    axis = cross(own, to); s = norm(axis); c = dot(own, to);
    if s < 1e-12
        R = eye(3) * sign(c + (c == 0)); return
    end
    axis = axis / s; K = [0 -axis(3) axis(2); axis(3) 0 -axis(1); -axis(2) axis(1) 0];
    R = eye(3) + s * K + (1 - c) * K^2;  % own' -> to': a column vector in the antenna frame goes to the dome frame, so a row vector goes back
end

% Power in dB far from the antenna in the directions u (N x 3, the antenna's own frame)
function p = far_field(ant, fc, u)
    E = EHfields(ant, fc, 100 * u');
    p = 10 * log10(max(sum(abs(E) .^ 2, 1), 1e-30))';
end
