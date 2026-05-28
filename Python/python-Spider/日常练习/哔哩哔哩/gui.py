"""
哔哩哔哩视频下载工具 - 图形界面
基于PyQt5实现
"""

import sys
import os
from PyQt5.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QProgressBar,
    QComboBox,
    QFileDialog,
    QGroupBox,
    QMessageBox,
)
from PyQt5.QtCore import QThread, pyqtSignal, Qt
from PyQt5.QtGui import QFont, QTextCursor
from bilibili_downloader import BilibiliDownloader


class DownloadThread(QThread):
    """下载线程"""

    # 信号定义
    progress_signal = pyqtSignal(str, int, int)  # stage, current, total
    log_signal = pyqtSignal(str)  # 日志消息
    finished_signal = pyqtSignal(bool)  # 下载完成

    def __init__(self, url: str, output_dir: str, quality: int):
        super().__init__()
        self.url = url
        self.output_dir = output_dir
        self.quality = quality
        self.downloader = None

    def run(self):
        """执行下载任务"""
        try:
            self.log_signal.emit(f"开始下载: {self.url}")
            self.log_signal.emit(f"保存目录: {self.output_dir}")
            self.log_signal.emit(f"清晰度: {self.quality}")
            self.log_signal.emit("-" * 50)

            # 创建下载器
            self.downloader = BilibiliDownloader(self.output_dir)

            # 重定向print输出到日志
            import io
            import contextlib

            log_buffer = io.StringIO()

            with contextlib.redirect_stdout(log_buffer):
                success = self.downloader.download_video(
                    self.url,
                    quality=self.quality,
                    progress_callback=self.progress_callback,
                )

            # 获取日志内容
            log_content = log_buffer.getvalue()
            if log_content:
                for line in log_content.split("\n"):
                    if line.strip():
                        self.log_signal.emit(line)

            self.log_signal.emit("-" * 50)
            if success:
                self.log_signal.emit("✓ 下载完成!")
            else:
                self.log_signal.emit("✗ 下载失败!")

            self.finished_signal.emit(success)

        except Exception as e:
            self.log_signal.emit(f"错误: {str(e)}")
            self.finished_signal.emit(False)

    def progress_callback(self, stage: str, current: int, total: int):
        """进度回调"""
        self.progress_signal.emit(stage, current, total)


class BilibiliDownloaderGUI(QMainWindow):
    """哔哩哔哩下载器主窗口"""

    def __init__(self):
        super().__init__()
        self.download_thread = None
        self.init_ui()

    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle("哔哩哔哩视频下载工具")
        self.setGeometry(100, 100, 900, 700)

        # 创建中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 主布局
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)

        # 标题
        title_label = QLabel("哔哩哔哩视频下载工具")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title_label)

        # URL输入区域
        url_group = QGroupBox("视频链接")
        url_layout = QVBoxLayout()
        url_group.setLayout(url_layout)

        url_input_layout = QHBoxLayout()
        url_label = QLabel("URL:")
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("请输入B站视频链接 (支持BV号、AV号、短链接)")
        url_input_layout.addWidget(url_label)
        url_input_layout.addWidget(self.url_input)
        url_layout.addLayout(url_input_layout)

        main_layout.addWidget(url_group)

        # 设置区域
        settings_group = QGroupBox("下载设置")
        settings_layout = QVBoxLayout()
        settings_group.setLayout(settings_layout)

        # 保存路径
        path_layout = QHBoxLayout()
        path_label = QLabel("保存路径:")
        self.path_input = QLineEdit()
        self.path_input.setText(os.path.join(os.getcwd(), "downloads"))
        self.path_button = QPushButton("浏览...")
        self.path_button.clicked.connect(self.select_output_dir)
        path_layout.addWidget(path_label)
        path_layout.addWidget(self.path_input)
        path_layout.addWidget(self.path_button)
        settings_layout.addLayout(path_layout)

        # 清晰度选择
        quality_layout = QHBoxLayout()
        quality_label = QLabel("清晰度:")
        self.quality_combo = QComboBox()
        self.quality_combo.addItem("流畅 360P", 16)
        self.quality_combo.addItem("清晰 480P", 32)
        self.quality_combo.addItem("高清 720P", 64)
        self.quality_combo.addItem("超清 1080P", 80)
        self.quality_combo.addItem("高码率 1080P+", 112)
        self.quality_combo.addItem("1080P60", 116)
        self.quality_combo.setCurrentIndex(3)  # 默认超清
        quality_layout.addWidget(quality_label)
        quality_layout.addWidget(self.quality_combo)
        quality_layout.addStretch()
        settings_layout.addLayout(quality_layout)

        main_layout.addWidget(settings_group)

        # 下载按钮
        button_layout = QHBoxLayout()
        self.download_button = QPushButton("开始下载")
        self.download_button.setStyleSheet("""
            QPushButton {
                background-color: #00A1D6;
                color: white;
                font-size: 14px;
                font-weight: bold;
                padding: 10px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #0087B3;
            }
            QPushButton:disabled {
                background-color: #CCCCCC;
            }
        """)
        self.download_button.clicked.connect(self.start_download)
        button_layout.addWidget(self.download_button)
        main_layout.addLayout(button_layout)

        # 进度条
        progress_group = QGroupBox("下载进度")
        progress_layout = QVBoxLayout()
        progress_group.setLayout(progress_layout)

        self.progress_label = QLabel("等待开始...")
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        progress_layout.addWidget(self.progress_label)
        progress_layout.addWidget(self.progress_bar)

        main_layout.addWidget(progress_group)

        # 日志区域
        log_group = QGroupBox("下载日志")
        log_layout = QVBoxLayout()
        log_group.setLayout(log_layout)

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setStyleSheet("""
            QTextEdit {
                background-color: #1E1E1E;
                color: #D4D4D4;
                font-family: Consolas, Monaco, monospace;
                font-size: 10pt;
            }
        """)
        log_layout.addWidget(self.log_text)

        # 日志控制按钮
        log_button_layout = QHBoxLayout()
        self.clear_log_button = QPushButton("清空日志")
        self.clear_log_button.clicked.connect(self.clear_log)
        log_button_layout.addStretch()
        log_button_layout.addWidget(self.clear_log_button)
        log_layout.addLayout(log_button_layout)

        main_layout.addWidget(log_group)

        # 状态栏
        self.statusBar().showMessage("就绪")

        # 添加初始日志
        self.append_log("欢迎使用哔哩哔哩视频下载工具!")
        self.append_log("请输入视频链接并点击开始下载")
        self.append_log("-" * 50)

    def select_output_dir(self):
        """选择输出目录"""
        directory = QFileDialog.getExistingDirectory(
            self, "选择保存目录", self.path_input.text()
        )
        if directory:
            self.path_input.setText(directory)

    def append_log(self, message: str):
        """添加日志"""
        self.log_text.append(message)
        # 自动滚动到底部
        cursor = self.log_text.textCursor()
        cursor.movePosition(QTextCursor.End)
        self.log_text.setTextCursor(cursor)

    def clear_log(self):
        """清空日志"""
        self.log_text.clear()

    def start_download(self):
        """开始下载"""
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "警告", "请输入视频链接!")
            return

        output_dir = self.path_input.text().strip()
        if not output_dir:
            QMessageBox.warning(self, "警告", "请选择保存路径!")
            return

        quality = self.quality_combo.currentData()

        # 禁用下载按钮
        self.download_button.setEnabled(False)
        self.download_button.setText("下载中...")
        self.statusBar().showMessage("正在下载...")

        # 重置进度
        self.progress_bar.setValue(0)
        self.progress_label.setText("准备下载...")

        # 创建并启动下载线程
        self.download_thread = DownloadThread(url, output_dir, quality)
        self.download_thread.progress_signal.connect(self.update_progress)
        self.download_thread.log_signal.connect(self.append_log)
        self.download_thread.finished_signal.connect(self.download_finished)
        self.download_thread.start()

    def update_progress(self, stage: str, current: int, total: int):
        """更新进度"""
        stage_names = {
            "info": "获取视频信息",
            "video": "下载视频流",
            "audio": "下载音频流",
            "merge": "合并音视频",
        }

        stage_name = stage_names.get(stage, stage)

        if total > 0:
            progress = int((current / total) * 100)
            self.progress_bar.setValue(progress)
            self.progress_label.setText(
                f"{stage_name}: {current}/{total} ({progress}%)"
            )
        else:
            self.progress_label.setText(f"{stage_name}...")

    def download_finished(self, success: bool):
        """下载完成"""
        self.download_button.setEnabled(True)
        self.download_button.setText("开始下载")

        if success:
            self.statusBar().showMessage("下载完成!")
            self.progress_bar.setValue(100)
            self.progress_label.setText("下载完成!")
        else:
            self.statusBar().showMessage("下载失败!")
            self.progress_label.setText("下载失败!")

    def closeEvent(self, event):
        """关闭窗口事件"""
        if self.download_thread and self.download_thread.isRunning():
            reply = QMessageBox.question(
                self,
                "确认退出",
                "下载正在进行中，确定要退出吗？",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )

            if reply == QMessageBox.Yes:
                self.download_thread.terminate()
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()


def main():
    """主函数"""
    app = QApplication(sys.argv)

    # 设置应用样式
    app.setStyle("Fusion")

    # 创建主窗口
    window = BilibiliDownloaderGUI()
    window.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
