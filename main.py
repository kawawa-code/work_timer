import sys
import sqlite3
from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel,
    QVBoxLayout, QHBoxLayout,
    QPushButton, QComboBox, QLineEdit
)
from PySide6.QtCore import QTimer
from datetime import datetime


# =========================
# DB
# =========================
def init_db():
    conn = sqlite3.connect("work_timer.db")
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS work_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_name TEXT,
        work_type TEXT,
        start_time TEXT,
        end_time TEXT,
        duration_seconds INTEGER
    )
    """)

    conn.commit()
    conn.close()


# =========================
# 案件CRUD
# =========================
def get_projects():
    conn = sqlite3.connect("work_timer.db")
    cur = conn.cursor()
    cur.execute("SELECT name FROM projects ORDER BY id")
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def add_project(name):
    conn = sqlite3.connect("work_timer.db")
    cur = conn.cursor()
    cur.execute("INSERT OR IGNORE INTO projects (name) VALUES (?)", (name,))
    conn.commit()
    conn.close()


def delete_project(name):
    conn = sqlite3.connect("work_timer.db")
    cur = conn.cursor()
    cur.execute("DELETE FROM projects WHERE name = ?", (name,))
    conn.commit()
    conn.close()


# =========================
# ログ
# =========================
def insert_log(project, work_type, start, end, duration):
    conn = sqlite3.connect("work_timer.db")
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO work_logs (
            project_name,
            work_type,
            start_time,
            end_time,
            duration_seconds
        ) VALUES (?, ?, ?, ?, ?)
    """, (project, work_type, start, end, duration))

    conn.commit()
    conn.close()


# =========================
# UI
# =========================
class MainWindow(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("作業時間管理アプリ")
        self.setMinimumSize(520, 520)

        init_db()

        # =========================
        # 状態
        # =========================
        self.timer = QTimer()
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.update_timer)

        self.start_time = None
        self.is_running = False

        layout = QVBoxLayout()

        # =========================
        # 案件
        # =========================
        layout.addWidget(QLabel("案件"))

        self.project_combo = QComboBox()
        self.reload_projects()

        self.project_input = QLineEdit()
        self.project_input.setPlaceholderText("案件名を追加")

        self.add_project_btn = QPushButton("追加")
        self.del_project_btn = QPushButton("削除")

        self.add_project_btn.clicked.connect(self.add_project)
        self.del_project_btn.clicked.connect(self.delete_project)

        # ★グレー表示の現在案件
        self.project_display = QLabel("現在案件: -")
        self.project_display.setStyleSheet("color: gray; font-size: 13px;")

        self.project_combo.currentTextChanged.connect(self.update_project_display)

        layout.addWidget(self.project_combo)
        layout.addWidget(self.project_input)

        pbtn = QHBoxLayout()
        pbtn.addWidget(self.add_project_btn)
        pbtn.addWidget(self.del_project_btn)
        layout.addLayout(pbtn)

        layout.addWidget(self.project_display)

        # =========================
        # 作業
        # =========================
        layout.addWidget(QLabel("作業"))

        self.work_combo = QComboBox()
        self.work_combo.addItems(["制作", "修正", "リサーチ"])

        layout.addWidget(self.work_combo)

        # =========================
        # タイマー
        # =========================
        self.status_label = QLabel("● 待機中")
        self.current_label = QLabel("作業: -")
        self.time_label = QLabel("経過時間: 00:00:00")

        self.start_btn = QPushButton("開始")
        self.stop_btn = QPushButton("終了")

        self.start_btn.clicked.connect(self.start_timer)
        self.stop_btn.clicked.connect(self.stop_timer)

        layout.addWidget(self.status_label)
        layout.addWidget(self.current_label)
        layout.addWidget(self.time_label)

        btn = QHBoxLayout()
        btn.addWidget(self.start_btn)
        btn.addWidget(self.stop_btn)
        layout.addLayout(btn)

        # =========================
        # 売上
        # =========================
        layout.addWidget(QLabel("売上"))

        self.price_input = QLineEdit()
        self.price_input.setPlaceholderText("売上（例: 18000）")

        layout.addWidget(self.price_input)

        # =========================
        # 集計
        # =========================
        self.summary_label = QLabel("案件集計")
        layout.addWidget(self.summary_label)

        self.setLayout(layout)

        self.update_project_display()
        self.update_summary()

    # =========================
    # UI更新（案件表示）
    # =========================
    def update_project_display(self):
        name = self.project_combo.currentText()
        self.project_display.setText(f"現在案件: {name if name else '-'}")

    # =========================
    # 案件
    # =========================
    def reload_projects(self):
        self.project_combo.clear()
        self.project_combo.addItems(get_projects())

    def add_project(self):
        name = self.project_input.text().strip()
        if not name:
            return
        add_project(name)
        self.project_input.clear()
        self.reload_projects()

    def delete_project(self):
        name = self.project_combo.currentText()
        if not name:
            return
        delete_project(name)
        self.reload_projects()
        self.update_project_display()

    # =========================
    # タイマー
    # =========================
    def start_timer(self):
        if self.is_running:
            return

        if not self.project_combo.currentText():
            self.status_label.setText("案件を選択してください")
            return

        self.start_time = datetime.now()
        self.is_running = True

        self.status_label.setText("● 作業中")

        self.current_label.setText(
            f"作業: {self.work_combo.currentText()}"
        )

        self.timer.start()

    def stop_timer(self):
        if not self.is_running:
            return

        end_time = datetime.now()
        self.timer.stop()
        self.is_running = False

        duration = int((end_time - self.start_time).total_seconds())

        insert_log(
            self.project_combo.currentText(),
            self.work_combo.currentText(),
            self.start_time.strftime("%Y-%m-%d %H:%M:%S"),
            end_time.strftime("%Y-%m-%d %H:%M:%S"),
            duration
        )

        self.status_label.setText("● 停止中")
        self.time_label.setText("経過時間: 00:00:00")

        self.update_summary()

    def update_timer(self):
        if not self.is_running:
            return

        elapsed = datetime.now() - self.start_time
        sec = int(elapsed.total_seconds())

        h = sec // 3600
        m = (sec % 3600) // 60
        s = sec % 60

        self.time_label.setText(f"経過時間: {h:02}:{m:02}:{s:02}")

    # =========================
    # 集計（改良版）
    # =========================
    def update_summary(self):
        conn = sqlite3.connect("work_timer.db")
        cur = conn.cursor()

        project = self.project_combo.currentText()

        cur.execute("""
            SELECT work_type, SUM(duration_seconds)
            FROM work_logs
            WHERE project_name = ?
            GROUP BY work_type
        """, (project,))

        rows = cur.fetchall()
        conn.close()

        if not rows:
            self.summary_label.setText("案件集計：データなし")
            return

        total_sec = 0
        production_sec = 0

        text = "案件集計\n\n"

        for work, sec in rows:
            total_sec += sec
            if work == "制作":
                production_sec = sec

            text += f"{work}：{sec//3600}時間{(sec%3600)//60}分\n"

        # 合計
        text += f"\n合計時間：{total_sec//3600}時間{(total_sec%3600)//60}分"

        # 時給計算
        revenue = self.price_input.text().strip()
        if revenue.isdigit() and total_sec > 0:
            revenue = int(revenue)
            hourly = revenue / (total_sec / 3600)
            text += f"\n時給：{hourly:,.0f} 円"

        self.summary_label.setText(text)


# =========================
# 実行
# =========================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())