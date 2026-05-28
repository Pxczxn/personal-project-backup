# 哔哩哔哩视频下载工具

一个基于Python的可视化哔哩哔哩视频下载工具，支持图形界面操作，可下载B站视频（包括分P视频）。

## 功能特点

- ✅ 图形化界面，操作简单直观
- ✅ 支持多种视频链接格式（BV号、AV号、短链接）
- ✅ 支持分P视频批量下载
- ✅ 多种清晰度选择（360P - 1080P60）
- ✅ 实时下载进度显示
- ✅ 详细的下载日志
- ✅ 自动合并音视频流

## 系统要求

- Python 3.7+
- ffmpeg（用于合并音视频）

## 安装步骤

### 1. 克隆或下载项目

```bash
cd 哔哩哔哩
```

### 2. 安装Python依赖

```bash
pip install -r requirements.txt
```

### 3. 安装ffmpeg

#### Windows:
1. 下载ffmpeg: https://ffmpeg.org/download.html
2. 解压到任意目录
3. 将ffmpeg的bin目录添加到系统PATH环境变量

#### macOS:
```bash
brew install ffmpeg
```

#### Linux:
```bash
sudo apt-get install ffmpeg  # Ubuntu/Debian
sudo yum install ffmpeg      # CentOS/RHEL
```

### 4. 验证ffmpeg安装

```bash
ffmpeg -version
```

**详细安装教程请查看：[FFMPEG_INSTALL.md](FFMPEG_INSTALL.md)**

**注意：如果暂时无法安装ffmpeg，程序仍可运行，但只能下载视频流（无音频）。**

## 使用方法

### 启动图形界面

```bash
python main.py
```

或直接运行：

```bash
python gui.py
```

### 使用步骤

1. 在"视频链接"输入框中粘贴B站视频URL
2. 选择保存路径（默认为当前目录的downloads文件夹）
3. 选择视频清晰度
4. 点击"开始下载"按钮
5. 等待下载完成

### 支持的链接格式

- 标准链接: `https://www.bilibili.com/video/BV1xx411c7XZ`
- AV号链接: `https://www.bilibili.com/video/av12345678`
- 短链接: `https://b23.tv/xxxxx`

## 清晰度说明

| 代码 | 清晰度 | 分辨率 |
|------|--------|--------|
| 16   | 流畅   | 360P   |
| 32   | 清晰   | 480P   |
| 64   | 高清   | 720P   |
| 80   | 超清   | 1080P  |
| 112  | 高码率 | 1080P+ |
| 116  | 超高清 | 1080P60|

注意：实际可用清晰度取决于视频本身和账号权限（大会员可下载更高清晰度）。

## 命令行使用

如果只需要核心下载功能，可以直接使用下载模块：

```python
from bilibili_downloader import BilibiliDownloader

# 创建下载器
downloader = BilibiliDownloader(output_dir="./downloads")

# 下载视频
url = "https://www.bilibili.com/video/BV1xx411c7XZ"
downloader.download_video(url, quality=80)
```

## 项目结构

```
哔哩哔哩/
├── main.py                 # 主程序入口
├── gui.py                  # 图形界面模块
├── bilibili_downloader.py  # 视频下载核心模块
├── config.py               # 配置文件
├── requirements.txt        # Python依赖
├── README.md              # 说明文档
└── downloads/             # 默认下载目录（自动创建）
```

## 核心模块说明

### bilibili_downloader.py

视频下载核心模块，提供以下功能：

- `extract_video_id()`: 从URL提取视频ID
- `get_video_info()`: 获取视频信息
- `get_download_url()`: 获取视频下载地址
- `download_file()`: 下载文件
- `merge_video_audio()`: 合并音视频
- `download_video()`: 完整下载流程

### gui.py

图形界面模块，基于PyQt5实现：

- 视频链接输入
- 保存路径选择
- 清晰度选择
- 下载进度显示
- 实时日志输出

### config.py

配置文件，包含：

- 默认下载目录
- 清晰度选项
- API地址
- 请求头配置
- 超时设置

## 常见问题

### 1. 下载失败

- 检查网络连接
- 确认视频链接有效
- 检查是否需要登录（部分视频需要大会员）
- 查看日志获取详细错误信息

### 2. 无法合并音视频

- 确认ffmpeg已正确安装
- 检查ffmpeg是否在系统PATH中
- 尝试手动指定ffmpeg路径（修改config.py）

### 3. 清晰度不可用

- 部分清晰度需要大会员权限
- 视频本身可能不支持高清晰度
- 尝试选择较低清晰度

### 4. 分P视频下载

工具会自动检测并下载所有分P，文件名格式：
- 单P视频: `视频标题.mp4`
- 多P视频: `视频标题_P1_分P标题.mp4`

## 注意事项

1. 请遵守B站用户协议，仅下载自己有权访问的内容
2. 下载的视频仅供个人学习使用，请勿用于商业用途
3. 频繁下载可能触发B站反爬机制，建议适度使用
4. 部分视频需要登录或大会员权限才能下载高清晰度

## 技术栈

- Python 3.7+
- PyQt5 (图形界面)
- requests (网络请求)
- ffmpeg (音视频处理)

## 开发计划

- [ ] 支持登录功能（Cookie）
- [ ] 支持批量下载（多个视频）
- [ ] 支持下载字幕
- [ ] 支持下载封面
- [ ] 支持断点续传
- [ ] 支持下载历史记录
- [ ] 支持自定义文件名格式

## 许可证

本项目仅供学习交流使用。

## 免责声明

本工具仅用于技术学习和研究，使用本工具下载的视频请勿用于商业用途。用户使用本工具产生的任何法律责任由用户自行承担，与开发者无关。

## 贡献

欢迎提交Issue和Pull Request！

## 更新日志

### v1.0.0 (2026-05-25)
- 初始版本发布
- 支持基本的视频下载功能
- 实现图形界面
- 支持多清晰度选择
- 支持分P视频下载
