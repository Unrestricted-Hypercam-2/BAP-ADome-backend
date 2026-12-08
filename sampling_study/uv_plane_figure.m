% The same beam drawn against the angles and in the uv plane (u = sin(theta) cos(phi), v = sin(theta) sin(phi): the
% direction's shadow on the plane of the array), for the 8 x 8 array pointing at the top and steered 45 degrees.
% Prints the half-power width of the beam along the steering plane in degrees and in u, and writes
% sampling_study/results/uv.png. The pattern is computed as in antenna_patterns_arrays.m.
%   matlab -batch "run('sampling_study/uv_plane_figure.m')"
here = fileparts(mfilename('fullpath'));
fc = 28e9; lambda = physconst('LightSpeed') / fc;
array = phased.URA('Size', [8 8], 'ElementSpacing', [lambda lambda] / 2, 'ArrayNormal', 'z', ...
                   'Element', phased.CosineAntennaElement('CosinePower', [0.5 0.5]));
weights = phased.SteeringVector('SensorArray', array);
response = phased.SteeringVector('SensorArray', array, 'IncludeElementResponse', true);
azel = @(t, p) [mod(p(:)' + 180, 360) - 180; 90 - t(:)'];          % dome theta, phi to MATLAB azimuth, elevation
power = @(t, p, w) reshape(20 * log10(max(abs(w' * response(fc, azel(t, p))), 1e-10)), size(t));

[T, F] = meshgrid(0:0.5:90, 0:1:360);                               % against the angles
[U, V] = meshgrid(-1:0.01:1); inside = U .^ 2 + V .^ 2 <= 1;        % in the uv plane
along = -90:0.02:90;                                                % a cut along the steering plane (phi = 0), in degrees
fig = figure('Visible', 'off', 'Position', [0 0 1000 900], 'Color', 'w');
steers = [0 45];
for k = 1:2
    w = weights(fc, azel(steers(k), 0));
    cut = power(abs(along), 180 * (along < 0), w); cut = cut - max(cut);
    in = along(cut >= -3); width_deg = max(in) - min(in); width_u = sind(max(in)) - sind(min(in));
    fprintf('steered %2d deg: half-power width along the steering plane %.2f deg, %.3f in u\n', steers(k), width_deg, width_u);

    subplot(2, 2, 2 * k - 1);
    Q = power(T, F, w); Q = Q - max(Q(:));
    contourf(T .* cosd(F), T .* sind(F), max(Q, -30), -30:3:0, 'LineStyle', 'none'); axis equal off; clim([-30 0]); hold on;
    for r = [30 60 90], plot(r * cosd(0:360), r * sind(0:360), ':', 'Color', [0.5 0.5 0.5]); text(r * 0.71, -r * 0.71, sprintf('%d°', r), 'Color', [0.4 0.4 0.4], 'FontSize', 8); end
    title(sprintf('Against the angles, beam %d° from the top\nhalf-power width %.1f°', steers(k), width_deg), 'FontWeight', 'normal');

    subplot(2, 2, 2 * k);
    P = nan(size(U)); P(inside) = power(asind(sqrt(U(inside) .^ 2 + V(inside) .^ 2)), atan2d(V(inside), U(inside)), w); P = P - max(P(:));
    contourf(U, V, max(P, -30), -30:3:0, 'LineStyle', 'none'); axis equal; xlim([-1 1]); ylim([-1 1]); clim([-30 0]); box off;
    xlabel('u'); ylabel('v');
    title(sprintf('In the uv plane, beam %d° from the top\nhalf-power width %.3f in u', steers(k), width_u), 'FontWeight', 'normal');
end
cb = colorbar('Position', [0.93 0.3 0.015 0.4]); cb.Label.String = 'Power (dB below the peak)';
exportgraphics(fig, fullfile(here, 'figures', 'uv.png'), 'Resolution', 200);
