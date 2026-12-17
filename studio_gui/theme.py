"""Hai bảng màu cùng mật độ bố cục."""
def stylesheet(dark):
    if dark:
        base, panel, field, border, text, muted, highlight, stage = (
            "#11151d","#1b212c","#252d3b","#323c4c","#f1f4fb","#aebdd0","#283f60","#10141b")
    else:
        base, panel, field, border, text, muted, highlight, stage = (
            "#e5eaf1","#f7f9fc","#ffffff","#ccd5e1","#14233c","#516884","#d7e8ff","#d2dae5")
    accent = "#86b9ff" if dark else "#175bb4"
    return f"""
    QWidget {{font-family:'Segoe UI';font-size:12px;color:{text};}}
    QMainWindow,QSplitter,QStatusBar {{background:{base};}}
    QWidget#panel,QMenuBar,QMenu,QToolBar,QDialog,QScrollArea,QScrollArea>QWidget>QWidget {{background:{panel};}}
    QMenuBar::item:selected,QMenu::item:selected {{background:{highlight};}}
    QTabWidget#storyPages::pane {{background:{panel};border:1px solid {border};}}
    QTabWidget#storyPages QTabBar::tab {{background:{field};color:{muted};padding:7px 14px;}}
    QTabWidget#storyPages QTabBar::tab:selected {{background:{highlight};color:{text};border-bottom:2px solid {accent};}}
    QTabWidget#storyPages QTabBar::tab:hover {{color:{accent};}}
    QMenu::item {{padding:6px 24px;}}
    QToolBar {{border:0;border-bottom:1px solid {border};spacing:6px;padding:5px;}}
    QPushButton,QToolButton,QComboBox,QLineEdit,QDoubleSpinBox,QPlainTextEdit,QTableWidget {{
        background:{field};border:1px solid {border};border-radius:5px;padding:4px 7px;}}
    QPushButton,QToolButton {{padding:5px 9px;font-weight:500;}}
    QPushButton:hover,QToolButton:hover,QComboBox:hover {{border-color:{accent};}}
    QPushButton#primary {{background:#2465da;border:1px solid #3676e9;color:white;font-weight:600;}}
    QPushButton#primary:hover {{background:#3676e9;}}
    QPushButton:disabled,QToolButton:disabled {{color:{muted};background:{panel};border-color:{panel};}}
    QListWidget,QAbstractItemView,QHeaderView::section {{background:{panel};border:0;outline:0;}}
    QListWidget::item {{border-radius:5px;padding:4px;border:1px solid transparent;}}
    QListWidget::item:selected,QAbstractItemView::item:selected {{color:{text};background:{highlight};border:1px solid {accent};}}
    QListWidget::item:hover {{background:{field};}}
    QScrollArea,QGraphicsView {{border:0;}}
    QGraphicsView#canvas {{background:{stage};border-radius:5px;}}
    QSplitter::handle {{background:{border};}}
    QLabel#heading {{color:{accent};font-weight:700;letter-spacing:0.5px;}}
    QLabel#note,QStatusBar QLabel {{color:{muted};}}
    QLabel#title {{font-weight:600;font-size:14px;}}
    QScrollBar:vertical {{width:11px;background:{base};}}
    QScrollBar:horizontal {{height:11px;background:{base};}}
    QScrollBar::handle {{background:{border};border-radius:4px;min-height:20px;min-width:20px;}}
    QScrollBar::add-line,QScrollBar::sub-line {{width:0;height:0;}}
    QToolTip {{background:{field};color:{text};border:1px solid {border};}}
    """
