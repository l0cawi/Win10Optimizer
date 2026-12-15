"""
Modern GUI for Win10Optimizer built with PyQt6.
Features:
- 6 one-click Presets with real-time selection
- 105 individual configurable tweaks grouped by category
- Search filter and live status indicators
- System Restore Point creator
- Restart Explorer button
- Admin privilege verification and elevation banner
"""

import sys
import os
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTabWidget, QScrollArea, QCheckBox,
    QLineEdit, QProgressBar, QMessageBox, QFrame, QButtonGroup,
    QRadioButton, QSplitter
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont, QIcon, QColor, QPalette

import tweaks_data
import tweak_engine

class ApplyWorker(QThread):
    progress = pyqtSignal(int, int, str)
    finished = pyqtSignal(list)

    def __init__(self, tweaks_to_apply, enable=True):
        super().__init__()
        self.tweaks = tweaks_to_apply
        self.enable = enable

    def run(self):
        results = []
        total = len(self.tweaks)
        for idx, tw in enumerate(self.tweaks):
            ok, msg = tweak_engine.apply_tweak(tw, enable=self.enable)
            results.append((tw["name"], ok, msg))
            self.progress.emit(idx + 1, total, tw["name"])
        self.finished.emit(results)

class TweakCard(QFrame):
    toggled = pyqtSignal(str, bool)

    def __init__(self, tweak, initial_checked=False):
        super().__init__()
        self.tweak = tweak
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setStyleSheet("""
            QFrame {
                background-color: #1e1e2e;
                border: 1px solid #313244;
                border-radius: 8px;
                padding: 10px;
                margin-bottom: 4px;
            }
            QFrame:hover {
                border: 1px solid #cba6f7;
            }
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)

        # Checkbox
        self.chk = QCheckBox()
        self.chk.setChecked(initial_checked)
        self.chk.setStyleSheet("""
            QCheckBox::indicator {
                width: 20px;
                height: 20px;
                border-radius: 4px;
                border: 2px solid #89b4fa;
                background-color: #181825;
            }
            QCheckBox::indicator:checked {
                background-color: #a6e3a1;
                border: 2px solid #a6e3a1;
            }
        """)
        self.chk.toggled.connect(self._on_toggled)
        layout.addWidget(self.chk)

        # Info Box
        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)

        title_lbl = QLabel(tweak["name"])
        title_font = QFont("Segoe UI", 10, QFont.Weight.Bold)
        title_lbl.setFont(title_font)
        title_lbl.setStyleSheet("color: #cdd6f4;")

        desc_lbl = QLabel(tweak["desc"])
        desc_lbl.setStyleSheet("color: #a6adc8; font-size: 11px;")
        desc_lbl.setWordWrap(True)

        info_layout.addWidget(title_lbl)
        info_layout.addWidget(desc_lbl)
        layout.addLayout(info_layout, stretch=1)

        # Type badge
        t_type = tweak.get("type", "reg")
        badge_text = "REG" if "reg" in t_type else ("SRV" if t_type == "service" else "CMD")
        badge_lbl = QLabel(f" {badge_text} ")
        badge_lbl.setStyleSheet("""
            background-color: #313244;
            color: #fab387;
            font-size: 10px;
            font-weight: bold;
            border-radius: 4px;
            padding: 3px 6px;
        """)
        layout.addWidget(badge_lbl)

    def _on_toggled(self, checked):
        self.toggled.emit(self.tweak["id"], checked)

    def set_checked(self, checked):
        self.chk.blockSignals(True)
        self.chk.setChecked(checked)
        self.chk.blockSignals(False)

class OptimizerMainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Win10Optimizer Pro - 6 Presets & 125 Tweaks")
        self.resize(1100, 780)
        self.setStyleSheet("""
            QMainWindow {
                background-color: #11111b;
            }
            QWidget {
                color: #cdd6f4;
                font-family: 'Segoe UI', Tahoma, sans-serif;
            }
            QTabWidget::pane {
                border: 1px solid #313244;
                background-color: #181825;
                border-radius: 8px;
            }
            QTabBar::tab {
                background-color: #1e1e2e;
                color: #a6adc8;
                padding: 10px 18px;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                margin-right: 2px;
                font-weight: bold;
            }
            QTabBar::tab:selected {
                background-color: #89b4fa;
                color: #11111b;
            }
            QPushButton {
                background-color: #89b4fa;
                color: #11111b;
                border-radius: 6px;
                font-weight: bold;
                padding: 8px 16px;
                border: none;
            }
            QPushButton:hover {
                background-color: #b4befe;
            }
            QLineEdit {
                background-color: #1e1e2e;
                border: 1px solid #45475a;
                border-radius: 6px;
                padding: 6px 12px;
                color: #cdd6f4;
            }
        """)

        self.cards = {}
        self.active_tweaks_state = {}

        self._init_ui()
        self._load_current_system_state()

    def _init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(12)

        # Header bar
        header_frame = QFrame()
        header_frame.setStyleSheet("background-color: #181825; border-radius: 8px; padding: 10px;")
        header_layout = QHBoxLayout(header_frame)

        title_box = QVBoxLayout()
        app_title = QLabel("🚀 Win10Optimizer v1.0.0")
        app_title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        app_title.setStyleSheet("color: #89b4fa;")

        is_adm = tweak_engine.is_admin()
        admin_status = "🛡️ Запущено з правами Адміністратора" if is_adm else "⚠️ Права Адміністратора відсутні (потрібні для багатьох твіків)"
        admin_color = "#a6e3a1" if is_adm else "#f38ba8"
        status_lbl = QLabel(admin_status)
        status_lbl.setStyleSheet(f"color: {admin_color}; font-size: 11px; font-weight: bold;")

        title_box.addWidget(app_title)
        title_box.addWidget(status_lbl)
        header_layout.addLayout(title_box, stretch=1)

        # Utility Buttons
        btn_restore = QPushButton("🛡️ Створити точку відновлення")
        btn_restore.setStyleSheet("background-color: #f9e2af; color: #11111b;")
        btn_restore.clicked.connect(self._create_restore_point)
        header_layout.addWidget(btn_restore)

        btn_explorer = QPushButton("🔄 Перезапустити Explorer")
        btn_explorer.setStyleSheet("background-color: #fab387; color: #11111b;")
        btn_explorer.clicked.connect(self._restart_explorer)
        header_layout.addWidget(btn_explorer)

        main_layout.addWidget(header_frame)

        # Presets Section
        presets_frame = QFrame()
        presets_frame.setStyleSheet("background-color: #181825; border-radius: 8px; padding: 12px;")
        presets_vbox = QVBoxLayout(presets_frame)
        presets_vbox.setSpacing(8)

        p_title = QLabel("🎯 Швидкі профілі (6 готових пресетів):")
        p_title.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        p_title.setStyleSheet("color: #cba6f7;")
        presets_vbox.addWidget(p_title)

        presets_grid = QHBoxLayout()
        self.preset_btns = {}
        for p_key, p_val in tweaks_data.PRESETS_INFO.items():
            btn = QPushButton(p_val["title"].split("(")[0].strip())
            btn.setToolTip(p_val["description"])
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #313244;
                    color: #cdd6f4;
                    font-size: 12px;
                    padding: 8px 10px;
                    border: 1px solid #45475a;
                    border-radius: 6px;
                }
                QPushButton:hover {
                    background-color: #45475a;
                    border: 1px solid #89b4fa;
                }
            """)
            btn.clicked.connect(lambda checked, pk=p_key: self._apply_preset_selection(pk))
            presets_grid.addWidget(btn)
            self.preset_btns[p_key] = btn

        presets_vbox.addLayout(presets_grid)

        self.preset_desc_lbl = QLabel("Оберіть пресет або налаштуйте кожен пункт вручну нижче.")
        self.preset_desc_lbl.setStyleSheet("color: #9399b2; font-style: italic; font-size: 11px;")
        presets_vbox.addWidget(self.preset_desc_lbl)

        main_layout.addWidget(presets_frame)

        # Search Bar & Filter
        filter_layout = QHBoxLayout()
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("🔍 Пошук серед 125 твіків за назвою чи описом...")
        self.search_box.textChanged.connect(self._filter_tweaks)
        filter_layout.addWidget(self.search_box)

        btn_select_all = QPushButton("Обрати всі")
        btn_select_all.setStyleSheet("background-color: #45475a; color: #cdd6f4;")
        btn_select_all.clicked.connect(lambda: self._bulk_toggle(True))
        filter_layout.addWidget(btn_select_all)

        btn_deselect_all = QPushButton("Зняти всі")
        btn_deselect_all.setStyleSheet("background-color: #45475a; color: #cdd6f4;")
        btn_deselect_all.clicked.connect(lambda: self._bulk_toggle(False))
        filter_layout.addWidget(btn_deselect_all)

        main_layout.addLayout(filter_layout)

        # Tabs for categories
        self.tabs = QTabWidget()
        categories = list(dict.fromkeys(t["category"] for t in tweaks_data.TWEAKS))
        
        for cat in categories:
            tab_page = QWidget()
            tab_vbox = QVBoxLayout(tab_page)
            tab_vbox.setContentsMargins(8, 8, 8, 8)

            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

            content_widget = QWidget()
            content_layout = QVBoxLayout(content_widget)
            content_layout.setContentsMargins(4, 4, 4, 4)
            content_layout.setSpacing(6)

            cat_tweaks = [t for t in tweaks_data.TWEAKS if t["category"] == cat]
            for tw in cat_tweaks:
                card = TweakCard(tw, initial_checked=False)
                card.toggled.connect(self._on_tweak_toggled)
                self.cards[tw["id"]] = card
                content_layout.addWidget(card)

            content_layout.addStretch()
            scroll.setWidget(content_widget)
            tab_vbox.addWidget(scroll)

            # Icon or badge for tab
            count = len(cat_tweaks)
            self.tabs.addTab(tab_page, f"{cat} ({count})")

        main_layout.addWidget(self.tabs, stretch=1)

        # Bottom Bar: Progress & Execute
        bottom_frame = QFrame()
        bottom_frame.setStyleSheet("background-color: #181825; border-radius: 8px; padding: 10px;")
        bottom_layout = QHBoxLayout(bottom_frame)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #45475a;
                border-radius: 4px;
                text-align: center;
                background-color: #1e1e2e;
                color: #cdd6f4;
                height: 22px;
            }
            QProgressBar::chunk {
                background-color: #a6e3a1;
            }
        """)
        bottom_layout.addWidget(self.progress_bar, stretch=1)

        self.selected_count_lbl = QLabel("Обрано твіків: 0 / 125")
        self.selected_count_lbl.setStyleSheet("color: #89b4fa; font-weight: bold; margin-right: 12px;")
        bottom_layout.addWidget(self.selected_count_lbl)

        btn_revert = QPushButton("⏮️ Відновити за замовчуванням (Revert)")
        btn_revert.setStyleSheet("background-color: #f38ba8; color: #11111b; font-weight: bold;")
        btn_revert.clicked.connect(self._revert_selected)
        bottom_layout.addWidget(btn_revert)

        btn_apply = QPushButton("🚀 Застосувати обрані твіки (Apply)")
        btn_apply.setStyleSheet("background-color: #a6e3a1; color: #11111b; font-weight: bold; padding: 10px 20px;")
        btn_apply.clicked.connect(self._apply_selected)
        bottom_layout.addWidget(btn_apply)

        main_layout.addWidget(bottom_frame)

    def _load_current_system_state(self):
        """
        Scans registry and services to mark already active tweaks.
        """
        for tw in tweaks_data.TWEAKS:
            active = tweak_engine.get_tweak_status(tw)
            self.active_tweaks_state[tw["id"]] = active
            if tw["id"] in self.cards:
                self.cards[tw["id"]].set_checked(active)
        self._update_counter()

    def _apply_preset_selection(self, preset_key):
        p_info = tweaks_data.PRESETS_INFO[preset_key]
        self.preset_desc_lbl.setText(f"<b>{p_info['title']}</b>: {p_info['description']}")

        # Mark all tweaks that belong to this preset
        for tw in tweaks_data.TWEAKS:
            should_check = preset_key in tw.get("presets", [])
            if tw["id"] in self.cards:
                self.cards[tw["id"]].set_checked(should_check)
                self.active_tweaks_state[tw["id"]] = should_check

        self._update_counter()

    def _on_tweak_toggled(self, tweak_id, checked):
        self.active_tweaks_state[tweak_id] = checked
        self._update_counter()

    def _update_counter(self):
        checked_count = sum(1 for v in self.active_tweaks_state.values() if v)
        total = len(tweaks_data.TWEAKS)
        self.selected_count_lbl.setText(f"Обрано твіків: {checked_count} / {total}")

    def _bulk_toggle(self, checked):
        for card in self.cards.values():
            if card.isVisible():
                card.set_checked(checked)
                self.active_tweaks_state[card.tweak["id"]] = checked
        self._update_counter()

    def _filter_tweaks(self, query):
        q = query.strip().lower()
        for card in self.cards.values():
            match = q in card.tweak["name"].lower() or q in card.tweak["desc"].lower()
            card.setVisible(match)

    def _create_restore_point(self):
        self.setEnabled(False)
        ok, msg = tweak_engine.create_system_restore_point()
        self.setEnabled(True)
        if ok:
            QMessageBox.information(self, "Точка відновлення", msg)
        else:
            QMessageBox.warning(self, "Помилка", msg)

    def _restart_explorer(self):
        ok, msg = tweak_engine.restart_explorer()
        if ok:
            QMessageBox.information(self, "Провідник", msg)
        else:
            QMessageBox.warning(self, "Помилка", msg)

    def _apply_selected(self):
        selected = [tw for tw in tweaks_data.TWEAKS if self.active_tweaks_state.get(tw["id"], False)]
        if not selected:
            QMessageBox.warning(self, "Увага", "Не обрано жодного твіку!")
            return

        reply = QMessageBox.question(
            self, "Підтвердження",
            f"Ви дійсно бажаєте застосувати {len(selected)} твіків до Windows 10?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        self._run_worker(selected, enable=True)

    def _revert_selected(self):
        selected = [tw for tw in tweaks_data.TWEAKS if self.active_tweaks_state.get(tw["id"], False)]
        if not selected:
            QMessageBox.warning(self, "Увага", "Не обрано жодного твіку для відновлення!")
            return

        reply = QMessageBox.question(
            self, "Відновлення",
            f"Повернути {len(selected)} твіків до початкового стану Windows за замовчуванням?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        self._run_worker(selected, enable=False)

    def _run_worker(self, tweaks_list, enable=True):
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.progress_bar.setMaximum(len(tweaks_list))
        self.setEnabled(False)

        self.worker = ApplyWorker(tweaks_list, enable=enable)
        self.worker.progress.connect(self._on_worker_progress)
        self.worker.finished.connect(self._on_worker_finished)
        self.worker.start()

    def _on_worker_progress(self, current, total, name):
        self.progress_bar.setValue(current)
        self.progress_bar.setFormat(f"Застосування ({current}/{total}): {name}")

    def _on_worker_finished(self, results):
        self.progress_bar.setVisible(False)
        self.setEnabled(True)

        success_count = sum(1 for _, ok, _ in results if ok)
        fail_count = len(results) - success_count

        msg = f"Оброблено {len(results)} твіків.\nУспішно: {success_count}\nПомилок: {fail_count}"
        if fail_count > 0:
            msg += "\n\nДеякі твіки могли не застосуватися через відсутність прав Адміністратора або системні обмеження."

        QMessageBox.information(self, "Результат оптимізації", msg)
        self._load_current_system_state()

def main():
    app = QApplication(sys.argv)
    window = OptimizerMainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
