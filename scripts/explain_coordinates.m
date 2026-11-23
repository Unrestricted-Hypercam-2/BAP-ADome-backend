% The teaching figure for the coordinate systems, drawn by MATLAB with its own conversion functions: the dome's theta
% and phi with the array lying in the xy plane, the same direction on the u-v plane, and the azimuth-elevation grid
% over that plane (azel2uv for the grid, uv2azel for the example direction). The Python version is
% scripts/explain_coordinates.py. From the repository:
%   matlab -batch "addpath('scripts'); explain_coordinates"        % writes docs/figures/coordinates_matlab.png
function explain_coordinates(pngfile)
if nargin < 1, pngfile = 'docs/figures/coordinates_matlab.png'; end
T0 = 40; P0 = 55;                                           % the example direction, degrees
u0 = sind(T0) * cosd(P0); v0 = sind(T0) * sind(P0); w0 = cosd(T0);
azel = uv2azel([u0; v0]);                                   % MATLAB's own conversion
navy = '#0c2340'; cyan = '#00a6d6'; orange = '#ec6842'; grey = [0.75 0.75 0.75];

f = figure('Position', [50 50 1700 650], 'Color', 'w');
tl = tiledlayout(f, 1, 3, 'TileSpacing', 'compact', 'Padding', 'compact');
title(tl, 'Three ways to give a direction (MATLAB)');

% 1. The dome in three dimensions: z up, the array flat in the xy plane, theta from the z axis, phi around it from x
nexttile; hold on; axis equal off; view(32, 24);
[t, p] = meshgrid(0:15:90, 0:15:360);
mesh(sind(t) .* cosd(p), sind(t) .* sind(p), cosd(t), 'EdgeColor', grey, 'FaceColor', 'none');
names = {'x', 'y', 'z (top of the dome)'}; ends = 1.25 * eye(3);
for k = 1:3
    quiver3(0, 0, 0, ends(k, 1), ends(k, 2), ends(k, 3), 0, 'k', 'LineWidth', 1.2, 'MaxHeadSize', 0.15);
    text(1.08 * ends(k, 1), 1.08 * ends(k, 2), 1.08 * ends(k, 3), names{k});
end
[gx, gy] = meshgrid(linspace(-0.18, 0.18, 4));
array = plot3(gx(:), gy(:), zeros(16, 1), '.', 'Color', orange, 'MarkerSize', 14);
way = quiver3(0, 0, 0, u0, v0, w0, 0, 'Color', cyan, 'LineWidth', 2.2, 'MaxHeadSize', 0.2);
plot3([u0 u0], [v0 v0], [0 w0], ':', 'Color', [0.5 0.5 0.5]); plot3([0 u0], [0 v0], [0 0], ':', 'Color', [0.5 0.5 0.5]);
a = linspace(0, T0, 30); plot3(0.45 * sind(a) * cosd(P0), 0.45 * sind(a) * sind(P0), 0.45 * cosd(a), 'Color', navy, 'LineWidth', 1.8);
text(0.55 * sind(T0 / 2) * cosd(P0), 0.55 * sind(T0 / 2) * sind(P0), 0.55 * cosd(T0 / 2), '\theta', 'FontSize', 15, 'Color', navy);
a = linspace(0, P0, 30); plot3(0.5 * cosd(a), 0.5 * sind(a), zeros(1, 30), 'Color', navy, 'LineWidth', 1.8);
text(0.62 * cosd(P0 / 2), 0.62 * sind(P0 / 2), 0, '\phi', 'FontSize', 15, 'Color', navy);
legend([array way], {'4 x 4 array in the xy plane', 'a direction (to one node)'}, 'Location', 'southoutside', 'Box', 'off');
title(sprintf('Dome angles: \\theta = %g\\circ from the top, \\phi = %g\\circ around from x', T0, P0));

% 2. The u-v plane: the direction's shadow on the xy plane. The top is the centre, the horizon the unit circle
nexttile; hold on; axis equal; box on; grid on; ring = 0:360;
for theta = [15 30 45 60 90]
    r = sind(theta);
    if theta == 90, plot(r * cosd(ring), r * sind(ring), 'k', 'LineWidth', 1.2); else, plot(r * cosd(ring), r * sind(ring), 'Color', grey); end
    text(r * cosd(250), r * sind(250) + 0.03, sprintf('\\theta=%d\\circ', theta), 'FontSize', 8, 'Color', [0.5 0.5 0.5], 'HorizontalAlignment', 'center');
end
plot([0 u0], [0 v0], 'Color', cyan, 'LineWidth', 2.2); plot(u0, v0, 'o', 'Color', cyan, 'MarkerFaceColor', cyan);
plot([u0 u0], [0 v0], ':', 'Color', [0.5 0.5 0.5]); plot([0 u0], [v0 v0], ':', 'Color', [0.5 0.5 0.5]);
text(u0, -0.08, sprintf('u = sin\\theta cos\\phi = %.2f', u0), 'HorizontalAlignment', 'center');
text(-0.05, v0, sprintf('v = sin\\theta sin\\phi = %.2f', v0), 'HorizontalAlignment', 'right');
xlim([-1.1 1.1]); ylim([-1.1 1.1]); xlabel('u (no unit, -1 to 1)'); ylabel('v (no unit, -1 to 1)');
title('u-v plane: the dome seen from above');

% 3. Azimuth and elevation over the same plane, every grid line computed by azel2uv
nexttile; hold on; axis equal; box on;
plot(cosd(ring), sind(ring), 'k', 'LineWidth', 1.2); s = -90:90;
for a = -75:15:75                                           % constant azimuth
    uv = azel2uv([a * ones(size(s)); s]);
    plot(uv(1, :), uv(2, :), 'Color', orange, 'LineWidth', 0.8 + 0.8 * (a == 0));
    text(sind(a) * 0.985, 0.04, sprintf('%d\\circ', a), 'FontSize', 7, 'Color', orange, 'HorizontalAlignment', 'center');
end
for e = -75:15:75                                           % constant elevation
    uv = azel2uv([s; e * ones(size(s))]);
    plot(uv(1, :), uv(2, :), 'Color', cyan, 'LineWidth', 0.8 + 0.8 * (e == 0));
    text(0.03, sind(e) + 0.03, sprintf('%d\\circ', e), 'FontSize', 7, 'Color', cyan);
end
plot(u0, v0, 'o', 'Color', navy, 'MarkerFaceColor', navy);
xlim([-1.1 1.1]); ylim([-1.1 1.1]); xlabel({'u', 'sin(el) = v,   tan(az) = u / sqrt(1 - u^2 - v^2)'}); ylabel('v');
title({'Azimuth (orange) and elevation (blue)', sprintf('the dot, by uv2azel: azimuth %.0f\\circ, elevation %.0f\\circ', azel(1), azel(2))});

exportgraphics(f, pngfile, 'Resolution', 130);
fprintf('wrote %s: theta %g, phi %g is u %.3f, v %.3f, azimuth %.1f, elevation %.1f\n', pngfile, T0, P0, u0, v0, azel(1), azel(2));
end
