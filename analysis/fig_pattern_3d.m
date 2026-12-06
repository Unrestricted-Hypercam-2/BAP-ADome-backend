% The true pattern and the reconstruction of one case (written by step5_figures.py) as MATLAB's own 3D pattern plots,
% side by side. Writes analysis/figures/pattern_3d.png.
%   matlab -batch "run('analysis/fig_pattern_3d.m')"
here = fileparts(mfilename('fullpath'));
c = load(fullfile(here, 'data', 'pattern_case.mat'));
fig = figure('Visible', 'off', 'Position', [0 0 1300 600], 'Color', 'w');
names = {'True pattern', sprintf('Reconstruction from %d nodes', c.nodes)};
values = {c.truth, c.estimate};          % rows phi, columns theta
for k = 1:2
    subplot(1, 2, k);
    patternCustom(max(double(values{k}), -30), double(c.theta(:)'), double(c.phi(:)'));   % dB below the peak, floor at -30
    title(names{k}, 'FontWeight', 'normal');
end
exportgraphics(fig, fullfile(here, 'figures', 'pattern_3d.png'), 'Resolution', 200);
