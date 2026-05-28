# FFmpeg 安装指南

## Windows 安装方法

### 方法1：使用 Scoop（推荐）

```powershell
# 安装 Scoop（如果还没有）
Set-ExecutionPolicy RemoteSigned -Scope CurrentUser
irm get.scoop.sh | iex

# 安装 ffmpeg
scoop install ffmpeg

# 验证安装
ffmpeg -version
```

### 方法2：使用 Chocolatey

```powershell
# 以管理员身份运行 PowerShell
# 安装 Chocolatey（如果还没有）
Set-ExecutionPolicy Bypass -Scope Process -Force
[System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072
iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))

# 安装 ffmpeg
choco install ffmpeg

# 验证安装
ffmpeg -version
```

### 方法3：手动安装

1. **下载 ffmpeg**
   - 访问: https://github.com/BtbN/FFmpeg-Builds/releases
   - 下载: `ffmpeg-master-latest-win64-gpl.zip`

2. **解压文件**
   - 解压到 `C:\ffmpeg`
   - 确保目录结构为: `C:\ffmpeg\bin\ffmpeg.exe`

3. **添加到系统 PATH**
   
   **方法A：通过图形界面**
   - 右键点击"此电脑" → 属性
   - 点击"高级系统设置"
   - 点击"环境变量"
   - 在"系统变量"中找到 `Path`，双击编辑
   - 点击"新建"，添加 `C:\ffmpeg\bin`
   - 点击"确定"保存所有窗口
   
   **方法B：通过命令行（管理员权限）**
   ```powershell
   [Environment]::SetEnvironmentVariable("Path", $env:Path + ";C:\ffmpeg\bin", "Machine")
   ```

4. **验证安装**
   - 重新打开命令提示符或 PowerShell
   - 运行: `ffmpeg -version`
   - 如果显示版本信息，说明安装成功

### 方法4：使用 winget（Windows 10/11）

```powershell
winget install --id=Gyan.FFmpeg -e

# 验证安装
ffmpeg -version
```

## macOS 安装方法

### 使用 Homebrew（推荐）

```bash
# 安装 Homebrew（如果还没有）
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# 安装 ffmpeg
brew install ffmpeg

# 验证安装
ffmpeg -version
```

### 使用 MacPorts

```bash
sudo port install ffmpeg

# 验证安装
ffmpeg -version
```

## Linux 安装方法

### Ubuntu/Debian

```bash
sudo apt update
sudo apt install ffmpeg

# 验证安装
ffmpeg -version
```

### CentOS/RHEL/Fedora

```bash
# CentOS/RHEL 需要先启用 EPEL 仓库
sudo yum install epel-release
sudo yum install ffmpeg

# Fedora
sudo dnf install ffmpeg

# 验证安装
ffmpeg -version
```

### Arch Linux

```bash
sudo pacman -S ffmpeg

# 验证安装
ffmpeg -version
```

## 验证安装

安装完成后，在终端/命令提示符中运行：

```bash
ffmpeg -version
```

应该看到类似以下输出：

```
ffmpeg version N-109684-g6a4004178f Copyright (c) 2000-2023 the FFmpeg developers
built with gcc 12.2.0 (Rev10, Built by MSYS2 project)
configuration: --enable-gpl --enable-version3 ...
```

## 常见问题

### Windows: 提示 "ffmpeg 不是内部或外部命令"

**解决方法：**
1. 确认 ffmpeg.exe 在 `C:\ffmpeg\bin` 目录下
2. 确认已将 `C:\ffmpeg\bin` 添加到系统 PATH
3. 重新打开命令提示符/PowerShell（必须重启终端）
4. 如果还不行，重启电脑

### 权限问题

**Windows:**
- 以管理员身份运行 PowerShell/命令提示符

**macOS/Linux:**
- 使用 `sudo` 命令

### 下载速度慢

**使用国内镜像：**

```bash
# Windows (Scoop)
scoop config SCOOP_REPO https://gitee.com/scoop-bucket/scoop

# macOS (Homebrew)
export HOMEBREW_BOTTLE_DOMAIN=https://mirrors.tuna.tsinghua.edu.cn/homebrew-bottles
```

## 无 ffmpeg 使用说明

如果暂时无法安装 ffmpeg，本工具会：

1. **自动降级**：尝试下载完整视频（无音频分离）
2. **保留临时文件**：如果必须下载分离的音视频，会保存为：
   - `视频名_video.mp4`（视频流）
   - `视频名_audio.mp4`（音频流）

3. **手动合并**：可以稍后安装 ffmpeg 后手动合并：

```bash
ffmpeg -i 视频名_video.mp4 -i 视频名_audio.mp4 -c:v copy -c:a aac 视频名.mp4
```

## 推荐配置

安装完 ffmpeg 后，建议重启程序以确保检测到 ffmpeg。

程序启动时会自动检测 ffmpeg：
- ✓ 检测到 ffmpeg：可下载完整音视频并自动合并
- ✗ 未检测到 ffmpeg：只下载视频流（无音频）

## 获取帮助

如果遇到问题：
1. 确认 ffmpeg 版本 >= 4.0
2. 检查系统 PATH 配置
3. 尝试重启终端/电脑
4. 查看程序日志获取详细错误信息
