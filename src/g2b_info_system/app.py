from __future__ import annotations

import sys


def main() -> int:
    from PySide6.QtGui import QFont, QFontDatabase
    from PySide6.QtWidgets import QApplication
    from g2b_info_system.ui.main_window import MainWindow

    qt_app = QApplication(sys.argv)
    font_families = set(QFontDatabase.families())
    for family in ("NanumSquare", "NanumSquareRound", "맑은 고딕"):
        if family in font_families:
            qt_app.setFont(QFont(family, 9))
            break
    window = MainWindow()
    window.show()
    return qt_app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
