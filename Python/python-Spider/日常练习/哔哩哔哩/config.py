"""
配置文件
"""

import os

# 默认下载目录
DEFAULT_DOWNLOAD_DIR = os.path.join(os.getcwd(), "downloads")

# 默认清晰度
DEFAULT_QUALITY = 80  # 超清 1080P

# 清晰度选项
QUALITY_OPTIONS = {
    16: "流畅 360P",
    32: "清晰 480P",
    64: "高清 720P",
    80: "超清 1080P",
    112: "高码率 1080P+",
    116: "1080P60",
}

# 请求头
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://www.bilibili.com",
}

# API地址
API_URLS = {
    "video_info": "https://api.bilibili.com/x/web-interface/view",
    "play_url": "https://api.bilibili.com/x/player/playurl",
}

# 超时设置（秒）
REQUEST_TIMEOUT = 10
DOWNLOAD_TIMEOUT = 30

# 下载块大小（字节）
CHUNK_SIZE = 8192

# 是否自动合并音视频
AUTO_MERGE = True

# ffmpeg路径（如果不在PATH中，需要指定完整路径）
FFMPEG_PATH = "ffmpeg"
