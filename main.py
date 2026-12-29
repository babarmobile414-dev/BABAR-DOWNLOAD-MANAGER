
import sys
import os
import threading
from urllib.parse import urlparse, unquote

import requests
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QPixmap, QIcon
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QLabel, QPushButton, QLineEdit,
    QTableWidget, QTableWidgetItem, QFileDialog,
    QMessageBox, QHeaderView, QFrame
)

APP_NAME = "BABAR DOWNLOAD MANAGER"
PHONE = "03056673257"
YOUTUBE = "https://youtube.com/@technicalmundda595?si=LdUau9U0WkkjqwKY"
WHATSAPP = "https://wa.me/923056673257"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PHOTO = os.path.join(BASE_DIR, "profile.png")


class DownloadWorker(QThread):
    progress = Signal(int, str, str)
    completed = Signal(int, str)
    failed = Signal(int, str)

    def __init__(self, row, url, folder):
        super().__init__()
        self.row = row
        self.url = url
        self.folder = folder
        self.paused = threading.Event()
        self.cancelled = False

    def pause(self):
        self.paused.set()

    def resume(self):
        self.paused.clear()

    def cancel(self):
        self.cancelled = True
        self.paused.clear()

    def run(self):
        try:
            os.makedirs(self.folder, exist_ok=True)

            name = unquote(os.path.basename(urlparse(self.url).path))
            name = "".join(
                c for c in name if c not in '<>:"/\\|?*'
            )
            if not name:
                name = "downloaded_file"

            path = os.path.join(self.folder, name)
            part = path + ".part"

            downloaded = os.path.getsize(part) if os.path.exists(part) else 0
            headers = {"Range": f"bytes={downloaded}-"} if downloaded else {}

            with requests.get(
                self.url,
                headers=headers,
                stream=True,
                timeout=(20, 60),
                allow_redirects=True
            ) as response:

                if downloaded and response.status_code != 206:
                    downloaded = 0
                    response.raise_for_status()
                    mode = "wb"
                else:
                    response.raise_for_status()
                    mode = "ab" if downloaded else "wb"

                length = response.headers.get("Content-Length")
                total = int(length) + downloaded if length else 0

                with open(part, mode) as file:
                    for chunk in response.iter_content(256 * 1024):

                        if self.cancelled:
                            self.progress.emit(
                                self.row, "Cancelled", "Cancelled"
                            )
                            return

                        while self.paused.is_set():
                            if self.cancelled:
                                return
                            self.progress.emit(
                                self.row, "Paused", "Paused"
                            )
                            self.msleep(200)

                        if chunk:
                            file.write(chunk)
                            downloaded += len(chunk)

                            size = self.format_size(downloaded)

                            if total:
                                percent = min(
                                    100, downloaded * 100 / total
                                )
                                display = f"{percent:.1f}%"
                            else:
                                display = size

                            self.progress.emit(
                                self.row, display,
                                f"{size} / {self.format_size(total)}"
                                if total else size
                            )

            if self.cancelled:
                return

            if os.path.exists(path):
                root, ext = os.path.splitext(path)
                n = 1
                while os.path.exists(f"{root} ({n}){ext}"):
                    n += 1
                path = f"{root} ({n}){ext}"

            os.replace(part, path)
            self.completed.emit(self.row, path)

        except Exception as error:
            self.failed.emit(self.row, str(error)[:150])

    @staticmethod
    def format_size(size):
        if not size:
            return "Unknown"
        size = float(size)
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"


class WelcomeScreen(QWidget):
    def __init__(self, on_continue):
        super().__init__()
        self.on_continue = on_continue
        self.answer = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 20, 28, 20)
        layout.setSpacing(12)

        layout.addStretch()

        photo = QLabel()
        photo.setAlignment(Qt.AlignCenter)

        if os.path.exists(PHOTO):
            pixmap = QPixmap(PHOTO)
            photo.setPixmap(
                pixmap.scaled(
                    145, 145,
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation
                )
            )
        else:
            photo.setText("BABAR NAZEER")
            photo.setStyleSheet("font-size:20px;color:#ffcc33;")

        layout.addWidget(photo)

        title = QLabel("BABAR DOWNLOAD MANAGER")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet(
            "font-size:23px;font-weight:bold;color:#ffcc33;"
        )
        layout.addWidget(title)

        subtitle = QLabel("FAST • EASY • RELIABLE")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet("color:#a9caff;font-size:12px;")
        layout.addWidget(subtitle)

        bismillah = QLabel("بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ")
        bismillah.setAlignment(Qt.AlignCenter)
        bismillah.setStyleSheet(
            "font-size:25px;color:#ffcc33;padding:15px;"
        )
        layout.addWidget(bismillah)

        question = QLabel("Kia aaj ap ny Durood Sharif parha?")
        question.setAlignment(Qt.AlignCenter)
        question.setStyleSheet(
            "font-size:17px;font-weight:bold;color:white;"
        )
        layout.addWidget(question)

        buttons = QHBoxLayout()

        self.yes = QPushButton("✓  Han")
        self.no = QPushButton("✕  Ni")

        self.yes.setStyleSheet(
            "background:#159447;color:white;font-size:17px;"
            "font-weight:bold;padding:13px;border-radius:12px;"
        )
        self.no.setStyleSheet(
            "background:#d52232;color:white;font-size:17px;"
            "font-weight:bold;padding:13px;border-radius:12px;"
        )

        self.yes.clicked.connect(lambda: self.select("Han"))
        self.no.clicked.connect(lambda: self.select("Ni"))

        buttons.addWidget(self.yes)
        buttons.addWidget(self.no)
        layout.addLayout(buttons)

        durood = QLabel(
            "اللَّهُمَّ صَلِّ عَلَىٰ مُحَمَّدٍ وَعَلَىٰ آلِ مُحَمَّدٍ، "
            "كَمَا صَلَّيْتَ عَلَىٰ إِبْرَاهِيمَ وَعَلَىٰ آلِ إِبْرَاهِيمَ، "
            "إِنَّكَ حَمِيدٌ مَجِيدٌ"
        )
        durood.setWordWrap(True)
        durood.setAlignment(Qt.AlignCenter)
        durood.setStyleSheet(
            "background:#e8f1ff;color:#102c68;"
            "font-size:20px;padding:18px;border-radius:12px;"
        )
        layout.addWidget(durood)

        self.answer_label = QLabel("")
        self.answer_label.setAlignment(Qt.AlignCenter)
        self.answer_label.setStyleSheet("color:#ffcc33;")
        layout.addWidget(self.answer_label)

        self.continue_btn = QPushButton("CONTINUE")
        self.continue_btn.setEnabled(False)
        self.continue_btn.setStyleSheet(
            "background:#e6ad19;color:#10204c;"
            "font-size:17px;font-weight:bold;"
            "padding:14px;border-radius:12px;"
        )
        self.continue_btn.clicked.connect(self.on_continue)
        layout.addWidget(self.continue_btn)

        links = QHBoxLayout()

        youtube = QPushButton("▶ YouTube")
        youtube.clicked.connect(
            lambda: self.open_link(YOUTUBE)
        )

        whatsapp = QPushButton("☏ WhatsApp")
        whatsapp.clicked.connect(
            lambda: self.open_link(WHATSAPP)
        )

        links.addWidget(youtube)
        links.addWidget(whatsapp)
        layout.addLayout(links)

        developer = QLabel(
            "Developer: Babar Nazeer\nWhatsApp: " + PHONE
        )
        developer.setAlignment(Qt.AlignCenter)
        developer.setStyleSheet(
            "color:#c5d5f0;font-size:13px;padding:8px;"
        )
        layout.addWidget(developer)

        layout.addStretch()

    def select(self, answer):
        self.answer = answer
        self.continue_btn.setEnabled(True)

        if answer == "Han":
            self.answer_label.setText(
                "Alhamdulillah! Allah qabool farmaye."
            )
        else:
            self.answer_label.setText(
                "Koi baat nahi, ab Durood Sharif parh lein."
            )

    def open_link(self, link):
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(QUrl(link))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle(APP_NAME)
        self.resize(1050, 650)
        self.setMinimumSize(780, 480)

        if os.path.exists(PHOTO):
            self.setWindowIcon(QIcon(PHOTO))

        self.folder = os.path.join(
            os.path.expanduser("~"),
            "Downloads",
            "Babar Downloads"
        )

        self.jobs = {}

        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(14)

        header = QHBoxLayout()

        title = QLabel("BABAR DOWNLOAD MANAGER")
        title.setStyleSheet(
            "font-size:23px;font-weight:bold;color:#ffcc33;"
        )
        header.addWidget(title)
        header.addStretch()

        choose = QPushButton("Choose Folder")
        choose.clicked.connect(self.choose_folder)
        header.addWidget(choose)
        layout.addLayout(header)

        self.url = QLineEdit()
        self.url.setPlaceholderText(
            "Paste direct HTTP / HTTPS download link here"
        )
        self.url.returnPressed.connect(self.add_download)

        add = QPushButton("＋ ADD DOWNLOAD")
        add.clicked.connect(self.add_download)

        bar = QHBoxLayout()
        bar.addWidget(self.url, 1)
        bar.addWidget(add)
        layout.addLayout(bar)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["File Name", "Progress", "Size", "Status", "Controls"]
        )

        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.Stretch
        )

        for col in range(1, 5):
            self.table.horizontalHeader().setSectionResizeMode(
                col, QHeaderView.ResizeToContents
            )

        layout.addWidget(self.table)

        self.location = QLabel("Save Folder: " + self.folder)
        self.location.setStyleSheet("color:#a9caff;")
        layout.addWidget(self.location)

        self.setStyleSheet("""
            QMainWindow, QWidget {
                background:#101827;
                color:#edf3ff;
                font-family:Segoe UI;
                font-size:11pt;
            }
            QLineEdit {
                background:#1b2940;
                border:1px solid #405575;
                border-radius:8px;
                padding:12px;
                color:white;
            }
            QPushButton {
                background:#2563eb;
                color:white;
                border:0;
                border-radius:8px;
                padding:10px 14px;
                font-weight:bold;
            }
            QPushButton:hover { background:#3978f2; }
            QPushButton:disabled { background:#53627a; }
            QTableWidget {
                background:#162238;
                alternate-background-color:#1a2942;
                gridline-color:#344660;
                border:1px solid #344660;
            }
            QHeaderView::section {
                background:#22324b;
                color:#ffcc33;
                padding:10px;
                border:0;
                font-weight:bold;
            }
        """)

    def choose_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self, "Choose Download Folder", self.folder
        )
        if folder:
            self.folder = folder
            self.location.setText("Save Folder: " + folder)

    def add_download(self):
        url = self.url.text().strip()

        if not url.startswith(("http://", "https://")):
            QMessageBox.warning(
                self, "Invalid Link",
                "Please enter a valid HTTP or HTTPS link."
            )
            return

        row = self.table.rowCount()
        self.table.insertRow(row)

        name = unquote(os.path.basename(urlparse(url).path))
        if not name:
            name = "Download"

        self.table.setItem(row, 0, QTableWidgetItem(name))
        self.table.setItem(row, 1, QTableWidgetItem("0%"))
        self.table.setItem(row, 2, QTableWidgetItem("Waiting"))
        self.table.setItem(row, 3, QTableWidgetItem("Queued"))

        controls = QWidget()
        control_layout = QHBoxLayout(controls)
        control_layout.setContentsMargins(2, 2, 2, 2)

        pause_btn = QPushButton("Pause")
        cancel_btn = QPushButton("Cancel")

        control_layout.addWidget(pause_btn)
        control_layout.addWidget(cancel_btn)

        self.table.setCellWidget(row, 4, controls)

        worker = DownloadWorker(row, url, self.folder)

        worker.progress.connect(self.update_progress)
        worker.completed.connect(self.download_completed)
        worker.failed.connect(self.download_failed)

        self.jobs[row] = worker

        pause_btn.clicked.connect(
            lambda checked=False, w=worker, b=pause_btn:
            self.toggle_pause(w, b)
        )

        cancel_btn.clicked.connect(
            lambda checked=False, w=worker:
            self.cancel_download(w)
        )

        self.url.clear()
        worker.start()

    def toggle_pause(self, worker, button):
        if worker.paused.is_set():
            worker.resume()
            button.setText("Pause")
        else:
            worker.pause()
            button.setText("Resume")

    def cancel_download(self, worker):
        worker.cancel()

    def update_progress(self, row, progress, size):
        self.table.item(row, 1).setText(progress)
        self.table.item(row, 2).setText(size)

        if progress == "Paused":
            self.table.item(row, 3).setText("Paused")
        else:
            self.table.item(row, 3).setText("Downloading")

    def download_completed(self, row, path):
        self.table.item(row, 1).setText("100%")
        self.table.item(row, 3).setText("Completed")
        self.table.item(row, 2).setText(
            os.path.basename(path)
        )
        self.disable_controls(row)

    def download_failed(self, row, error):
        self.table.item(row, 3).setText("Error: " + error)
        self.disable_controls(row)

    def disable_controls(self, row):
        widget = self.table.cellWidget(row, 4)
        if widget:
            for button in widget.findChildren(QPushButton):
                button.setEnabled(False)


class App(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle(APP_NAME)
        self.resize(760, 780)
        self.setMinimumSize(600, 650)

        if os.path.exists(PHOTO):
            self.setWindowIcon(QIcon(PHOTO))

        self.welcome = WelcomeScreen(self.open_download_manager)
        self.setCentralWidget(self.welcome)

        self.setStyleSheet("""
            QMainWindow {
                background:#071b52;
            }
        """)

    def open_download_manager(self):
        self.manager = MainWindow()
        self.manager.show()
        self.close()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)

    window = App()
    window.show()

    sys.exit(app.exec())
