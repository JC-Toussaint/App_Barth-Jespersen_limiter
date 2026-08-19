import sys
import math
import numpy as np
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget,
                             QVBoxLayout, QHBoxLayout, QLabel, QGroupBox, QGridLayout,
                             QInputDialog, QComboBox, QSplitter, QDoubleSpinBox)
from PyQt5.QtGui import QPainter, QPolygonF, QColor, QPen, QFont, QBrush
from PyQt5.QtCore import QPointF, Qt, pyqtSignal

import pyvista as pv
from pyvistaqt import QtInteractor


class GeometryCanvas(QWidget):
    """Zone d'affichage graphique 2D supportant 3 topologies."""
    cell_clicked = pyqtSignal(int, float)

    SQUARE = 0    # N = 4
    TRIANGLE = 1  # N = 3
    HEXAGON = 2   # N = 6

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(350, 300)
        self.phi_center = 0.0
        self.geom_mode = self.SQUARE
        
        self.sq_neighbors = [1.0, 0.0, -5.0, -6.0]
        self.tri_neighbors = [1.0, -5.0, -6.0]
        self.hex_neighbors = [1.0, 0.0, -5.0, -6.0, -5.0, 0.0]
        
        self.phi_faces_unlim = []
        self.phi_faces_lim = []
        self.selected_neighbor = -1

    @property
    def phi_neighbors(self):
        if self.geom_mode == self.SQUARE:
            return self.sq_neighbors
        elif self.geom_mode == self.TRIANGLE:
            return self.tri_neighbors
        return self.hex_neighbors

    def set_geometry_mode(self, mode_index):
        self.geom_mode = mode_index
        self.selected_neighbor = -1
        self.update()

    def update_values(self, phi_faces_unlim, phi_faces_lim):
        self.phi_faces_unlim = phi_faces_unlim
        self.phi_faces_lim = phi_faces_lim
        self.update()

    def get_square_polygon(self, center_x, center_y, radius):
        points = []
        for i in range(4):
            angle = math.radians(90 * i + 45)
            x = center_x + radius * math.cos(angle)
            y = center_y + radius * math.sin(angle)
            points.append(QPointF(x, y))
        return QPolygonF(points)

    def get_triangle_polygon(self, center_x, center_y, radius, is_pointing_up=True):
        points = []
        base_angles = [-90, 30, 150] if is_pointing_up else [90, 210, 330]
        for angle_deg in base_angles:
            angle = math.radians(angle_deg)
            x = center_x + radius * math.cos(angle)
            y = center_y + radius * math.sin(angle)
            points.append(QPointF(x, y))
        return QPolygonF(points)

    def get_hexagon_polygon(self, center_x, center_y, radius):
        points = []
        for i in range(6):
            angle = math.radians(60 * i + 30)
            x = center_x + radius * math.cos(angle)
            y = center_y + radius * math.sin(angle)
            points.append(QPointF(x, y))
        return QPolygonF(points)

    def draw_cell(self, painter, polygon, center_x, center_y, fill_color, label_center, is_selected=False):
        painter.setBrush(QBrush(fill_color))
        if is_selected:
            painter.setPen(QPen(QColor(0, 102, 204), 3.5))
        else:
            painter.setPen(QPen(Qt.black, 2))
            
        painter.drawPolygon(polygon)
        painter.setPen(QPen(Qt.black))
        painter.setFont(QFont("Arial", 10, QFont.Bold))
        painter.drawText(int(center_x - 35), int(center_y - 12), 70, 24, Qt.AlignCenter, f"{label_center:.2f}")

    def draw_face_labels(self, painter, center_x, center_y, dist):
        if not self.phi_faces_lim or not self.phi_faces_unlim:
            return
            
        if self.geom_mode == self.SQUARE:
            angles = [0, 90, 180, 270]
        elif self.geom_mode == self.TRIANGLE:
            angles = [90, 210, 330]
        else:
            angles = [0, 60, 120, 180, 240, 300]

        for i in range(len(angles)):
            angle = math.radians(angles[i])
            fx = center_x + dist * math.cos(angle)
            fy = center_y + dist * math.sin(angle)
            
            is_different = abs(self.phi_faces_lim[i] - self.phi_faces_unlim[i]) > 1e-4
            if is_different:
                painter.setPen(QPen(QColor(220, 0, 0)))
                painter.setFont(QFont("Arial", 9, QFont.Bold))
            else:
                painter.setPen(QPen(QColor(0, 120, 0)))
                painter.setFont(QFont("Arial", 8))
                
            painter.drawText(int(fx - 30), int(fy - 10), 60, 20, Qt.AlignCenter, f"{self.phi_faces_lim[i]:.2f}")

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        cx, cy = self.width() / 2, self.height() / 2

        if self.geom_mode == self.SQUARE:
            r = min(self.width(), self.height()) / 4.8
            d = r * math.sqrt(2)
            angles = [0, 90, 180, 270]

            for i in range(4):
                angle = math.radians(angles[i])
                nx, ny = cx + d * math.cos(angle), cy + d * math.sin(angle)
                poly = self.get_square_polygon(nx, ny, r)
                self.draw_cell(painter, poly, nx, ny, QColor(225, 238, 255), self.phi_neighbors[i], i == self.selected_neighbor)

            center_poly = self.get_square_polygon(cx, cy, r)
            self.draw_cell(painter, center_poly, cx, cy, QColor(255, 243, 205), self.phi_center)
            self.draw_face_labels(painter, cx, cy, r * 0.5)

        elif self.geom_mode == self.TRIANGLE:
            r = min(self.width(), self.height()) / 4.5
            d = r
            angles = [90, 210, 330]
            
            for i in range(3):
                angle = math.radians(angles[i])
                nx, ny = cx + d * math.cos(angle), cy + d * math.sin(angle)
                poly = self.get_triangle_polygon(nx, ny, r, is_pointing_up=False)
                self.draw_cell(painter, poly, nx, ny, QColor(225, 238, 255), self.phi_neighbors[i], i == self.selected_neighbor)

            center_poly = self.get_triangle_polygon(cx, cy, r, is_pointing_up=True)
            self.draw_cell(painter, center_poly, cx, cy, QColor(255, 243, 205), self.phi_center)
            self.draw_face_labels(painter, cx, cy, r * 0.35)

        else:
            r = min(self.width(), self.height()) / 5.5
            d = r * math.sqrt(3)
            angles = [0, 60, 120, 180, 240, 300]

            for i in range(6):
                angle = math.radians(angles[i])
                nx, ny = cx + d * math.cos(angle), cy + d * math.sin(angle)
                poly = self.get_hexagon_polygon(nx, ny, r)
                self.draw_cell(painter, poly, nx, ny, QColor(225, 238, 255), self.phi_neighbors[i], i == self.selected_neighbor)

            center_poly = self.get_hexagon_polygon(cx, cy, r)
            self.draw_cell(painter, center_poly, cx, cy, QColor(255, 243, 205), self.phi_center)
            self.draw_face_labels(painter, cx, cy, r * 0.68)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            pos = event.pos()
            cx, cy = self.width() / 2, self.height() / 2

            if self.geom_mode == self.SQUARE:
                r = min(self.width(), self.height()) / 4.8
                d = r * math.sqrt(2)
                angles = [0, 90, 180, 270]
            elif self.geom_mode == self.TRIANGLE:
                r = min(self.width(), self.height()) / 4.5
                d = r
                angles = [90, 210, 330]
            else:
                r = min(self.width(), self.height()) / 5.5
                d = r * math.sqrt(3)
                angles = [0, 60, 120, 180, 240, 300]

            for i in range(len(angles)):
                angle = math.radians(angles[i])
                nx, ny = cx + d * math.cos(angle), cy + d * math.sin(angle)
                
                if self.geom_mode == self.SQUARE:
                    poly = self.get_square_polygon(nx, ny, r)
                elif self.geom_mode == self.TRIANGLE:
                    poly = self.get_triangle_polygon(nx, ny, r, is_pointing_up=False)
                else:
                    poly = self.get_hexagon_polygon(nx, ny, r)

                if poly.containsPoint(QPointF(pos), Qt.OddEvenFill):
                    self.selected_neighbor = i
                    self.update()
                    
                    val, ok = QInputDialog.getDouble(
                        self, 
                        f"Modifier la cellule voisine {i+1}", 
                        f"Entrez la valeur de φ pour le Voisin {i+1} ({angles[i]}°) :",
                        self.phi_neighbors[i], 
                        -100.0, 100.0, 2
                    )
                    
                    if ok:
                        self.cell_clicked.emit(i, val)
                    break


class View3DPyVista(QWidget):
    """Fenêtre 3D représentant le plan z=0, les bâtons φ et les plans de gradient."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.z_scale = 1.0
        self.last_data = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Interacteur 3D PyVista
        self.plotter = QtInteractor(self)
        layout.addWidget(self.plotter.interactor)
        
        # Fond blanc pour la vue 3D
        self.plotter.set_background("white")
        self.plotter.add_axes()

        # Contrôle de l'échelle Oz
        ctrl_layout = QHBoxLayout()
        ctrl_layout.setContentsMargins(10, 5, 10, 5)
        
        lbl_scale = QLabel("Échelle Oz :")
        lbl_scale.setStyleSheet("color: #222222; font-weight: bold; font-size: 12px;")
        
        self.spin_scale_z = QDoubleSpinBox()
        self.spin_scale_z.setRange(0.1, 10.0)
        self.spin_scale_z.setSingleStep(0.1)
        self.spin_scale_z.setValue(1.0)
        self.spin_scale_z.setDecimals(1)
        self.spin_scale_z.setSuffix(" x")
        self.spin_scale_z.setStyleSheet("""
            QDoubleSpinBox {
                background-color: #ffffff;
                color: #222222;
                font-weight: bold;
                font-size: 12px;
                border: 1px solid #cccccc;
                padding: 3px;
                border-radius: 3px;
            }
            QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {
                width: 18px;
            }
        """)
        self.spin_scale_z.valueChanged.connect(self.on_scale_changed)

        ctrl_layout.addWidget(lbl_scale)
        ctrl_layout.addWidget(self.spin_scale_z)
        ctrl_layout.addStretch()

        ctrl_container = QWidget()
        ctrl_container.setStyleSheet("background-color: #f5f5f5; border-top: 1px solid #e0e0e0;")
        ctrl_container.setLayout(ctrl_layout)
        layout.addWidget(ctrl_container)

    def on_scale_changed(self, value):
        self.z_scale = value
        if self.last_data:
            self.update_3d_scene(*self.last_data, reset_cam=False)

    def update_3d_scene(self, geom_mode, phi_0, phi_neighbors, grad_x, grad_y, alpha_0, reset_cam=True):
        self.last_data = (geom_mode, phi_0, phi_neighbors, grad_x, grad_y, alpha_0)
        self.plotter.clear()

        if geom_mode == GeometryCanvas.SQUARE:
            angles = [0, 90, 180, 270]
            dist = 1.0
        elif geom_mode == GeometryCanvas.TRIANGLE:
            angles = [90, 210, 330]
            dist = 1.0
        else:
            angles = [0, 60, 120, 180, 240, 300]
            dist = 1.0

        centers = [(0.0, 0.0, phi_0)]
        for k, ang in enumerate(angles):
            rad = math.radians(ang)
            cx = dist * math.cos(rad)
            cy = dist * math.sin(rad)
            centers.append((cx, cy, phi_neighbors[k]))

        # 1. Plan de base (z = 0)
        grid_x_base, grid_y_base = np.meshgrid(np.linspace(-1.6, 1.6, 20), np.linspace(-1.6, 1.6, 20))
        grid_z_base = np.zeros_like(grid_x_base)
        base_plane = pv.StructuredGrid(grid_x_base, grid_y_base, grid_z_base)
        
        self.plotter.add_mesh(
            base_plane, 
            color="#cccccc", 
            opacity=0.35, 
            show_edges=True, 
            edge_color="#888888",
            label="Plan de référence z=0"
        )

        for cx, cy, _ in centers:
            disc = pv.Disc(center=(cx, cy, 0.0), inner=0.0, outer=0.25, r_res=1, c_res=20)
            self.plotter.add_mesh(disc, color="#bbbbbb", opacity=0.4, show_edges=True)

        # 2. Bâtons des valeurs φ
        for i, (cx, cy, phi_val) in enumerate(centers):
            color = "#d97706" if i == 0 else "#0284c7"
            scaled_z = phi_val * self.z_scale

            p1 = np.array([cx, cy, 0.0])
            p2 = np.array([cx, cy, scaled_z])
            
            if np.isclose(scaled_z, 0.0):
                p2 = np.array([cx, cy, 0.02 * self.z_scale])

            line = pv.Line(p1, p2)
            tube = line.tube(radius=0.03)
            self.plotter.add_mesh(tube, color=color, smooth_shading=True)
            
            sphere = pv.Sphere(radius=0.06, center=p2)
            self.plotter.add_mesh(sphere, color=color)

            label = f"φ0={phi_val:.2f}" if i == 0 else f"φ{i}={phi_val:.2f}"
            offset_z = 0.15 * (1.0 if scaled_z >= 0 else -1.0)
            self.plotter.add_point_labels([p2 + np.array([0, 0, offset_z])], [label], font_size=10, point_color=color)

        # 3. Plan du Gradient non limité : z = φ₀ + ∇φ₀ · r
        grid_x, grid_y = np.meshgrid(np.linspace(-1.5, 1.5, 25), np.linspace(-1.5, 1.5, 25))
        grid_z_unlim = (phi_0 + grad_x * grid_x + grad_y * grid_y) * self.z_scale
        plane_unlim = pv.StructuredGrid(grid_x, grid_y, grid_z_unlim)
        
        self.plotter.add_mesh(
            plane_unlim, 
            color="#0284c7", 
            opacity=0.35, 
            show_edges=True, 
            edge_color="#0369a1",
            label="Plan Gradient non limité"
        )

        # 4. Plan du Gradient limité : z = φ₀ + α₀ * (∇φ₀ · r)
        grid_z_lim = (phi_0 + alpha_0 * (grad_x * grid_x + grad_y * grid_y)) * self.z_scale
        plane_lim = pv.StructuredGrid(grid_x, grid_y, grid_z_lim)
        
        self.plotter.add_mesh(
            plane_lim, 
            color="#dc2626", 
            opacity=0.45, 
            show_edges=True, 
            edge_color="#991b1b",
            label="Plan Gradient limité (Barth-Jespersen)"
        )

        self.plotter.add_legend(bcolor=(0.95, 0.95, 0.95, 0.9), size=(0.32, 0.18))
        
        if reset_cam:
            self.plotter.reset_camera()


class SlopeLimiterApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Démonstrateur Limiteur de Pente 2D / 3D — Barth-Jespersen")
        self.resize(1280, 720)
        self.init_ui()

    def init_ui(self):
        splitter = QSplitter(Qt.Horizontal)
        self.setCentralWidget(splitter)

        # --- PANNEAU DE GAUCHE (Interface 2D) ---
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)

        self.combo_geometry = QComboBox()
        self.combo_geometry.addItems([
            " Cellule carrée (4 voisins jointifs - N=4)",
            " Cellule triangulaire (3 voisins jointifs - N=3)",
            " Cellule hexagonale (6 voisins jointifs - N=6)"
        ])
        self.combo_geometry.setStyleSheet("font-size: 13px; font-weight: bold; padding: 3px;")
        self.combo_geometry.currentIndexChanged.connect(self.on_geometry_changed)
        left_layout.addWidget(self.combo_geometry)

        # Message d'instruction à l'attention de l'utilisateur
        lbl_instruction = QLabel("Cliquez directement sur une cellule voisine (en bleu) pour modifier sa valeur φ.")
        lbl_instruction.setStyleSheet("""
            background-color: #e0f2fe; 
            color: #0369a1; 
            font-size: 11px; 
            font-weight: bold; 
            padding: 6px; 
            border: 1px solid #bae6fd; 
            border-radius: 4px;
            margin-top: 2px;
            margin-bottom: 2px;
        """)
        lbl_instruction.setAlignment(Qt.AlignCenter)
        left_layout.addWidget(lbl_instruction)

        self.canvas = GeometryCanvas()
        self.canvas.cell_clicked.connect(self.on_canvas_cell_clicked)
        left_layout.addWidget(self.canvas, 2)

        results_group = QGroupBox("Résultats du calcul (Cellule centrale φ₀ = 0.00)")
        results_group.setStyleSheet("QGroupBox { font-size: 13px; font-weight: bold; color: #333; }")
        results_layout = QGridLayout(results_group)

        self.lbl_min_max = QLabel()
        self.lbl_alpha = QLabel()
        self.lbl_grad = QLabel()

        for lbl in (self.lbl_min_max, self.lbl_alpha, self.lbl_grad):
            lbl.setStyleSheet("font-size: 12px; padding: 1px;")

        results_layout.addWidget(self.lbl_min_max, 0, 0)
        results_layout.addWidget(self.lbl_grad, 0, 1)
        results_layout.addWidget(self.lbl_alpha, 1, 0, 1, 2)

        lbl_faces_header = QLabel("Valeurs aux faces φ_f :")
        lbl_faces_header.setStyleSheet("font-size: 12px; font-weight: bold; margin-top: 4px;")
        results_layout.addWidget(lbl_faces_header, 2, 0, 1, 2)

        self.lbl_faces = []
        for i in range(6):
            lbl = QLabel()
            lbl.setStyleSheet("font-size: 11px; padding: 1px;")
            self.lbl_faces.append(lbl)
            results_layout.addWidget(lbl, 3 + i // 2, i % 2)

        left_layout.addWidget(results_group, 1)

        # --- PANNEAU DE DROITE (Vue 3D PyVista) ---
        self.view_3d = View3DPyVista()

        splitter.addWidget(left_widget)
        splitter.addWidget(self.view_3d)
        splitter.setSizes([550, 730])

        self.compute()

    def on_geometry_changed(self, index):
        self.canvas.set_geometry_mode(index)
        self.compute(reset_cam=True)

    def on_canvas_cell_clicked(self, index, new_value):
        self.canvas.phi_neighbors[index] = new_value
        self.compute(reset_cam=False)

    def compute(self, reset_cam=True):
        phi_0 = 0.0
        phi_neighbors = self.canvas.phi_neighbors
        N = len(phi_neighbors)
        
        if self.canvas.geom_mode == GeometryCanvas.SQUARE:
            angles = [0, 90, 180, 270]
        elif self.canvas.geom_mode == GeometryCanvas.TRIANGLE:
            angles = [90, 210, 330]
        else:
            angles = [0, 60, 120, 180, 240, 300]

        # 1. Bornes locales min / max
        all_vals = [phi_0] + phi_neighbors
        phi_min = min(all_vals)
        phi_max = max(all_vals)

        # 2. Gradient au centre : ∇φ₀ = (2/N) ∑ φ_k n_k
        grad_x = (2.0 / N) * sum(phi_neighbors[k] * math.cos(math.radians(angles[k])) for k in range(N))
        grad_y = (2.0 / N) * sum(phi_neighbors[k] * math.sin(math.radians(angles[k])) for k in range(N))

        # 3. Reconstruction non limitée & facteurs θ_k
        phi_faces_unlim = []
        theta_k = []

        for k in range(N):
            nx = math.cos(math.radians(angles[k]))
            ny = math.sin(math.radians(angles[k]))
            r_x, r_y = 0.5 * nx, 0.5 * ny
            
            delta_phi = grad_x * r_x + grad_y * r_y
            phi_f = phi_0 + delta_phi
            phi_faces_unlim.append(phi_f)

            if delta_phi > 1e-12:
                th = min(1.0, (phi_max - phi_0) / delta_phi)
            elif delta_phi < -1e-12:
                th = min(1.0, (phi_min - phi_0) / delta_phi)
            else:
                th = 1.0
            theta_k.append(th)

        # α₀ global
        alpha_0 = min(theta_k)

        # 4. Valeurs limitées finales
        phi_faces_lim = [phi_0 + alpha_0 * (f - phi_0) for f in phi_faces_unlim]

        # 5. Mises à jour textuelles UI
        self.lbl_min_max.setText(f"<b>min(φ)</b> = {phi_min:.2f} &nbsp;&nbsp;|&nbsp;&nbsp; <b>max(φ)</b> = {phi_max:.2f}")
        self.lbl_grad.setText(f"<b>∇φ₀</b> = (∂x = {grad_x:.4f}, ∂y = {grad_y:.4f})")
        
        alpha_color = "red" if alpha_0 < 0.999 else "green"
        self.lbl_alpha.setText(f"<b>α₀ (Limiteur Barth-Jespersen)</b> = <font color='{alpha_color}' size='3'><b>{alpha_0:.4f}</b></font>")

        for k in range(6):
            if k < N:
                self.lbl_faces[k].setVisible(True)
                unlim = phi_faces_unlim[k]
                lim = phi_faces_lim[k]
                is_limited = abs(lim - unlim) > 1e-4

                if is_limited:
                    text = f"Face {k+1} ({angles[k]}°) : <font color='red'><b>φ_lim = {lim:.3f}</b></font> <font color='#888'>(non limité : {unlim:.3f})</font>"
                else:
                    text = f"Face {k+1} ({angles[k]}°) : <font color='green'><b>φ_lim = {lim:.3f}</b></font> (identique)"

                self.lbl_faces[k].setText(text)
            else:
                self.lbl_faces[k].setVisible(False)

        self.canvas.update_values(phi_faces_unlim, phi_faces_lim)

        # 6. Mise à jour de la scène 3D
        self.view_3d.update_3d_scene(self.canvas.geom_mode, phi_0, phi_neighbors, grad_x, grad_y, alpha_0, reset_cam=reset_cam)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SlopeLimiterApp()
    window.show()
    sys.exit(app.exec_())