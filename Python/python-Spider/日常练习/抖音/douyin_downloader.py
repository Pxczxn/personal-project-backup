import os
import threading
import customtkinter as ctk
from tkinter import filedialog, messagebox
import yt_dlp


class DouyinDownloader:
    def __init__(self):
        self.window = ctk.CTk()
        self.window.title("抖音视频下载工具")
        self.window.geometry("700x600")

        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        self.download_path = os.path.join(os.path.expanduser("~"), "Downloads", "抖音视频")
        os.makedirs(self.download_path, exist_ok=True)

        self.is_downloading = False
        self.setup_ui()

    def setup_ui(self):
        title_label = ctk.CTkLabel(
            self.window,
            text="抖音视频下载工具",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title_label.pack(pady=20)

        url_frame = ctk.CTkFrame(self.window)
        url_frame.pack(pady=10, padx=20, fill="x")

        url_label = ctk.CTkLabel(url_frame, text="视频链接:", font=ctk.CTkFont(size=14))
        url_label.pack(side="left", padx=10)

        self.url_entry = ctk.CTkEntry(
            url_frame,
            placeholder_text="请输入抖音视频链接，然后按回车或点击下方【开始下载】按钮...",
            width=450
        )
        self.url_entry.pack(side="left", padx=10, fill="x", expand=True)
        self.url_entry.bind("<Return>", lambda e: self.start_download())

        path_frame = ctk.CTkFrame(self.window)
        path_frame.pack(pady=10, padx=20, fill="x")

        path_label = ctk.CTkLabel(path_frame, text="保存路径:", font=ctk.CTkFont(size=14))
        path_label.pack(side="left", padx=10)

        self.path_entry = ctk.CTkEntry(path_frame, width=350)
        self.path_entry.insert(0, self.download_path)
        self.path_entry.pack(side="left", padx=10, fill="x", expand=True)

        browse_btn = ctk.CTkButton(
            path_frame,
            text="浏览",
            width=80,
            command=self.browse_folder
        )
        browse_btn.pack(side="left", padx=10)

        self.progress_label = ctk.CTkLabel(
            self.window,
            text="等待下载...",
            font=ctk.CTkFont(size=12)
        )
        self.progress_label.pack(pady=10)

        self.progress_bar = ctk.CTkProgressBar(self.window, width=600)
        self.progress_bar.pack(pady=10)
        self.progress_bar.set(0)

        self.log_text = ctk.CTkTextbox(self.window, width=650, height=200)
        self.log_text.pack(pady=10, padx=20)

        button_frame = ctk.CTkFrame(self.window)
        button_frame.pack(pady=20)

        self.download_btn = ctk.CTkButton(
            button_frame,
            text="🚀 开始下载 (Enter)",
            width=200,
            height=50,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color="#1f6aa5",
            hover_color="#144870",
            command=self.start_download
        )
        self.download_btn.pack(side="left", padx=10)

        clear_btn = ctk.CTkButton(
            button_frame,
            text="清空日志",
            width=120,
            height=50,
            font=ctk.CTkFont(size=14),
            command=self.clear_log
        )
        clear_btn.pack(side="left", padx=10)

        open_folder_btn = ctk.CTkButton(
            button_frame,
            text="打开文件夹",
            width=120,
            height=50,
            font=ctk.CTkFont(size=14),
            command=self.open_download_folder
        )
        open_folder_btn.pack(side="left", padx=10)

    def browse_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.download_path = folder
            self.path_entry.delete(0, "end")
            self.path_entry.insert(0, folder)

    def log(self, message):
        self.log_text.insert("end", f"{message}\n")
        self.log_text.see("end")
        self.window.update()

    def clear_log(self):
        self.log_text.delete("1.0", "end")

    def open_download_folder(self):
        import subprocess
        path = self.path_entry.get().strip() or self.download_path
        if os.path.exists(path):
            subprocess.Popen(f'explorer "{path}"')
        else:
            messagebox.showwarning("警告", "下载文件夹不存在")

    def progress_hook(self, d):
        if d['status'] == 'downloading':
            try:
                percent_str = d.get('_percent_str', '0%').strip()
                percent = float(percent_str.replace('%', '')) / 100
                self.progress_bar.set(percent)

                downloaded = d.get('_downloaded_bytes_str', 'N/A')
                total = d.get('_total_bytes_str', 'N/A')
                speed = d.get('_speed_str', 'N/A')
                eta = d.get('_eta_str', 'N/A')

                status = f"下载中: {percent_str} | {downloaded}/{total} | 速度: {speed} | 剩余: {eta}"
                self.progress_label.configure(text=status)
                self.window.update()
            except:
                pass

        elif d['status'] == 'finished':
            self.progress_bar.set(1.0)
            self.progress_label.configure(text="下载完成，正在处理...")
            self.log("✓ 下载完成")

    def download_video(self):
        url = self.url_entry.get().strip()

        if not url:
            messagebox.showwarning("警告", "请输入视频链接")
            return

        self.is_downloading = True
        self.download_btn.configure(state="disabled", text="⏳ 下载中...")
        self.progress_bar.set(0)
        self.log(f"开始下载: {url[:80]}...")

        ydl_opts = {
            'format': 'best',
            'outtmpl': os.path.join(self.download_path, '%(title)s.%(ext)s'),
            'progress_hooks': [self.progress_hook],
            'quiet': False,
            'no_warnings': False,
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                title = info.get('title', 'unknown')
                self.log(f"视频标题: {title}")

                ydl.download([url])

                self.progress_label.configure(text="下载完成！")
                self.log(f"✓ 保存位置: {self.download_path}")
                messagebox.showinfo("成功", f"视频下载成功！\n保存位置: {self.download_path}")

        except Exception as e:
            self.log(f"✗ 下载失败: {str(e)}")
            self.progress_label.configure(text="下载失败")
            messagebox.showerror("错误", f"下载失败: {str(e)}")

        finally:
            self.is_downloading = False
            self.download_btn.configure(state="normal", text="🚀 开始下载 (Enter)")
            self.progress_bar.set(0)

    def start_download(self):
        if not self.is_downloading:
            thread = threading.Thread(target=self.download_video, daemon=True)
            thread.start()

    def run(self):
        self.window.mainloop()


if __name__ == "__main__":
    app = DouyinDownloader()
    app.run()
