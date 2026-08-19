clc
clear all
close all

slope_limiter_gui()

function slope_limiter_gui()
    % Fenêtre principale 800x600
    fig = uifigure('Name', 'Démonstrateur Limiteur de Pente 2D — Barth-Jespersen', ...
                   'Position', [100, 100, 800, 600]);

    % État local de l'application
    state.geom_mode = 1; % 1: Carré (N=4), 2: Triangle (N=3), 3: Hexagone (N=6)
    state.sq_neighbors  = [1.0, 0.0, -5.0, -6.0];
    state.tri_neighbors = [1.0, -5.0, -6.0];
    state.hex_neighbors = [1.0, 0.0, -5.0, -6.0, -5.0, 0.0];
    state.phi_0 = 0.0;

    % Disposition principale (Layout vertical)
    gl = uigridlayout(fig, [3, 1]);
    gl.RowHeight = {35, '1x', 190};
    gl.Padding = [10 10 10 10];
    gl.RowSpacing = 8;

    % 1. Menu déroulant de sélection de géométrie
    combo = uidropdown(gl, ...
        'Items', { ...
            ' Cellule carrée (4 voisins jointifs - N=4)', ...
            ' Cellule triangulaire (3 voisins jointifs - N=3)', ...
            ' Cellule hexagonale (6 voisins jointifs - N=6)'}, ...
        'ItemsData', [1, 2, 3], ...
        'Value', 1, ...
        'FontWeight', 'bold', ...
        'FontSize', 12, ...
        'ValueChangedFcn', @on_geometry_changed);

    % 2. Zone d'affichage graphique (Axes UI)
    ax = uiaxes(gl);
    ax.Toolbar.Visible = 'off';
    ax.Interactions = [];
    disableDefaultInteractivity(ax);
    ax.Visible = 'off';

    % 3. Panneau de résultats inférieur
    pnl = uipanel(gl, 'Title', 'Résultats du calcul (Cellule centrale φ₀ = 0.00)', ...
                  'FontWeight', 'bold', 'FontSize', 11);
    
    pnl_grid = uigridlayout(pnl, [6, 2]);
    pnl_grid.RowHeight = {22, 22, 22, 20, 20, 20};
    pnl_grid.ColumnWidth = {'1x', '1x'};
    pnl_grid.Padding = [10 5 10 5];
    pnl_grid.RowSpacing = 2;

    lbl_min_max = uilabel(pnl_grid, 'Interpreter', 'html', 'FontSize', 11);
    lbl_min_max.Layout.Row = 1; lbl_min_max.Layout.Column = 1;

    lbl_grad = uilabel(pnl_grid, 'Interpreter', 'html', 'FontSize', 11);
    lbl_grad.Layout.Row = 1; lbl_grad.Layout.Column = 2;

    lbl_alpha = uilabel(pnl_grid, 'Interpreter', 'html', 'FontSize', 12);
    lbl_alpha.Layout.Row = 2; lbl_alpha.Layout.Column = [1 2];

    lbl_hdr = uilabel(pnl_grid, 'Text', 'Valeurs aux faces φ_f (cliquez sur une cellule voisine pour la modifier) :', ...
                      'FontWeight', 'bold', 'FontSize', 11);
    lbl_hdr.Layout.Row = 3; lbl_hdr.Layout.Column = [1 2];

    lbl_faces = cell(1, 6);
    for k = 1:6
        r_idx = 4 + floor((k-1)/2);
        c_idx = mod(k-1, 2) + 1;
        lbl_faces{k} = uilabel(pnl_grid, 'Interpreter', 'html', 'FontSize', 10);
        lbl_faces{k}.Layout.Row = r_idx;
        lbl_faces{k}.Layout.Column = c_idx;
    end

    % Lancement du premier calcul
    update_ui();

    %% --- Fonctions Callback & Calculs ---

    function on_geometry_changed(~, ~)
        state.geom_mode = combo.Value;
        update_ui();
    end

    function on_cell_click(neighbor_idx, current_val, angle_deg)
        prompt = sprintf('Entrez la valeur de φ pour le Voisin %d (%d°) :', neighbor_idx, angle_deg);
        title_str = sprintf('Modifier la cellule voisine %d', neighbor_idx);
        answer = inputdlg(prompt, title_str, [1 45], {num2str(current_val)});
        
        if ~isempty(answer)
            new_val = str2double(answer{1});
            if ~isnan(new_val)
                switch state.geom_mode
                    case 1, state.sq_neighbors(neighbor_idx) = new_val;
                    case 2, state.tri_neighbors(neighbor_idx) = new_val;
                    case 3, state.hex_neighbors(neighbor_idx) = new_val;
                end
                update_ui();
            end
        end
    end

    function update_ui()
        % Sélection des voisins et angles selon le mode
        switch state.geom_mode
            case 1 % SQUARE (N=4)
                phi_neighbors = state.sq_neighbors;
                angles = [0, 90, 180, 270];
                r = 1.0; d = r * sqrt(2);
                face_dist = r * 0.5;
            case 2 % TRIANGLE (N=3)
                phi_neighbors = state.tri_neighbors;
                angles = [90, 210, 330];
                r = 1.0; d = r;
                face_dist = r * 0.35;
            case 3 % HEXAGON (N=6)
                phi_neighbors = state.hex_neighbors;
                angles = [0, 60, 120, 180, 240, 300];
                r = 1.0; d = r * sqrt(3);
                face_dist = r * 0.68;
        end
        
        N = length(phi_neighbors);

        % 1. Bornes locales min / max
        all_vals = [state.phi_0, phi_neighbors];
        phi_min = min(all_vals);
        phi_max = max(all_vals);

        % 2. Gradient au centre : ∇φ₀ = (2/N) ∑ φ_k n_k
        grad_x = (2.0 / N) * sum(phi_neighbors .* cosd(angles));
        grad_y = (2.0 / N) * sum(phi_neighbors .* sind(angles));

        % 3. Reconstruction non limitée & facteur θ_k
        phi_faces_unlim = zeros(1, N);
        theta_k = zeros(1, N);

        for k = 1:N
            nx = cosd(angles(k));
            ny = sind(angles(k));
            rx = 0.5 * nx; ry = 0.5 * ny;
            
            delta_phi = grad_x * rx + grad_y * ry;
            phi_faces_unlim(k) = state.phi_0 + delta_phi;

            if delta_phi > 1e-12
                theta_k(k) = min(1.0, (phi_max - state.phi_0) / delta_phi);
            elseif delta_phi < -1e-12
                theta_k(k) = min(1.0, (phi_min - state.phi_0) / delta_phi);
            else
                theta_k(k) = 1.0;
            end
        end

        % Limiteur global α₀
        alpha_0 = min(theta_k);
        phi_faces_lim = state.phi_0 + alpha_0 * (phi_faces_unlim - state.phi_0);

        % --- Rendu Graphique ---
        cla(ax);
        hold(ax, 'on');

        % Dessin des voisins
        for k = 1:N
            nx = d * cosd(angles(k));
            ny = d * sind(angles(k));
            [vx, vy] = get_polygon_vertices(state.geom_mode, nx, ny, r, false);
            
            p = fill(ax, vx, vy, [0.88 0.93 1.0], 'LineWidth', 1.5, 'EdgeColor', 'k');
            p.ButtonDownFcn = @(~,~) on_cell_click(k, phi_neighbors(k), angles(k));
            
            t = text(ax, nx, ny, sprintf('%.2f', phi_neighbors(k)), ...
                     'HorizontalAlignment', 'center', 'FontWeight', 'bold', 'FontSize', 10);
            t.HitTest = 'off';
        end

        % Dessin de la cellule centrale
        [cx, cy] = get_polygon_vertices(state.geom_mode, 0, 0, r, true);
        fill(ax, cx, cy, [1.0 0.95 0.8], 'LineWidth', 2, 'EdgeColor', 'k');
        t_c = text(ax, 0, 0, sprintf('%.2f', state.phi_0), ...
                   'HorizontalAlignment', 'center', 'FontWeight', 'bold', 'FontSize', 10);
        t_c.HitTest = 'off';

        % Valeurs aux faces
        for k = 1:N
            fx = face_dist * cosd(angles(k));
            fy = face_dist * sind(angles(k));
            is_diff = abs(phi_faces_lim(k) - phi_faces_unlim(k)) > 1e-4;
            
            if is_diff
                col = [0.86 0 0];
                fw = 'bold';
            else
                col = [0 0.47 0];
                fw = 'normal';
            end
            
            t_f = text(ax, fx, fy, sprintf('%.2f', phi_faces_lim(k)), ...
                       'HorizontalAlignment', 'center', 'Color', col, 'FontWeight', fw, 'FontSize', 9);
            t_f.HitTest = 'off';
        end

        hold(ax, 'off');
        axis(ax, 'equal');
        xlim(ax, [-2.5 2.5]);
        ylim(ax, [-2.5 2.5]);

        % --- Mise à jour du Panneau Inférieur (Unicode) ---
        lbl_min_max.Text = sprintf('<b>min(φ)</b> = %.2f &nbsp;&nbsp;|&nbsp;&nbsp; <b>max(φ)</b> = %.2f', phi_min, phi_max);
        lbl_grad.Text = sprintf('<b>∇φ₀</b> = (∂x = %.4f, ∂y = %.4f)', grad_x, grad_y);
        
        if alpha_0 < 0.999
            lbl_alpha.Text = sprintf('<b>α₀ (Limiteur Barth-Jespersen)</b> = <font color="red"><b>%.4f</b></font>', alpha_0);
        else
            lbl_alpha.Text = sprintf('<b>α₀ (Limiteur Barth-Jespersen)</b> = <font color="green"><b>%.4f</b></font>', alpha_0);
        end

        for k = 1:6
            if k <= N
                lbl_faces{k}.Visible = 'on';
                unlim = phi_faces_unlim(k);
                lim = phi_faces_lim(k);
                if abs(lim - unlim) > 1e-4
                    lbl_faces{k}.Text = sprintf('Face %d (%d°) : <font color="red"><b>φ<sub>lim</sub> = %.3f</b></font> <font color="#888">(non limité : %.3f)</font>', k, angles(k), lim, unlim);
                else
                    lbl_faces{k}.Text = sprintf('Face %d (%d°) : <font color="green"><b>φ<sub>lim</sub> = %.3f</b></font> (identique)', k, angles(k), lim);
                end
            else
                lbl_faces{k}.Visible = 'off';
            end
        end
    end

    function [vx, vy] = get_polygon_vertices(mode, x0, y0, r, is_center)
        switch mode
            case 1 % SQUARE (45°)
                a = (0:3)*90 + 45;
            case 2 % TRIANGLE
                if is_center
                    a = [-90, 30, 150];
                else
                    a = [90, 210, 330];
                end
            case 3 % HEXAGON (30°)
                a = (0:5)*60 + 30;
        end
        vx = x0 + r * cosd(a);
        vy = y0 + r * sind(a);
    end
end