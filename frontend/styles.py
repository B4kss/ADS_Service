def apply_styles(app):
    """Применяет тёмную тему ко всему приложению"""
    app.setStyleSheet(
        """
        QWidget {
            background-color: #0f1b2d;
            color: #e6ebf2;
            font-size: 13px;
        }
        QMainWindow {
            background-color: #0f1b2d;
        }
        #title {
            font-size: 24px;
            font-weight: bold;
            color: #f0f4fb;
        }
        #subtitle {
            font-size: 14px;
            color: #adc2e3;
        }
        #hint {
            color: #9bb0d3;
        }
        #kpi {
            font-size: 18px;
            font-weight: bold;
            color: #b7d6ff;
        }
        QGroupBox {
            border: 1px solid #274469;
            border-radius: 8px;
            margin-top: 12px;
            padding: 8px;
            font-weight: bold;
            background-color: #11223b;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 3px 0 3px;
            color: #cde0ff;
        }
        QPushButton {
            background-color: #1d3b62;
            border: 1px solid #365f92;
            border-radius: 6px;
            padding: 6px 10px;
        }
        QPushButton:hover {
            background-color: #264d80;
        }
        QLineEdit, QTextEdit, QComboBox, QListWidget, QTableWidget, QDateEdit, QSpinBox, QDoubleSpinBox {
            background-color: #0b1524;
            border: 1px solid #2a4b76;
            border-radius: 5px;
            padding: 4px;
        }
        QTableWidget {
            gridline-color: #274469;
            selection-background-color: #1e4d8a;
            selection-color: #ffffff;
        }
        QHeaderView::section {
            background-color: #122742;
            color: #e6ebf2;
            padding: 4px;
            border: 1px solid #2a4a74;
        }
        QTabWidget::pane {
            border: 1px solid #244062;
            border-radius: 8px;
        }
        QTabBar::tab {
            background: #122742;
            border: 1px solid #2a4a74;
            padding: 7px 12px;
            margin-right: 3px;
        }
        QTabBar::tab:selected {
            background: #1e3f68;
        }
        """
    )