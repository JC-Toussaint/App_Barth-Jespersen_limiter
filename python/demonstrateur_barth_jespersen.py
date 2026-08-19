import sys
import math
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget,
                             QVBoxLayout, QLabel, QGroupBox, QGridLayout,
                             QInputDialog, QComboBox)
from PyQt5.QtGui import QPainter, QPolygonF, QColor, QPen, QFont, QBrush
from PyQt5.QtCore import QPointF, Qt, pyqtSignal

class GeometryCanvas(QWidget):
    """Zone d'affichage graphique supportant 3 topologies dans l'ordre : N=4, N=3, N=6."""
    cell_clicked = pyqtSignal(int, float)

    # Identifiants de géométrie réordonnés
    SQUARE = 0    # N = 4
    TRIANGLE = 1  # N = 3
    HEXAGON = 2   # N = 6

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(400, 300)
        self.phi_center = 0.0
        self.geom_mode = self.SQUARE  # Par défaut N=4
        
        # Valeurs par défaut pour chaque géométrie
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
        """Carré régulier orienté à 45°."""
        points = []
        for i in range(4):
            angle = math.radians(90 * i + 45)
            x = center_x + radius * math.cos(angle)
            y = center_y + radius * math.sin(angle)
            points.append(QPointF(x, y))
        return QPolygonF(points)

    def get_triangle_polygon(self, center_x, center_y, radius, is_pointing_up=True):
        """Triangle équilatéral régulier."""
        points = []
        base_angles = [-90, 30, 150] if is_pointing_up else [90, 210, 330]
        for angle_deg in base_angles:
            angle = math.radians(angle_deg)
            x = center_x + radius * math.cos(angle)
            y = center_y + radius * math.sin(angle)
            points.append(QPointF(x, y))
        return QPolygonF(points)

    def get_hexagon_polygon(self, center_x, center_y, radius):
        """Hexagone régulier orienté à 30°."""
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

        else:  # HEXAGON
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


class SlopeLimiterApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Démonstrateur Limiteur de Pente 2D — Barth-Jespersen")
        self.resize(800, 600)
        self.init_ui()

    def init_ui(self):
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)

        # Sélection de la géométrie dans l'ordre N=4, N=3, N=6
        self.combo_geometry = QComboBox()
        self.combo_geometry.addItems([
            " Cellule carrée (4 voisins jointifs - N=4)",
            " Cellule triangulaire (3 voisins jointifs - N=3)",
            " Cellule hexagonale (6 voisins jointifs - N=6)"
        ])
        self.combo_geometry.setStyleSheet("font-size: 13px; font-weight: bold; padding: 3px;")
        self.combo_geometry.currentIndexChanged.connect(self.on_geometry_changed)
        main_layout.addWidget(self.combo_geometry)

        # Zone Graphique
        self.canvas = GeometryCanvas()
        self.canvas.cell_clicked.connect(self.on_canvas_cell_clicked)
        main_layout.addWidget(self.canvas, 2)

        # Panneau de Résultats Inférieur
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

        lbl_faces_header = QLabel("Valeurs aux faces φ_f (cliquez sur une cellule voisine pour la modifier) :")
        lbl_faces_header.setStyleSheet("font-size: 12px; font-weight: bold; margin-top: 4px;")
        results_layout.addWidget(lbl_faces_header, 2, 0, 1, 2)

        self.lbl_faces = []
        for i in range(6):
            lbl = QLabel()
            lbl.setStyleSheet("font-size: 11px; padding: 1px;")
            self.lbl_faces.append(lbl)
            results_layout.addWidget(lbl, 3 + i // 2, i % 2)

        main_layout.addWidget(results_group, 1)

        self.compute()

    def on_geometry_changed(self, index):
        self.canvas.set_geometry_mode(index)
        self.compute()

    def on_canvas_cell_clicked(self, index, new_value):
        self.canvas.phi_neighbors[index] = new_value
        self.compute()

    def compute(self):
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


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SlopeLimiterApp()
    window.show()
    sys.exit(app.exec_())