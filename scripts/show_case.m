% The test case of scripts/show_case.py drawn by MATLAB, to have the same plots in both languages: the true pattern from
% MATLAB's own array model, the RBF reconstruction read from the file show_case.py wrote, on the u-v plane and in azimuth
% and elevation (MATLAB's uv2azel), and the cut through the peak. For the 4x4 array, at the top or steered: MATLAB steers
% its own array to the direction the file gives. From the repository:
%   python scripts/show_case.py --mat out/case.mat --save out/case.png
%   matlab -batch "addpath('scripts'); show_case"            % writes out/case_matlab.png
function show_case(matfile, pngfile)
if nargin < 1, matfile = 'out/case.mat'; end
if nargin < 2, pngfile = 'out/case_matlab.png'; end
fc = 28e9; lambda = physconst('LightSpeed') / fc;
c = load(matfile);
array = phased.URA('Size', [4 4], 'ElementSpacing', [lambda lambda] / 2, ...   % boresight along x: MATLAB's u-v and az-el are then measured from the top of the dome
                   'Element', phased.CosineAntennaElement('CosinePower', [0.5 0.5]));
u = -1:0.01:1; az = -90:1:90; el = -90:1:90;
theta0 = 0; phi0 = 0; cutPhi = 0;                                    % files written before steering was added have no direction
if isfield(c, 'theta0'), theta0 = double(c.theta0); phi0 = double(c.phi0); cutPhi = double(c.cut_phi); end
steer = phased.SteeringVector('SensorArray', array);
w = steer(fc, uv2azel([sind(theta0) * cosd(phi0); sind(theta0) * sind(phi0)]));   % the beam direction in MATLAB's azimuth and elevation
trueUV = pattern(array, fc, u, u, 'CoordinateSystem', 'uv', 'Type', 'powerdb', 'Weights', w);
trueAE = pattern(array, fc, az, el, 'CoordinateSystem', 'rectangular', 'Type', 'powerdb', 'Weights', w);

U = sind(c.theta) .* cosd(c.phi); V = sind(c.theta) .* sind(c.phi);   % dome angles to u-v
AE = uv2azel([U(:)'; V(:)']);                                        % MATLAB's own conversion
AZ = reshape(AE(1, :), size(U)); EL = reshape(AE(2, :), size(U));
R = max(c.rbf_db - max(c.rbf_db(:)), -40);
Rseen = R; Rseen(c.theta > max(c.node_theta)) = NaN;                 % blank beyond the outermost node
nu = sind(c.node_theta) .* cosd(c.node_phi); nv = sind(c.node_theta) .* sind(c.node_phi);
nae = uv2azel([nu(:)'; nv(:)']);

f = figure('Position', [50 50 1700 950], 'Color', 'w');
tl = tiledlayout(f, 2, 3, 'TileSpacing', 'compact', 'Padding', 'compact');
where = ''; if theta0 > 0, where = sprintf(', beam steered to theta %g\\circ, phi %g\\circ', theta0, phi0); end
title(tl, sprintf('Test case in MATLAB: 4x4 array on %d nodes%s', numel(c.node_theta), where));

nexttile; h = imagesc(u, u, max(trueUV, -40)); set(h, 'AlphaData', ~isnan(trueUV)); finish('True pattern', 'u = sin(theta) cos(phi)', 'v = sin(theta) sin(phi)');
nexttile; surf(U, V, zeros(size(U)), Rseen, 'EdgeColor', 'none'); view(2); hold on;
plot3(nu, nv, ones(size(nu)), 'ko', 'MarkerFaceColor', 'w', 'MarkerSize', 5); finish('Reconstructed with RBF', 'u = sin(theta) cos(phi)', 'v = sin(theta) sin(phi)');
xlim([-1 1]); ylim([-1 1]);

nexttile(3, [2 1]); hold on; grid on; box on;
tt = c.cut_theta(:)'; seen = abs(tt) <= max(c.node_theta);
cutTrue = interp2(u, u, trueUV, sind(tt) * cosd(cutPhi), sind(tt) * sind(cutPhi));   % the cut plane through the beam, read from the u-v pattern
cutTrue(isnan(cutTrue)) = -40;
plot(tt, max(cutTrue, -40), 'k', 'LineWidth', 2);
shift = max(c.cut_rbf(seen));                                        % both reconstructions on the RBF peak's scale
plot(tt(seen), max(c.cut_cubic(seen) - shift, -40), 'Color', '#e4572e', 'LineWidth', 1.6);   % the colours of backend/plot.py
plot(tt(seen), max(c.cut_rbf(seen) - shift, -40), 'Color', '#1f6fd1', 'LineWidth', 1.6);
near = abs(mod(c.node_phi - cutPhi + 90, 180) - 90) < 10; side = 1 - 2 * (abs(mod(c.node_phi - cutPhi + 180, 360) - 180) > 90);
plot(side(near) .* c.node_theta(near), c.node_db(near) - shift, 'ko', 'MarkerFaceColor', 'w', 'MarkerSize', 7);
xlim([-90 90]); ylim([-40 2]); xticks(-90:30:90);
xlabel(sprintf('Angle from the top along the cut (degrees), positive towards phi = %g', cutPhi)); ylabel('Power relative to the peak (dB)');
title('Cut through the peak'); legend('True pattern', 'Old cubic', 'RBF', 'Measured, near the cut', 'Location', 'northwest', 'Box', 'off', 'FontSize', 8);

nexttile(4); imagesc(az, el, max(trueAE, -40)); finish('True pattern', 'Azimuth (degrees)', 'Elevation (degrees)');
nexttile(5); surf(AZ, EL, zeros(size(AZ)), Rseen, 'EdgeColor', 'none'); view(2); hold on;
plot3(nae(1, :), nae(2, :), ones(1, size(nae, 2)), 'ko', 'MarkerFaceColor', 'w', 'MarkerSize', 5);
finish('Reconstructed with RBF', 'Azimuth (degrees)', 'Elevation (degrees)'); xlim([-90 90]); ylim([-90 90]);

exportgraphics(f, pngfile, 'Resolution', 130);
fprintf('wrote %s\n', pngfile);
end

% Shared look of the four pattern panels: the 40 dB scale of the Python plots, in MATLAB's own colour map
function finish(name, xl, yl)
    axis xy; axis equal tight; clim([-40 0]); title(name); xlabel(xl); ylabel(yl);
    cb = colorbar; cb.Label.String = 'Power relative to the peak (dB)';
end
