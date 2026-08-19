#include <QApplication>
#include <QMainWindow>
#include <QWidget>
#include <QVBoxLayout>
#include <QHBoxLayout>
#include <QGridLayout>
#include <QLabel>
#include <QGroupBox>
#include <QComboBox>
#include <QSplitter>
#include <QDoubleSpinBox>
#include <QInputDialog>
#include <QPainter>
#include <QPolygonF>
#include <QPen>
#include <QBrush>
#include <QFont>
#include <QColor>
#include <QMouseEvent>

#include <QVTKOpenGLNativeWidget.h>
#include <vtkGenericOpenGLRenderWindow.h>
#include <vtkRenderer.h>
#include <vtkStructuredGrid.h>
#include <vtkPoints.h>
#include <vtkPolyDataMapper.h>
#include <vtkDataSetMapper.h>
#include <vtkActor.h>
#include <vtkProperty.h>
#include <vtkLineSource.h>
#include <vtkTubeFilter.h>
#include <vtkSphereSource.h>
#include <vtkDiskSource.h>
#include <vtkBillboardTextActor3D.h>
#include <vtkTextProperty.h>
#include <vtkAxesActor.h>
#include <vtkOrientationMarkerWidget.h>

#include <cmath>
#include <vector>
#include <string>
#include <sstream>
#include <iomanip>
#include <algorithm>
#include <functional>

constexpr double PI = 3.14159265358979323846;

inline double degToRad(double deg) {
    return deg * PI / 180.0;
}

// -----------------------------------------------------------------------------
// 1. GeometryCanvas (Composant 2D)
// -----------------------------------------------------------------------------
class GeometryCanvas : public QWidget {
    Q_OBJECT

public:
    enum GeomMode { SQUARE = 0, TRIANGLE = 1, HEXAGON = 2 };

    explicit GeometryCanvas(QWidget* parent = nullptr) : QWidget(parent) {
        setMinimumSize(300, 220);
        sq_neighbors = {1.0, 0.0, -5.0, -6.0};
        tri_neighbors = {1.0, -5.0, -6.0};
        hex_neighbors = {1.0, 0.0, -5.0, -6.0, -5.0, 0.0};
    }

    GeomMode geom_mode = SQUARE;
    double phi_center = 0.0;
    std::vector<double> sq_neighbors;
    std::vector<double> tri_neighbors;
    std::vector<double> hex_neighbors;
    std::vector<double> phi_faces_unlim;
    std::vector<double> phi_faces_lim;
    int selected_neighbor = -1;

    std::vector<double>& get_phi_neighbors() {
        if (geom_mode == SQUARE) return sq_neighbors;
        if (geom_mode == TRIANGLE) return tri_neighbors;
        return hex_neighbors;
    }

    void set_geometry_mode(int mode_index) {
        geom_mode = static_cast<GeomMode>(mode_index);
        selected_neighbor = -1;
        update();
    }

    void update_values(const std::vector<double>& unlim, const std::vector<double>& lim) {
        phi_faces_unlim = unlim;
        phi_faces_lim = lim;
        update();
    }

signals:
    void cell_clicked(int index, double value);

protected:
    QPolygonF get_square_polygon(double cx, double cy, double radius) {
        QPolygonF poly;
        for (int i = 0; i < 4; ++i) {
            double angle = degToRad(90 * i + 45);
            poly << QPointF(cx + radius * std::cos(angle), cy + radius * std::sin(angle));
        }
        return poly;
    }

    QPolygonF get_triangle_polygon(double cx, double cy, double radius, bool is_pointing_up = true) {
        QPolygonF poly;
        std::vector<double> base_angles = is_pointing_up ? std::vector<double>{-90, 30, 150} : std::vector<double>{90, 210, 330};
        for (double angle_deg : base_angles) {
            double angle = degToRad(angle_deg);
            poly << QPointF(cx + radius * std::cos(angle), cy + radius * std::sin(angle));
        }
        return poly;
    }

    QPolygonF get_hexagon_polygon(double cx, double cy, double radius) {
        QPolygonF poly;
        for (int i = 0; i < 6; ++i) {
            double angle = degToRad(60 * i + 30);
            poly << QPointF(cx + radius * std::cos(angle), cy + radius * std::sin(angle));
        }
        return poly;
    }

    void draw_cell(QPainter& painter, const QPolygonF& poly, double cx, double cy, const QColor& fill_color, double val, bool is_selected) {
        painter.setBrush(QBrush(fill_color));
        if (is_selected) {
            painter.setPen(QPen(QColor(0, 102, 204), 3.5));
        } else {
            painter.setPen(QPen(Qt::black, 2));
        }
        painter.drawPolygon(poly);

        painter.setPen(QPen(Qt::black));
        painter.setFont(QFont("Arial", 10, QFont::Bold));
        
        std::stringstream ss;
        ss << std::fixed << std::setprecision(2) << val;
        painter.drawText(int(cx - 35), int(cy - 12), 70, 24, Qt::AlignCenter, QString::fromStdString(ss.str()));
    }

    void draw_face_labels(QPainter& painter, double cx, double cy, double dist) {
        if (phi_faces_lim.empty() || phi_faces_unlim.empty()) return;

        std::vector<double> angles;
        if (geom_mode == SQUARE) angles = {0, 90, 180, 270};
        else if (geom_mode == TRIANGLE) angles = {90, 210, 330};
        else angles = {0, 60, 120, 180, 240, 300};

        for (size_t i = 0; i < angles.size(); ++i) {
            double angle = degToRad(angles[i]);
            double fx = cx + dist * std::cos(angle);
            double fy = cy + dist * std::sin(angle);

            bool is_different = std::abs(phi_faces_lim[i] - phi_faces_unlim[i]) > 1e-4;
            if (is_different) {
                painter.setPen(QPen(QColor(220, 0, 0)));
                painter.setFont(QFont("Arial", 9, QFont::Bold));
            } else {
                painter.setPen(QPen(QColor(0, 120, 0)));
                painter.setFont(QFont("Arial", 8));
            }

            std::stringstream ss;
            ss << std::fixed << std::setprecision(2) << phi_faces_lim[i];
            painter.drawText(int(fx - 30), int(fy - 10), 60, 20, Qt::AlignCenter, QString::fromStdString(ss.str()));
        }
    }

    void paintEvent(QPaintEvent*) override {
        QPainter painter(this);
        painter.setRenderHint(QPainter::Antialiasing);

        double cx = width() / 2.0;
        double cy = height() / 2.0;
        const auto& neighbors = (geom_mode == SQUARE) ? sq_neighbors : ((geom_mode == TRIANGLE) ? tri_neighbors : hex_neighbors);

        if (geom_mode == SQUARE) {
            double r = std::min(width(), height()) / 4.8;
            double d = r * std::sqrt(2.0);
            std::vector<double> angles = {0, 90, 180, 270};

            for (size_t i = 0; i < 4; ++i) {
                double ang = degToRad(angles[i]);
                double nx = cx + d * std::cos(ang);
                double ny = cy + d * std::sin(ang);
                QPolygonF poly = get_square_polygon(nx, ny, r);
                draw_cell(painter, poly, nx, ny, QColor(225, 238, 255), neighbors[i], static_cast<int>(i) == selected_neighbor);
            }
            draw_cell(painter, get_square_polygon(cx, cy, r), cx, cy, QColor(255, 243, 205), phi_center, false);
            draw_face_labels(painter, cx, cy, r * 0.5);

        } else if (geom_mode == TRIANGLE) {
            double r = std::min(width(), height()) / 4.5;
            double d = r;
            std::vector<double> angles = {90, 210, 330};

            for (size_t i = 0; i < 3; ++i) {
                double ang = degToRad(angles[i]);
                double nx = cx + d * std::cos(ang);
                double ny = cy + d * std::sin(ang);
                QPolygonF poly = get_triangle_polygon(nx, ny, r, false);
                draw_cell(painter, poly, nx, ny, QColor(225, 238, 255), neighbors[i], static_cast<int>(i) == selected_neighbor);
            }
            draw_cell(painter, get_triangle_polygon(cx, cy, r, true), cx, cy, QColor(255, 243, 205), phi_center, false);
            draw_face_labels(painter, cx, cy, r * 0.35);

        } else {
            double r = std::min(width(), height()) / 5.5;
            double d = r * std::sqrt(3.0);
            std::vector<double> angles = {0, 60, 120, 180, 240, 300};

            for (size_t i = 0; i < 6; ++i) {
                double ang = degToRad(angles[i]);
                double nx = cx + d * std::cos(ang);
                double ny = cy + d * std::sin(ang);
                QPolygonF poly = get_hexagon_polygon(nx, ny, r);
                draw_cell(painter, poly, nx, ny, QColor(225, 238, 255), neighbors[i], static_cast<int>(i) == selected_neighbor);
            }
            draw_cell(painter, get_hexagon_polygon(cx, cy, r), cx, cy, QColor(255, 243, 205), phi_center, false);
            draw_face_labels(painter, cx, cy, r * 0.68);
        }
    }

    void mousePressEvent(QMouseEvent* event) override {
        if (event->button() == Qt::LeftButton) {
            QPointF pos = event->localPos();
            double cx = width() / 2.0;
            double cy = height() / 2.0;

            std::vector<double> angles;
            double r, d;
            if (geom_mode == SQUARE) {
                r = std::min(width(), height()) / 4.8;
                d = r * std::sqrt(2.0);
                angles = {0, 90, 180, 270};
            } else if (geom_mode == TRIANGLE) {
                r = std::min(width(), height()) / 4.5;
                d = r;
                angles = {90, 210, 330};
            } else {
                r = std::min(width(), height()) / 5.5;
                d = r * std::sqrt(3.0);
                angles = {0, 60, 120, 180, 240, 300};
            }

            auto& neighbors = get_phi_neighbors();
            for (size_t i = 0; i < angles.size(); ++i) {
                double ang = degToRad(angles[i]);
                double nx = cx + d * std::cos(ang);
                double ny = cy + d * std::sin(ang);

                QPolygonF poly;
                if (geom_mode == SQUARE) poly = get_square_polygon(nx, ny, r);
                else if (geom_mode == TRIANGLE) poly = get_triangle_polygon(nx, ny, r, false);
                else poly = get_hexagon_polygon(nx, ny, r);

                if (poly.containsPoint(pos, Qt::OddEvenFill)) {
                    selected_neighbor = static_cast<int>(i);
                    update();

                    bool ok = false;
                    QString title = QString("Modifier la cellule voisine %1").arg(i + 1);
                    QString label = QString("Entrez la valeur de φ pour le Voisin %1 (%2°) :").arg(i + 1).arg(angles[i]);
                    double val = QInputDialog::getDouble(this, title, label, neighbors[i], -100.0, 100.0, 2, &ok);

                    if (ok) {
                        emit cell_clicked(static_cast<int>(i), val);
                    }
                    break;
                }
            }
        }
    }
};

// -----------------------------------------------------------------------------
// 2. View3DVTK (Composant 3D VTK)
// -----------------------------------------------------------------------------
class View3DVTK : public QWidget {
    Q_OBJECT

public:
    explicit View3DVTK(QWidget* parent = nullptr) : QWidget(parent) {
        QVBoxLayout* layout = new QVBoxLayout(this);
        layout->setContentsMargins(0, 0, 0, 0);

        vtkWidget = new QVTKOpenGLNativeWidget(this);
        layout->addWidget(vtkWidget, 1);

        renderWindow = vtkSmartPointer<vtkGenericOpenGLRenderWindow>::New();
        vtkWidget->setRenderWindow(renderWindow);

        renderer = vtkSmartPointer<vtkRenderer>::New();
        renderer->SetBackground(1.0, 1.0, 1.0);
        renderWindow->AddRenderer(renderer);

        // Axes 3D
        auto axes = vtkSmartPointer<vtkAxesActor>::New();
        axesWidget = vtkSmartPointer<vtkOrientationMarkerWidget>::New();
        axesWidget->SetOrientationMarker(axes);
        axesWidget->SetInteractor(renderWindow->GetInteractor());
        axesWidget->SetViewport(0.0, 0.0, 0.2, 0.2);
        axesWidget->SetEnabled(1);
        axesWidget->InteractiveOff();

        // Échelle Oz
        QHBoxLayout* ctrl_layout = new QHBoxLayout();
        ctrl_layout->setContentsMargins(10, 5, 10, 5);

        QLabel* lbl_scale = new QLabel("Échelle Oz :");
        lbl_scale->setStyleSheet("color: #222222; font-weight: bold; font-size: 12px;");

        spin_scale_z = new QDoubleSpinBox();
        spin_scale_z->setRange(0.1, 10.0);
        spin_scale_z->setSingleStep(0.1);
        spin_scale_z->setValue(1.0);
        spin_scale_z->setDecimals(1);
        spin_scale_z->setSuffix(" x");
        spin_scale_z->setStyleSheet(
            "QDoubleSpinBox { background-color: #ffffff; color: #222222; font-weight: bold; font-size: 12px; border: 1px solid #cccccc; padding: 3px; border-radius: 3px; }"
            "QDoubleSpinBox::up-button, QDoubleSpinBox::down-button { width: 18px; }"
        );

        connect(spin_scale_z, QOverload<double>::of(&QDoubleSpinBox::valueChanged), [this](double val) {
            z_scale = val;
            if (has_last_data) {
                update_3d_scene(last_geom_mode, last_phi_0, last_phi_neighbors, last_grad_x, last_grad_y, last_alpha_0, false);
            }
        });

        ctrl_layout->addWidget(lbl_scale);
        ctrl_layout->addWidget(spin_scale_z);
        ctrl_layout->addStretch();

        QWidget* ctrl_container = new QWidget();
        ctrl_container->setStyleSheet("background-color: #f5f5f5; border-top: 1px solid #e0e0e0;");
        ctrl_container->setLayout(ctrl_layout);
        layout->addWidget(ctrl_container, 0);
    }

    void update_3d_scene(int geom_mode, double phi_0, const std::vector<double>& phi_neighbors, 
                         double grad_x, double grad_y, double alpha_0, bool reset_cam = true) {
        last_geom_mode = geom_mode;
        last_phi_0 = phi_0;
        last_phi_neighbors = phi_neighbors;
        last_grad_x = grad_x;
        last_grad_y = grad_y;
        last_alpha_0 = alpha_0;
        has_last_data = true;

        renderer->RemoveAllViewProps();

        std::vector<double> angles;
        if (geom_mode == GeometryCanvas::SQUARE) angles = {0, 90, 180, 270};
        else if (geom_mode == GeometryCanvas::TRIANGLE) angles = {90, 210, 330};
        else angles = {0, 60, 120, 180, 240, 300};

        struct Point3D { double x, y, z; };
        std::vector<Point3D> centers = {{0.0, 0.0, phi_0}};
        for (size_t k = 0; k < angles.size(); ++k) {
            double rad = degToRad(angles[k]);
            centers.push_back({std::cos(rad), std::sin(rad), phi_neighbors[k]});
        }

        // 1. Plan de base (z = 0)
        auto baseGrid = create_structured_plane(-1.6, 1.6, -1.6, 1.6, 20, 20, [](double, double) { return 0.0; });
        auto baseMapper = vtkSmartPointer<vtkDataSetMapper>::New();
        baseMapper->SetInputData(baseGrid);
        
        auto baseActor = vtkSmartPointer<vtkActor>::New();
        baseActor->SetMapper(baseMapper);
        baseActor->GetProperty()->SetColor(0.8, 0.8, 0.8);
        baseActor->GetProperty()->SetOpacity(0.35);
        baseActor->GetProperty()->SetRepresentationToWireframe();
        renderer->AddActor(baseActor);

        for (const auto& c : centers) {
            auto disc = vtkSmartPointer<vtkDiskSource>::New();
            disc->SetInnerRadius(0.0);
            disc->SetOuterRadius(0.25);
            disc->SetRadialResolution(1);
            disc->SetCircumferentialResolution(20);

            auto discMapper = vtkSmartPointer<vtkPolyDataMapper>::New();
            discMapper->SetInputConnection(disc->GetOutputPort());

            auto discActor = vtkSmartPointer<vtkActor>::New();
            discActor->SetMapper(discMapper);
            discActor->SetPosition(c.x, c.y, 0.0);
            discActor->GetProperty()->SetColor(0.73, 0.73, 0.73);
            discActor->GetProperty()->SetOpacity(0.4);
            renderer->AddActor(discActor);
        }

        // 2. Bâtons des valeurs phi
        for (size_t i = 0; i < centers.size(); ++i) {
            double scaled_z = centers[i].z * z_scale;
            double p2_z = std::abs(scaled_z) < 1e-6 ? 0.02 * z_scale : scaled_z;

            auto line = vtkSmartPointer<vtkLineSource>::New();
            line->SetPoint1(centers[i].x, centers[i].y, 0.0);
            line->SetPoint2(centers[i].x, centers[i].y, p2_z);

            auto tube = vtkSmartPointer<vtkTubeFilter>::New();
            tube->SetInputConnection(line->GetOutputPort());
            tube->SetRadius(0.03);
            tube->SetNumberOfSides(16);

            auto tubeMapper = vtkSmartPointer<vtkPolyDataMapper>::New();
            tubeMapper->SetInputConnection(tube->GetOutputPort());

            auto tubeActor = vtkSmartPointer<vtkActor>::New();
            tubeActor->SetMapper(tubeMapper);

            auto sphere = vtkSmartPointer<vtkSphereSource>::New();
            sphere->SetCenter(centers[i].x, centers[i].y, p2_z);
            sphere->SetRadius(0.06);

            auto sphereMapper = vtkSmartPointer<vtkPolyDataMapper>::New();
            sphereMapper->SetInputConnection(sphere->GetOutputPort());

            auto sphereActor = vtkSmartPointer<vtkActor>::New();
            sphereActor->SetMapper(sphereMapper);

            if (i == 0) {
                tubeActor->GetProperty()->SetColor(0.85, 0.46, 0.02);   // Orange
                sphereActor->GetProperty()->SetColor(0.85, 0.46, 0.02);
            } else {
                tubeActor->GetProperty()->SetColor(0.0, 0.52, 0.78);   // Bleu
                sphereActor->GetProperty()->SetColor(0.0, 0.52, 0.78);
            }

            renderer->AddActor(tubeActor);
            renderer->AddActor(sphereActor);

            // Étiquettes 3D
            auto textActor = vtkSmartPointer<vtkBillboardTextActor3D>::New();
            std::stringstream ss;
            ss << (i == 0 ? "phi0=" : "phi") << (i == 0 ? "" : std::to_string(i) + "=") 
               << std::fixed << std::setprecision(2) << centers[i].z;
            textActor->SetInput(ss.str().c_str());
            
            double offset_z = 0.15 * (scaled_z >= 0 ? 1.0 : -1.0);
            textActor->SetPosition(centers[i].x, centers[i].y, p2_z + offset_z);
            textActor->GetTextProperty()->SetFontSize(12);
            textActor->GetTextProperty()->SetBold(1);
            if (i == 0) textActor->GetTextProperty()->SetColor(0.85, 0.46, 0.02);
            else textActor->GetTextProperty()->SetColor(0.0, 0.52, 0.78);

            renderer->AddActor(textActor);
        }

        // 3. Plan Gradient non limité
        auto gridUnlim = create_structured_plane(-1.5, 1.5, -1.5, 1.5, 25, 25, [&](double x, double y) {
            return (phi_0 + grad_x * x + grad_y * y) * z_scale;
        });
        auto unlimMapper = vtkSmartPointer<vtkDataSetMapper>::New();
        unlimMapper->SetInputData(gridUnlim);

        auto unlimActor = vtkSmartPointer<vtkActor>::New();
        unlimActor->SetMapper(unlimMapper);
        unlimActor->GetProperty()->SetColor(0.0, 0.52, 0.78);
        unlimActor->GetProperty()->SetOpacity(0.35);
        renderer->AddActor(unlimActor);

        // 4. Plan Gradient limité
        auto gridLim = create_structured_plane(-1.5, 1.5, -1.5, 1.5, 25, 25, [&](double x, double y) {
            return (phi_0 + alpha_0 * (grad_x * x + grad_y * y)) * z_scale;
        });
        auto limMapper = vtkSmartPointer<vtkDataSetMapper>::New();
        limMapper->SetInputData(gridLim);

        auto limActor = vtkSmartPointer<vtkActor>::New();
        limActor->SetMapper(limMapper);
        limActor->GetProperty()->SetColor(0.86, 0.15, 0.15);
        limActor->GetProperty()->SetOpacity(0.45);
        renderer->AddActor(limActor);

        if (reset_cam) {
            renderer->ResetCamera();
        }
        renderWindow->Render();
    }

private:
    QVTKOpenGLNativeWidget* vtkWidget;
    vtkSmartPointer<vtkGenericOpenGLRenderWindow> renderWindow;
    vtkSmartPointer<vtkRenderer> renderer;
    vtkSmartPointer<vtkOrientationMarkerWidget> axesWidget;
    QDoubleSpinBox* spin_scale_z;

    double z_scale = 1.0;
    bool has_last_data = false;
    int last_geom_mode = 0;
    double last_phi_0 = 0.0;
    std::vector<double> last_phi_neighbors;
    double last_grad_x = 0.0;
    double last_grad_y = 0.0;
    double last_alpha_0 = 1.0;

    vtkSmartPointer<vtkStructuredGrid> create_structured_plane(double xmin, double xmax, double ymin, double ymax, 
                                                              int nx, int ny, std::function<double(double, double)> zFunc) {
        auto grid = vtkSmartPointer<vtkStructuredGrid>::New();
        grid->SetDimensions(nx, ny, 1);

        auto points = vtkSmartPointer<vtkPoints>::New();
        double dx = (xmax - xmin) / (nx - 1);
        double dy = (ymax - ymin) / (ny - 1);

        for (int j = 0; j < ny; ++j) {
            double y = ymin + j * dy;
            for (int i = 0; i < nx; ++i) {
                double x = xmin + i * dx;
                double z = zFunc(x, y);
                points->InsertNextPoint(x, y, z);
            }
        }
        grid->SetPoints(points);
        return grid;
    }
};

// -----------------------------------------------------------------------------
// 3. SlopeLimiterApp (Fenêtre principale)
// -----------------------------------------------------------------------------
class SlopeLimiterApp : public QMainWindow {
    Q_OBJECT

public:
    SlopeLimiterApp() {
        setWindowTitle("Démonstrateur Limiteur de Pente 2D / 3D — Barth-Jespersen");
        resize(1280, 720);
        init_ui();
    }

private:
    QComboBox* combo_geometry;
    GeometryCanvas* canvas;
    View3DVTK* view_3d;
    QLabel* lbl_min_max;
    QLabel* lbl_alpha;
    QLabel* lbl_grad;
    std::vector<QLabel*> lbl_faces;

    void init_ui() {
        QSplitter* splitter = new QSplitter(Qt::Horizontal, this);
        setCentralWidget(splitter);

        // --- PANNEAU DE GAUCHE ---
        QWidget* left_widget = new QWidget();
        QVBoxLayout* left_layout = new QVBoxLayout(left_widget);

        combo_geometry = new QComboBox();
        combo_geometry->addItem(" Cellule carrée (4 voisins jointifs - N=4)");
        combo_geometry->addItem(" Cellule triangulaire (3 voisins jointifs - N=3)");
        combo_geometry->addItem(" Cellule hexagonale (6 voisins jointifs - N=6)");
        combo_geometry->setStyleSheet("font-size: 13px; font-weight: bold; padding: 3px;");
        
        connect(combo_geometry, QOverload<int>::of(&QComboBox::currentIndexChanged), [this](int idx) {
            canvas->set_geometry_mode(idx);
            compute(true);
        });
        left_layout->addWidget(combo_geometry);

        QLabel* lbl_instruction = new QLabel("Cliquez directement sur une cellule voisine (en bleu) pour modifier sa valeur φ.");
        lbl_instruction->setStyleSheet(
            "background-color: #e0f2fe; color: #0369a1; font-size: 11px; font-weight: bold; "
            "padding: 6px; border: 1px solid #bae6fd; border-radius: 4px; margin-top: 2px; margin-bottom: 2px;"
        );
        lbl_instruction->setAlignment(Qt::AlignCenter);
        left_layout->addWidget(lbl_instruction);

        canvas = new GeometryCanvas();
        connect(canvas, &GeometryCanvas::cell_clicked, [this](int idx, double val) {
            canvas->get_phi_neighbors()[idx] = val;
            compute(false);
        });
        left_layout->addWidget(canvas, 1);

        QGroupBox* results_group = new QGroupBox("Résultats du calcul (Cellule centrale φ₀ = 0.00)");
        results_group->setStyleSheet("QGroupBox { font-size: 13px; font-weight: bold; color: #333; }");
        QGridLayout* results_layout = new QGridLayout(results_group);

        lbl_min_max = new QLabel();
        lbl_alpha = new QLabel();
        lbl_grad = new QLabel();

        for (auto* lbl : {lbl_min_max, lbl_alpha, lbl_grad}) {
            lbl->setStyleSheet("font-size: 12px; padding: 1px;");
        }

        results_layout->addWidget(lbl_min_max, 0, 0);
        results_layout->addWidget(lbl_grad, 0, 1);
        results_layout->addWidget(lbl_alpha, 1, 0, 1, 2);

        QLabel* lbl_faces_header = new QLabel("Valeurs aux faces φ_f :");
        lbl_faces_header->setStyleSheet("font-size: 12px; font-weight: bold; margin-top: 4px;");
        results_layout->addWidget(lbl_faces_header, 2, 0, 1, 2);

        for (int i = 0; i < 6; ++i) {
            QLabel* lbl = new QLabel();
            lbl->setStyleSheet("font-size: 11px; padding: 1px;");
            lbl_faces.push_back(lbl);
            results_layout->addWidget(lbl, 3 + i / 2, i % 2);
        }

        left_layout->addWidget(results_group, 0);

        // --- PANNEAU DE DROITE ---
        view_3d = new View3DVTK();

        splitter->addWidget(left_widget);
        splitter->addWidget(view_3d);
        splitter->setSizes({550, 730});

        compute(true);
    }

    void compute(bool reset_cam = true) {
        double phi_0 = 0.0;
        const auto& phi_neighbors = canvas->get_phi_neighbors();
        size_t N = phi_neighbors.size();

        std::vector<double> angles;
        if (canvas->geom_mode == GeometryCanvas::SQUARE) angles = {0, 90, 180, 270};
        else if (canvas->geom_mode == GeometryCanvas::TRIANGLE) angles = {90, 210, 330};
        else angles = {0, 60, 120, 180, 240, 300};

        // 1. Min / Max locaux
        double phi_min = phi_0;
        double phi_max = phi_0;
        for (double val : phi_neighbors) {
            phi_min = std::min(phi_min, val);
            phi_max = std::max(phi_max, val);
        }

        // 2. Gradient au centre
        double grad_x = 0.0;
        double grad_y = 0.0;
        for (size_t k = 0; k < N; ++k) {
            double rad = degToRad(angles[k]);
            grad_x += phi_neighbors[k] * std::cos(rad);
            grad_y += phi_neighbors[k] * std::sin(rad);
        }
        grad_x *= (2.0 / static_cast<double>(N));
        grad_y *= (2.0 / static_cast<double>(N));

        // 3. Facteurs theta_k & phi non limités
        std::vector<double> phi_faces_unlim;
        std::vector<double> theta_k;

        for (size_t k = 0; k < N; ++k) {
            double rad = degToRad(angles[k]);
            double rx = 0.5 * std::cos(rad);
            double ry = 0.5 * std::sin(rad);

            double delta_phi = grad_x * rx + grad_y * ry;
            double phi_f = phi_0 + delta_phi;
            phi_faces_unlim.push_back(phi_f);

            double th = 1.0;
            if (delta_phi > 1e-12) {
                th = std::min(1.0, (phi_max - phi_0) / delta_phi);
            } else if (delta_phi < -1e-12) {
                th = std::min(1.0, (phi_min - phi_0) / delta_phi);
            }
            theta_k.push_back(th);
        }

        // Limiteur global alpha_0
        double alpha_0 = *std::min_element(theta_k.begin(), theta_k.end());

        // 4. Valeurs limitées
        std::vector<double> phi_faces_lim;
        for (double f : phi_faces_unlim) {
            phi_faces_lim.push_back(phi_0 + alpha_0 * (f - phi_0));
        }

        // 5. Mise à jour de l'UI
        std::stringstream ss_min_max, ss_grad, ss_alpha;
        ss_min_max << "<b>min(φ)</b> = " << std::fixed << std::setprecision(2) << phi_min 
                   << " &nbsp;&nbsp;|&nbsp;&nbsp; <b>max(φ)</b> = " << phi_max;
        lbl_min_max->setText(QString::fromStdString(ss_min_max.str()));

        ss_grad << "<b>∇φ₀</b> = (∂x = " << std::fixed << std::setprecision(4) << grad_x 
                << ", ∂y = " << grad_y << ")";
        lbl_grad->setText(QString::fromStdString(ss_grad.str()));

        std::string alpha_color = (alpha_0 < 0.999) ? "red" : "green";
        ss_alpha << "<b>α₀ (Limiteur Barth-Jespersen)</b> = <font color='" << alpha_color 
                 << "' size='3'><b>" << std::fixed << std::setprecision(4) << alpha_0 << "</b></font>";
        lbl_alpha->setText(QString::fromStdString(ss_alpha.str()));

        for (size_t k = 0; k < 6; ++k) {
            if (k < N) {
                lbl_faces[k]->setVisible(true);
                double unlim = phi_faces_unlim[k];
                double lim = phi_faces_lim[k];
                bool is_limited = std::abs(lim - unlim) > 1e-4;

                std::stringstream ss;
                ss << "Face " << (k + 1) << " (" << static_cast<int>(angles[k]) << "°) : ";
                if (is_limited) {
                    ss << "<font color='red'><b>φ_lim = " << std::fixed << std::setprecision(3) << lim 
                       << "</b></font> <font color='#888'>(non limité : " << unlim << ")</font>";
                } else {
                    ss << "<font color='green'><b>φ_lim = " << std::fixed << std::setprecision(3) << lim 
                       << "</b></font> (identique)";
                }
                lbl_faces[k]->setText(QString::fromStdString(ss.str()));
            } else {
                lbl_faces[k]->setVisible(false);
            }
        }

        canvas->update_values(phi_faces_unlim, phi_faces_lim);

        // 6. Rendu 3D
        view_3d->update_3d_scene(canvas->geom_mode, phi_0, phi_neighbors, grad_x, grad_y, alpha_0, reset_cam);
    }
};

#include "main.moc"

int main(int argc, char* argv[]) {
    QApplication app(argc, argv);
    SlopeLimiterApp window;
    window.show();
    return app.exec();
}