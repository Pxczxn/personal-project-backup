"""
哔哩哔哩视频下载核心模块
支持单个视频和分P视频下载
"""

import os
import re
import json
import requests
from typing import Dict, List, Optional, Callable
from urllib.parse import urlparse, parse_qs


class BilibiliDownloader:
    """哔哩哔哩视频下载器"""

    def __init__(self, output_dir: str = "./downloads"):
        """
        初始化下载器

        Args:
            output_dir: 下载文件保存目录
        """
        self.output_dir = output_dir
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36",
                "Referer": "https://www.bilibili.com",
            }
        )

        # 创建下载目录
        os.makedirs(output_dir, exist_ok=True)

        # 检测ffmpeg是否可用
        self.has_ffmpeg = self._check_ffmpeg()
        if not self.has_ffmpeg:
            print("警告: 未检测到ffmpeg，将只下载视频流（无音频）")
            print("如需完整音视频，请安装ffmpeg: https://ffmpeg.org/download.html")

    def _check_ffmpeg(self) -> bool:
        """检查ffmpeg是否可用"""
        try:
            import subprocess

            result = subprocess.run(
                ["ffmpeg", "-version"], capture_output=True, timeout=5
            )
            return result.returncode == 0
        except:
            return False

    def extract_video_id(self, url: str) -> Optional[Dict[str, str]]:
        """
        从URL中提取视频ID

        Args:
            url: B站视频URL

        Returns:
            包含bvid或aid的字典，失败返回None
        """
        # 支持的URL格式:
        # https://www.bilibili.com/video/BV1xx411c7XZ
        # https://www.bilibili.com/video/av12345678
        # https://b23.tv/xxxxx (短链接)

        # 处理短链接
        if "b23.tv" in url:
            try:
                response = self.session.get(url, allow_redirects=True, timeout=10)
                url = response.url
            except Exception as e:
                print(f"短链接解析失败: {e}")
                return None

        # 提取BV号
        bv_match = re.search(r"BV[a-zA-Z0-9]+", url)
        if bv_match:
            return {"bvid": bv_match.group()}

        # 提取AV号
        av_match = re.search(r"av(\d+)", url)
        if av_match:
            return {"aid": av_match.group(1)}

        return None

    def get_video_info(self, video_id: Dict[str, str]) -> Optional[Dict]:
        """
        获取视频信息

        Args:
            video_id: 包含bvid或aid的字典

        Returns:
            视频信息字典，失败返回None
        """
        api_url = "https://api.bilibili.com/x/web-interface/view"

        try:
            response = self.session.get(api_url, params=video_id, timeout=10)
            data = response.json()

            if data["code"] == 0:
                return data["data"]
            else:
                print(f"获取视频信息失败: {data.get('message', '未知错误')}")
                return None
        except Exception as e:
            print(f"请求视频信息异常: {e}")
            return None

    def get_download_url(
        self, video_id: Dict[str, str], cid: int, qn: int = 80
    ) -> Optional[Dict]:
        """
        获取视频下载地址

        Args:
            video_id: 包含bvid或aid的字典
            cid: 视频分P的cid
            qn: 清晰度 (16:流畅 32:清晰 64:高清 80:超清 112:高码率 116:1080P60)

        Returns:
            包含视频和音频URL、实际清晰度等信息的字典，失败返回None
        """
        api_url = "https://api.bilibili.com/x/player/playurl"

        quality_names = {
            16: "流畅 360P",
            32: "清晰 480P",
            64: "高清 720P",
            80: "超清 1080P",
            112: "高码率 1080P+",
            116: "1080P60帧",
        }

        # 如果没有ffmpeg，优先获取durl格式（完整视频）
        if not self.has_ffmpeg:
            params = {
                "cid": cid,
                "qn": qn,
                "fnval": 0,  # 获取durl格式（完整视频）
                "fourk": 1,
            }
            params.update(video_id)

            try:
                response = self.session.get(api_url, params=params, timeout=10)
                data = response.json()

                if data["code"] == 0:
                    actual_quality = data["data"].get("quality", qn)
                    accept_quality = data["data"].get("accept_quality", [])

                    durl = data["data"].get("durl")
                    if durl:
                        # 检查是否获取到了请求的清晰度
                        if actual_quality != qn:
                            print(
                                f"警告: 请求清晰度 {quality_names.get(qn, qn)}，实际获取 {quality_names.get(actual_quality, actual_quality)}"
                            )
                            if qn not in accept_quality:
                                print(
                                    f"失败原因: 该视频不支持 {quality_names.get(qn, qn)}"
                                )
                                print(
                                    f"可用清晰度: {', '.join([quality_names.get(q, str(q)) for q in accept_quality])}"
                                )
                                return None

                        return {
                            "video": durl[0]["url"],
                            "audio": None,
                            "quality": actual_quality,
                            "requested_quality": qn,
                            "accept_quality": accept_quality,
                        }
            except Exception as e:
                print(f"获取durl格式失败，尝试dash格式: {e}")

        # 获取dash格式（分离的音视频）
        params = {
            "cid": cid,
            "qn": qn,
            "fnval": 16,  # 获取dash格式
            "fourk": 1,
        }
        params.update(video_id)

        try:
            response = self.session.get(api_url, params=params, timeout=10)
            data = response.json()

            if data["code"] == 0:
                actual_quality = data["data"].get("quality", qn)
                accept_quality = data["data"].get("accept_quality", [])

                # 检查是否获取到了请求的清晰度
                if actual_quality != qn:
                    print(
                        f"警告: 请求清晰度 {quality_names.get(qn, qn)}，实际获取 {quality_names.get(actual_quality, actual_quality)}"
                    )
                    if qn not in accept_quality:
                        print(f"失败原因: 该视频不支持 {quality_names.get(qn, qn)}")
                        print(
                            f"可用清晰度: {', '.join([quality_names.get(q, str(q)) for q in accept_quality])}"
                        )
                        if not self.has_ffmpeg:
                            print("提示: 部分高清晰度需要登录或大会员权限")
                        return None

                dash = data["data"].get("dash")
                if dash:
                    video_list = dash.get("video", [])
                    audio_list = dash.get("audio", [])

                    if not video_list:
                        print("错误: 未找到视频流")
                        return None

                    video_url = video_list[0]["baseUrl"]
                    audio_url = audio_list[0]["baseUrl"] if audio_list else None

                    # 获取实际视频流信息
                    video_info = video_list[0]
                    actual_video_quality = video_info.get("id", actual_quality)

                    return {
                        "video": video_url,
                        "audio": audio_url,
                        "quality": actual_quality,
                        "requested_quality": qn,
                        "accept_quality": accept_quality,
                        "video_codec": video_info.get("codecs", "unknown"),
                        "width": video_info.get("width", 0),
                        "height": video_info.get("height", 0),
                    }
                else:
                    # 尝试获取durl格式（旧版API）
                    durl = data["data"].get("durl")
                    if durl:
                        return {
                            "video": durl[0]["url"],
                            "audio": None,
                            "quality": actual_quality,
                            "requested_quality": qn,
                            "accept_quality": accept_quality,
                        }

            print(f"获取下载地址失败: {data.get('message', '未知错误')}")
            print(f"错误代码: {data.get('code', 'unknown')}")
            return None
        except Exception as e:
            print(f"请求下载地址异常: {e}")
            return None

    def download_file(
        self,
        url: str,
        filepath: str,
        progress_callback: Optional[Callable[[int, int], None]] = None,
    ) -> bool:
        """
        下载文件

        Args:
            url: 下载URL
            filepath: 保存路径
            progress_callback: 进度回调函数 callback(downloaded, total)

        Returns:
            下载是否成功
        """
        try:
            response = self.session.get(url, stream=True, timeout=30)
            response.raise_for_status()

            total_size = int(response.headers.get("content-length", 0))
            downloaded_size = 0

            with open(filepath, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded_size += len(chunk)

                        if progress_callback:
                            progress_callback(downloaded_size, total_size)

            return True
        except Exception as e:
            print(f"下载文件失败: {e}")
            if os.path.exists(filepath):
                os.remove(filepath)
            return False

    def merge_video_audio(
        self, video_path: str, audio_path: str, output_path: str
    ) -> bool:
        """
        合并视频和音频文件（需要ffmpeg）

        Args:
            video_path: 视频文件路径
            audio_path: 音频文件路径
            output_path: 输出文件路径

        Returns:
            合并是否成功
        """
        try:
            import subprocess

            cmd = [
                "ffmpeg",
                "-i",
                video_path,
                "-i",
                audio_path,
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-y",
                output_path,
            ]

            result = subprocess.run(cmd, capture_output=True, text=True)

            if result.returncode == 0:
                # 删除临时文件
                os.remove(video_path)
                os.remove(audio_path)
                return True
            else:
                print(f"合并失败: {result.stderr}")
                return False
        except FileNotFoundError:
            print("未找到ffmpeg，请先安装ffmpeg")
            return False
        except Exception as e:
            print(f"合并异常: {e}")
            return False

    def download_video(
        self,
        url: str,
        quality: int = 80,
        progress_callback: Optional[Callable[[str, int, int], None]] = None,
    ) -> bool:
        """
        下载视频

        Args:
            url: B站视频URL
            quality: 清晰度
            progress_callback: 进度回调 callback(stage, current, total)
                             stage: 'info'|'video'|'audio'|'merge'

        Returns:
            下载是否成功
        """
        # 提取视频ID
        video_id = self.extract_video_id(url)
        if not video_id:
            print("无效的视频URL")
            return False

        # 获取视频信息
        if progress_callback:
            progress_callback("info", 0, 1)

        video_info = self.get_video_info(video_id)
        if not video_info:
            return False

        title = video_info["title"]
        # 清理文件名中的非法字符
        title = re.sub(r'[\\/:*?"<>|]', "_", title)

        print(f"视频标题: {title}")
        print(f"UP主: {video_info['owner']['name']}")
        print(f"分P数量: {len(video_info['pages'])}")

        # 下载所有分P
        success_count = 0
        for idx, page in enumerate(video_info["pages"], 1):
            page_title = page["part"] if page["part"] != title else f"P{idx}"
            page_title = re.sub(r'[\\/:*?"<>|]', "_", page_title)

            print(f"\n下载 P{idx}: {page_title}")

            # 获取下载地址
            download_urls = self.get_download_url(video_id, page["cid"], quality)
            if not download_urls:
                print(f"P{idx} 获取下载地址失败，跳过")
                continue

            # 显示实际下载信息
            quality_names = {
                16: "流畅 360P",
                32: "清晰 480P",
                64: "高清 720P",
                80: "超清 1080P",
                112: "高码率 1080P+",
                116: "1080P60帧",
            }

            actual_quality = download_urls.get("quality", quality)
            requested_quality = download_urls.get("requested_quality", quality)

            if actual_quality == requested_quality:
                print(f"清晰度: {quality_names.get(actual_quality, actual_quality)}")
            else:
                print(
                    f"请求清晰度: {quality_names.get(requested_quality, requested_quality)}"
                )
                print(
                    f"实际清晰度: {quality_names.get(actual_quality, actual_quality)}"
                )

            # 显示视频详细信息
            if "width" in download_urls and "height" in download_urls:
                print(f"分辨率: {download_urls['width']}x{download_urls['height']}")
            if "video_codec" in download_urls:
                print(f"编码: {download_urls['video_codec']}")

            has_audio = download_urls.get("audio") is not None
            print(f"音频: {'有' if has_audio else '无'}")

            # 下载视频
            if len(video_info["pages"]) > 1:
                filename = f"{title}_P{idx}_{page_title}.mp4"
            else:
                filename = f"{title}.mp4"

            output_path = os.path.join(self.output_dir, filename)

            if download_urls["audio"] and self.has_ffmpeg:
                # 需要分别下载视频和音频
                video_temp = output_path + ".video.tmp"
                audio_temp = output_path + ".audio.tmp"

                # 下载视频流
                print("下载视频流...")
                if progress_callback:
                    progress_callback("video", idx, len(video_info["pages"]))

                if not self.download_file(download_urls["video"], video_temp):
                    continue

                # 下载音频流
                print("下载音频流...")
                if progress_callback:
                    progress_callback("audio", idx, len(video_info["pages"]))

                if not self.download_file(download_urls["audio"], audio_temp):
                    os.remove(video_temp)
                    continue

                # 合并视频和音频
                print("合并视频和音频...")
                if progress_callback:
                    progress_callback("merge", idx, len(video_info["pages"]))

                if self.merge_video_audio(video_temp, audio_temp, output_path):
                    print(f"✓ P{idx} 下载完成: {output_path}")
                    success_count += 1
                else:
                    print(f"✗ P{idx} 合并失败，保留临时文件")
                    # 重命名临时文件以便用户手动合并
                    video_final = output_path.replace(".mp4", "_video.mp4")
                    audio_final = output_path.replace(".mp4", "_audio.mp4")
                    os.rename(video_temp, video_final)
                    os.rename(audio_temp, audio_final)
                    print(f"视频文件: {video_final}")
                    print(f"音频文件: {audio_final}")
                    print(f"提示: 安装ffmpeg后可手动合并")
            else:
                # 直接下载完整视频（无音频或无ffmpeg）
                if download_urls["audio"] and not self.has_ffmpeg:
                    print("✗ 错误: 该视频需要ffmpeg合并音视频")
                    print("失败原因: 未安装ffmpeg，无法下载分离的音视频流")
                    print("解决方法: 请安装ffmpeg后重试，或选择较低清晰度")
                    continue

                print("下载视频...")
                if progress_callback:
                    progress_callback("video", idx, len(video_info["pages"]))

                if self.download_file(download_urls["video"], output_path):
                    print(f"✓ P{idx} 下载完成: {output_path}")
                    success_count += 1
                else:
                    print(f"✗ P{idx} 下载失败")

        print(f"\n下载完成: {success_count}/{len(video_info['pages'])}")
        return success_count > 0


if __name__ == "__main__":
    # 测试代码
    downloader = BilibiliDownloader()

    # 示例URL
    test_url = "https://www.bilibili.com/video/BV1xx411c7XZ"

    def progress(stage, current, total):
        print(f"[{stage}] {current}/{total}")

    downloader.download_video(test_url, quality=80, progress_callback=progress)
