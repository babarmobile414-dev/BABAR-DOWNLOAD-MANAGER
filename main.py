
import sys
import os
import threading
from urllib.parse import urlparse, unquote

import requests
from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QLineEdit, QPushButton, QTableWidget,
    QTableWidgetItem, QFileDialog, QLabel, QMessageBox,
    QHeaderView
)

class Signals(QObject):
    update = Signal(int, str, str)

class Downloader:
    def __init__(self, row, url, folder, signals):
        self.row = row
        self.url = url
        self.folder = folder
        self.signals = signals
        self.paused = False
        self.cancelled = False

    def start(self):
        threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        try:
            os.makedirs(self.folder, exist_ok=True)
            name = unquote(os.path.basename(urlparse(self.url).path))
            if not name:
                name = "downloaded_file"

            path = os.path.join(self.folder, name)
            temp = path + ".part"

            downloaded = os.path.getsize(temp) if os.path.exists(temp) else 0
            headers = {"Range": f"bytes={downloaded}-"} if downloaded else {}

            with requests.get(
                self.url, headers=headers, stream=True, timeout=30
            ) as response:

                if downloaded and response.status_code != 206:
                    downloaded = 0
                    response.raise_for_status()
                    mode = "wb"
                else:
                    response.raise_for_status()
                    mode = "ab" if downloaded else "wb"

                total = response.headers.get("Content-Length")
                total = int(total) + downloaded if total else 0

                with open(temp, mode) as file:
                    for chunk in response.iter_content(256 * 1024):
                        if self.cancelled:
                            return

                        while self.paused and not self.cancelled:
                            import time
                            time.sleep(0.2)

                        if chunk:
                            file.write(chunk)
                            downloaded += len(chunk)

                            if total:
                                progress = f"{downloaded * 100 / total:.1f}%"
                            else:
                                progress = f"{downloaded / 1024 / 1024:.1f} MB"

                            self.signals.update.emit(
                                self.row, progress, "Downloading"
                            )

            if not self.cancelled:
                os.replace(temp, path)
                self.signals.update.emit(
                    self.row, "100%", "Completed"
                )

        except Exception as error:
            self.signals.update.emit(
                self.row, "—", "Error: " + str(error)[:70]
            )


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("BABAR DOWNLOAD MANAGER")
        self.resize(1050, 650)

        self.folder = os.path.join(
            os.path.expanduser("~"), "Downloads", "Babar Downloads"
        )

        self.jobs = {}
        self.signals = Signals()
        self.signals.update.connect(self.update_row)

        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)

        title = QLabel("BABAR DOWNLOAD MANAGER")
        title.setStyleSheet(
            "font-size:25px;font-weight:bold;color:white;padding:12px"
        )
        layout.addWidget(title)

        subtitle = QLabel("Fast • Simple • Reliable Downloads")
        layout.addWidget(subtitle)

        bar = QHBoxLayout()

        self.url = QLineEdit()
        self.url.setPlaceholderText("Paste Download Link Here")

        add = QPushButton("ADD DOWNLOAD")
        add.clicked.connect(self.add_download)

        bar.addWidget(self.url)
        bar.addWidget(add)
        layout.addLayout(bar)

        folder_btn = QPushButton("Choose Download Folder")
        folder_btn.clicked.connect(self.choose_folder)
        layout.addWidget(folder_btn)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(
            ["File Name", "Progress", "Status", "Action"]
        )

        self.table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.Stretch
        )

        layout.addWidget(self.table)

        self.setStyleSheet("""
            QWidget {
                background:#101827;
                color:white;
                font-family:Segoe UI;
                font-size:12px;
            }
            QLineEdit {
                background:#1b2940;
                padding:12px;
                border:1px solid #344660;
                border-radius:7px;
                color:white;
            }
            QPushButton {
                background:#2563eb;
                color:white;
                padding:12px;
                border:0;
                border-radius:7px;
                font-weight:bold;
            }
            QPushButton:hover {
                background:#3978f2;
            }
            QTableWidget {
                background:#162238;
                gridline-color:#344660;
            }
            QHeaderView::section {
                background:#22324b;
                padding:10px;
            }
        """)

    def choose_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self, "Select Folder", self.folder
        )
        if folder:
            self.folder = folder

    def add_download(self):
        url = self.url.text().strip()

        if not url.startswith(("http://", "https://")):
            QMessageBox.warning(
                self, "Invalid Link", "Enter a valid download URL."
            )
            return

        row = self.table.rowCount()
        self.table.insertRow(row)

        name = os.path.basename(urlparse(url).path) or "Download"

        self.table.setItem(row, 0, QTableWidgetItem(name))
        self.table.setItem(row, 1, QTableWidgetItem("0%"))
        self.table.setItem(row, 2, QTableWidgetItem("Queued"))

        button = QPushButton("Pause")
        self.table.setCellWidget(row, 3, button)

        job = Downloader(row, url, self.folder, self.signals)
        self.jobs[row] = job

        button.clicked.connect(
            lambda checked=False, j=job, b=button:
            self.toggle_pause(j, b)
        )

        self.url.clear()
        job.start()

    def toggle_pause(self, job, button):
        job.paused = not job.paused
        button.setText("Resume" if job.paused else "Pause")

    def update_row(self, row, progress, status):
        self.table.item(row, 1).setText(progress)
        self.table.item(row, 2).setText(status)

        if status == "Completed" or status.startswith("Error"):
            button = self.table.cellWidget(row, 3)
            button.setEnabled(False)


app = QApplication(sys.argv)
window = MainWindow()
window.show()
sys.exit(app.exec())
