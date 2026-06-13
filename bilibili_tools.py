import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import BytesIO
from tkinter import messagebox, filedialog, Toplevel, ttk
from urllib.parse import urlencode

import requests
from PIL import Image, ImageTk

from mpv_data import mpv_base64

# 全局配置
HEADERS = {"User-Agent": "Mozilla/5.0", "Referer": "https://www.bilibili.com/"}
mpv_process = None

# ====================== MPV 播放器相关 ======================
def extract_mpv():
    mpv_path = os.path.join(tempfile.gettempdir(), "mpv.exe")
    if os.path.exists(mpv_path):
        return mpv_path
    with open(mpv_path, "wb") as f:
        f.write(base64.b64decode(mpv_base64))
    return mpv_path

# ====================== 视频解析核心 ======================
def get_real_video_url(bvid, cid):
    playurl_api = f"https://api.bilibili.com/x/player/playurl?bvid={bvid}&cid={cid}&qn=80&platform=html5"
    try:
        res = requests.get(playurl_api, headers=HEADERS, timeout=10)
        data = res.json()
        if data["code"] != 0:
            return f"https://www.bilibili.com/video/{bvid}"
        if "durl" in data["data"]:
            return data["data"]["durl"][0]["url"]
        elif "dash" in data["data"]:
            return data["data"]["dash"]["video"][0]["baseUrl"]
        return f"https://www.bilibili.com/video/{bvid}"
    except:
        return f"https://www.bilibili.com/video/{bvid}"

def getbilibili(text):
    match = re.search(r"(https?://www\.bilibili\.com/video/(BV\w+|av\d+))", text, re.IGNORECASE)
    if not match:
        return "链接格式错误，请输入有效的B站视频链接"
    url = match.group(1)
    bvid = ""

    if "/video/BV" in url:
        bvid = url.split("video/")[1].split("/")[0]
    elif "/video/av" in url.lower():
        aid = url.split("video/")[1].lower().replace("av", "")
        try:
            res = requests.get(f"https://api.bilibili.com/x/web-interface/view?aid={aid}", headers=HEADERS, timeout=10)
            data = res.json()
            if data["code"] != 0:
                return f"获取BV失败：{data.get('message')}"
            bvid = data["data"]["bvid"]
        except Exception as e:
            return f"网络异常：{str(e)}"

    api_url = f"https://api.bilibili.com/x/web-interface/view?bvid={bvid}"
    try:
        response = requests.get(api_url, headers=HEADERS, timeout=10)
        info_data = response.json()
        if info_data["code"] != 0:
            return f"获取视频信息失败：{info_data.get('message')}"
        info = info_data["data"]
    except Exception as e:
        return f"网络异常：{str(e)}"

    video_url = get_real_video_url(info["bvid"], info["cid"])
    return {
        "视频标题": info["title"],
        "视频简介": info["desc"].strip() if info["desc"] else "暂无简介",
        "视频封面": info["pic"],
        "视频链接": video_url,
        "UP主": info["owner"]["name"],
        "播放量": info["stat"]["view"],
        "点赞数": info["stat"]["like"],
        "投币数": info["stat"]["coin"],
        "收藏数": info["stat"]["favorite"],
        "分享数": info["stat"]["share"]
    }
# ====================== WBI关键词搜索 ======================

MIXIN_KEY_ENC_TAB = [
    46, 47, 18, 2, 53, 8, 23, 32, 15, 50,
    10, 31, 58, 3, 45, 35, 27, 43, 5, 49,
    33, 9, 42, 19, 29, 28, 14, 39, 12, 38,
    41, 13, 37, 48, 7, 16, 24, 55, 40, 61,
    26, 17, 0, 1, 60, 51, 30, 4, 22, 25,
    54, 21, 56, 59, 6, 63, 57, 62, 11, 36,
    20, 34, 44, 52
]

def get_wbi_keys():
    url = "https://api.bilibili.com/x/web-interface/nav"

    res = requests.get(url, headers=HEADERS, timeout=10)
    data = res.json()["data"]

    img_url = data["wbi_img"]["img_url"]
    sub_url = data["wbi_img"]["sub_url"]

    img_key = img_url.rsplit("/", 1)[1].split(".")[0]
    sub_key = sub_url.rsplit("/", 1)[1].split(".")[0]

    return img_key, sub_key


def get_mixin_key(orig):
    return "".join([orig[i] for i in MIXIN_KEY_ENC_TAB])[:32]


def enc_wbi(params, img_key, sub_key):
    mixin_key = get_mixin_key(img_key + sub_key)

    params["wts"] = int(time.time())

    params = dict(sorted(params.items()))

    params = {
        k: str(v).replace("!", "")
                 .replace("'", "")
                 .replace("(", "")
                 .replace(")", "")
                 .replace("*", "")
        for k, v in params.items()
    }

    query = urlencode(params)

    w_rid = hashlib.md5(
        (query + mixin_key).encode("utf-8")
    ).hexdigest()

    params["w_rid"] = w_rid

    return params


def process_search_video(item):

    try:

        title = (
            item["title"]
            .replace("<em class=\"keyword\">", "")
            .replace("</em>", "")
        )

        bvid = item["bvid"]

        # 获取真实视频地址
        api = f"https://api.bilibili.com/x/web-interface/view?bvid={bvid}"

        res = requests.get(api, headers=HEADERS, timeout=10)

        info_data = res.json()

        if info_data["code"] == 0:

            info = info_data["data"]

            real_video_url = get_real_video_url(
                info["bvid"],
                info["cid"]
            )

        else:

            real_video_url = f"https://www.bilibili.com/video/{bvid}"

        return {
            "标题": title,
            "UP主": item["author"],
            "播放量": item["play"],
            "视频链接": real_video_url,  # 改名
            "视频封面": "https:" + item["pic"]
        }

    except:

        return {
            "标题": item.get("title", "未知视频"),
            "UP主": item.get("author", "未知"),
            "播放量": item.get("play", 0),
            "视频链接": f"https://www.bilibili.com/video/{item.get('bvid', '')}",
            "视频封面": "https:" + item.get("pic", "")
        }


def bilibili_search(keyword, page=1):

    try:

        img_key, sub_key = get_wbi_keys()

        params = {
            "keyword": keyword,
            "page": page,
            "search_type": "video",
            "order": "totalrank"
        }

        signed_params = enc_wbi(params, img_key, sub_key)

        url = "https://api.bilibili.com/x/web-interface/wbi/search/type"

        res = requests.get(
            url,
            headers=HEADERS,
            params=signed_params,
            timeout=10
        )

        data = res.json()

        if data["code"] != 0:
            return f"搜索失败：{data.get('message')}"

        result = data["data"]["result"]

        if not result:
            return []

        video_list = []

        # 多线程并发查询
        with ThreadPoolExecutor(max_workers=12) as executor:

            futures = []

            for item in result:
                futures.append(
                    executor.submit(process_search_video, item)
                )

            for future in as_completed(futures):
                video_list.append(future.result())

        return video_list

    except Exception as e:

        return f"搜索异常：{str(e)}"
# ====================== 热门视频 ======================
def fetch_hot_video(item, rank):
    try:
        real_video_url = get_real_video_url(item["bvid"], item["cid"])
        return {
            "排名": f"TOP{rank}",
            "标题": item["title"],
            "UP主": item["owner"]["name"],
            "播放量": item["stat"]["view"],
            "视频链接": real_video_url,
            "视频封面": item["pic"]
        }
    except:
        return {
            "排名": f"TOP{rank}",
            "标题": item["title"],
            "UP主": item["owner"]["name"],
            "播放量": item["stat"]["view"],
            "视频链接": f"https://www.bilibili.com/video/{item['bvid']}",
            "视频封面": item["pic"]
        }

def get_bilibili_hot(page=1, ps=10):
    api_url = f"https://api.bilibili.com/x/web-interface/popular?pn={page}&ps={ps}"
    try:
        res = requests.get(api_url, headers=HEADERS, timeout=10)
        data = res.json()
        if data["code"] != 0:
            return f"热门视频获取失败：{data.get('message')}"
        video_list = data["data"]["list"]
        if not video_list:
            return []

        hot_list = []
        with ThreadPoolExecutor(max_workers=8) as executor:
            futures = []
            start_rank = (page - 1) * ps + 1
            for idx, item in enumerate(video_list, start_rank):
                futures.append(executor.submit(fetch_hot_video, item, idx))
            for future in as_completed(futures):
                hot_list.append(future.result())

        hot_list.sort(key=lambda x: int(x["排名"].replace("TOP", "")))
        return hot_list
    except Exception as e:
        return f"网络异常：{str(e)}"

# ====================== 播放视频 ======================
def play_video(video_url, button=None):

    global mpv_process

    try:

        # 如果播放器还在运行
        if mpv_process and mpv_process.poll() is None:
            messagebox.showinfo("提示", "播放器正在运行")
            return

        original_text = "播放"

        if button:
            original_text = button.cget("text")
            button.config(
                state=tk.DISABLED,
                text="加载中..."
            )

        mpv_path = extract_mpv()

        if not os.path.exists(mpv_path):
            raise FileNotFoundError("mpv释放失败")

        # 启动播放器
        mpv_process = subprocess.Popen(
            [mpv_path, video_url]
        )

        # 后台检测播放器退出
        def monitor():

            global mpv_process

            try:

                mpv_process.wait()

            except:
                pass

            mpv_process = None

            # 恢复按钮
            if button:

                try:

                    button.after(
                        0,
                        lambda: button.config(
                            state=tk.NORMAL,
                            text=original_text
                        )
                    )

                except:
                    pass

        threading.Thread(
            target=monitor,
            daemon=True
        ).start()

    except Exception as e:

        mpv_process = None

        if button:

            button.config(
                state=tk.NORMAL,
                text="播放"
            )

        messagebox.showerror(
            "播放失败",
            str(e)
        )
def download_video(video_url, title="视频", root=None):
    invalid_chars = ['\\', '/', ':', '*', '?', '"', '<', '>', '|']
    for char in invalid_chars:
        title = title.replace(char, '')

    save_path = filedialog.asksaveasfilename(
        title="保存视频",
        initialfile=title,
        defaultextension=".mp4",
        filetypes=[("MP4视频", "*.mp4")]
    )
    if not save_path:
        return

    temp_dir = save_path + ".tmp"
    # 新增：提前清理可能残留的旧临时目录
    if os.path.exists(temp_dir):
        try:
            shutil.rmtree(temp_dir)
        except Exception as e:
            print(f"清理旧临时目录失败: {e}")
    os.makedirs(temp_dir, exist_ok=True)
    task_file = os.path.join(temp_dir, "task.json")

    # ------------------- 断点续传检测 -------------------
    thread_num = 8
    total_size = 0
    resume_task = False

    if os.path.exists(task_file):
        try:
            info = json.load(open(task_file, "r", encoding="utf-8"))
            thread_num = info.get("thread_num", 8)
            total_size = info.get("total_size", 0)
            resume_task = True
            print(f"检测到未完成任务，自动恢复 {thread_num} 线程")
        except:
            resume_task = False

    # ------------------- 线程选择窗口 -------------------
    if not resume_task:
        thread_win = tk.Toplevel(root)
        thread_win.title("选择下载线程数")
        thread_win.geometry("380x180")
        thread_win.resizable(False, False)
        thread_win.attributes("-topmost", True)

        tk.Label(thread_win, text="⚙️ 下载线程设置", font=("微软雅黑", 14, "bold")).pack(pady=8)
        tk.Label(thread_win, text="建议：普通网络 4~8 线程\n千兆网络 16~32 线程", font=("微软雅黑", 10)).pack()

        thread_var = tk.IntVar(value=8)
        thread_combo = ttk.Combobox(thread_win, textvariable=thread_var,
                                    values=[1, 2, 4, 8, 16, 24, 32], state="readonly", width=10, font=("微软雅黑", 11))
        thread_combo.pack(pady=8)

        confirm_flag = False
        def confirm():
            nonlocal confirm_flag, thread_num
            confirm_flag = True
            thread_num = thread_var.get()
            thread_win.destroy()
        ttk.Button(thread_win, text="开始下载", command=confirm).pack(pady=5)
        root.wait_window(thread_win)
        if not confirm_flag:
            return

    # ------------------- 主进度窗口 -------------------
    progress_window = tk.Toplevel(root)
    progress_window.title(f"多线程下载（{thread_num}线程）")
    progress_window.geometry("1000x500+200+200")
    progress_window.resizable(True, True)

    # 标题
    tk.Label(progress_window, text=f"下载中（{thread_num}线程）", font=("微软雅黑", 14, "bold")).pack(pady=8)

    # 总进度条
    progress = ttk.Progressbar(progress_window, orient="horizontal", length=800, mode="determinate")
    progress.pack(pady=5, padx=10, fill="x")

    # 信息行
    info_frame = tk.Frame(progress_window)
    info_frame.pack(pady=5)
    percent_label = tk.Label(info_frame, text="0%", font=("微软雅黑", 11))
    percent_label.grid(row=0, column=0, padx=20)
    speed_label = tk.Label(info_frame, text="速度：0.00 MB/s", font=("微软雅黑", 11))
    speed_label.grid(row=0, column=1, padx=20)
    remain_label = tk.Label(info_frame, text="剩余：--", font=("微软雅黑", 11))
    remain_label.grid(row=0, column=2, padx=20)

    # ------------------- 线程进度滚动区域 -------------------
    thread_frame_container = tk.Frame(progress_window, height=300)
    thread_frame_container.pack(fill="both", expand=True, pady=10, padx=10)

    canvas = tk.Canvas(thread_frame_container, bg="#f0f0f0")
    scrollbar = ttk.Scrollbar(thread_frame_container, orient="vertical", command=canvas.yview)
    scrollable_frame = tk.Frame(canvas, bg="#f0f0f0")

    scrollable_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )

    canvas_window = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    def resize_canvas(event):
        canvas.itemconfig(canvas_window, width=event.width)
    canvas.bind("<Configure>", resize_canvas)

    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    thread_bars = []
    thread_labels = []
    for i in range(thread_num):
        frame = tk.Frame(scrollable_frame, bg="#f0f0f0")
        frame.pack(fill="x", pady=2)
        tk.Label(frame, text=f"线程{i+1}", font=("微软雅黑", 10), bg="#f0f0f0", width=8).pack(side="left")
        bar = ttk.Progressbar(frame, mode="determinate")
        bar.pack(side="left", fill="x", expand=True, padx=5)
        label = tk.Label(frame, text="0%", font=("微软雅黑", 10), bg="#f0f0f0", width=8)
        label.pack(side="left")
        thread_bars.append(bar)
        thread_labels.append(label)

    # ------------------- 控制按钮（居中） -------------------
    btn_frame = tk.Frame(progress_window)
    btn_frame.pack(pady=10, side="bottom", fill="x")

    btn_inner_frame = tk.Frame(btn_frame)
    btn_inner_frame.pack()

    pause_btn = ttk.Button(btn_inner_frame, text="暂停")
    pause_btn.pack(side="left", padx=10, pady=5)
    stop_btn = ttk.Button(btn_inner_frame, text="停止")
    stop_btn.pack(side="left", padx=10, pady=5)

    # ------------------- 控制事件 -------------------
    pause_event = threading.Event()
    pause_event.set()

    stop_event = threading.Event()

    user_stop = False
    def pause_download():
        if pause_event.is_set():
            pause_event.clear()
            pause_btn.config(text="继续")
        else:
            pause_event.set()
            pause_btn.config(text="暂停")
    pause_btn.config(command=pause_download)

    def stop_download():
        nonlocal user_stop

        user_stop = True

        stop_event.set()

        try:
            progress_window.destroy()
        except:
            pass
    stop_btn.config(command=stop_download)

    # ------------------- 下载线程 -------------------
    thread_progress = [0]*thread_num
    thread_total = [0]*thread_num

    def download_part(index, temp_path, url, start, end):
        meta_file = temp_path + ".meta"
        downloaded = 0
        if os.path.exists(temp_path):
            downloaded = os.path.getsize(temp_path)
        elif os.path.exists(meta_file):
            try:
                meta = json.load(open(meta_file,"r"))
                downloaded = meta.get("downloaded",0)
            except: pass
        thread_progress[index] = downloaded
        current_start = start + downloaded
        if current_start > end: return

        headers = {**HEADERS, "Range": f"bytes={current_start}-{end}"}
        try:
            resp = requests.get(url, headers=headers, stream=True, timeout=20)
            if resp.status_code not in (200,206):
                raise Exception(f"线程{index+1} HTTP {resp.status_code}")
            with open(temp_path,"ab") as f:
                for chunk in resp.iter_content(1024*512):
                    if stop_event.is_set():
                        # 停止前保存当前进度
                        json.dump(
                            {
                                "start": start,
                                "end": end,
                                "downloaded": thread_progress[index]
                            },
                            open(meta_file, "w")
                        )

                        return
                    while not pause_event.is_set(): time.sleep(0.2)
                    if chunk:
                        thread_progress[index] = min(thread_progress[index] + len(chunk), end-start+1)
                        f.write(chunk)
                        json.dump({"start":start,"end":end,"downloaded":thread_progress[index]}, open(meta_file,"w"))
        except Exception as e:
            print(f"线程{index+1}异常: {e}")

    # ------------------- 主下载函数 -------------------
    def run():
        nonlocal thread_progress, thread_total, total_size
        last_total = 0
        last_time = time.time()
        futures = []
        try:
            if not resume_task:
                res = requests.head(video_url, headers=HEADERS, timeout=10)
                total_size = int(res.headers.get("content-length",0))
                if total_size<=0:
                    res = requests.get(video_url, headers=HEADERS, stream=True, timeout=10)
                    total_size = int(res.headers.get("content-length",0))
                if total_size<=0: raise Exception("无法获取视频大小")

            part_size = total_size // thread_num
            parts=[]
            for i in range(thread_num):
                start = i*part_size
                end = start + part_size -1 if i!=thread_num-1 else total_size-1
                parts.append((start,end))
                thread_total[i]=end-start+1

            # 保存任务信息
            json.dump({"thread_num":thread_num,"total_size":total_size}, open(task_file,"w"))

            temp_files = [os.path.join(temp_dir,f"part{i}") for i in range(thread_num)]
            with ThreadPoolExecutor(max_workers=thread_num) as executor:
                futures = [executor.submit(download_part,i,temp_files[i],video_url,s,e)
                           for i,(s,e) in enumerate(parts)]

                while any(f.running() for f in futures) or not all(f.done() for f in futures):
                    if not progress_window.winfo_exists():
                        stop_event.set()

                        # 保留任务用于恢复
                        return

                    # 每线程进度
                    for i in range(thread_num):
                        if thread_total[i] == 0:
                            continue
                        p = thread_progress[i] * 100 / thread_total[i]
                        p = min(p, 100)
                        thread_bars[i]["value"] = p
                        thread_labels[i].config(text=f"{p:.1f}%")

                    # 总进度
                    current_total = sum(thread_progress)
                    now = time.time()
                    if (now - last_time) > 0.1:
                        speed = (current_total - last_total) / (now - last_time)
                        last_total = current_total
                        last_time = now
                    else:
                        speed = 0

                    remain_size = total_size - current_total
                    remain_str = f"{remain_size/1024/1024:.2f} MB" if remain_size>0 else "完成"
                    percent = min(100, int(current_total * 100 / total_size)) if total_size > 0 else 0

                    progress["value"] = percent
                    percent_label.config(text=f"{percent}%")
                    speed_label.config(text=f"速度：{speed/1024/1024:.2f} MB/s")
                    remain_label.config(text=f"剩余：{remain_str}")
                    progress_window.update()
                    time.sleep(0.2)

            # 等待所有线程真正结束
            for f in futures:
                try:
                    f.result(timeout=10)
                except Exception as e:
                    print(f"线程异常：{e}")

            # 等待文件句柄释放
            time.sleep(1)

            # 合并文件，增加重试机制
            max_retry = 3
            retry_count = 0
            while retry_count < max_retry:
                try:
                    with open(save_path,"wb") as outfile:
                        for temp in temp_files:
                            if os.path.exists(temp):
                                with open(temp,"rb") as f:
                                    outfile.write(f.read())
                    break
                except PermissionError:
                    retry_count +=1
                    print(f"文件被占用，重试合并（{retry_count}/{max_retry}）")
                    time.sleep(1)
            else:
                raise Exception("合并文件失败：多次尝试仍被占用")

            # 只有真正下载完成才删除临时文件
            if not user_stop:
                if os.path.exists(temp_dir):
                    try:
                        shutil.rmtree(temp_dir)
                    except Exception as e:
                        print(f"删除临时目录失败: {e}")

            progress_window.destroy()
            messagebox.showinfo("下载完成", f"✅ 视频已保存：\n{save_path}")

        except Exception as e:
            # 异常时也清理临时目录
            if futures:
                for f in futures:
                    if not f.done():
                        f.cancel()
            # 用户主动停止时保留任务
            if not user_stop:
                if os.path.exists(temp_dir):
                    try:
                        shutil.rmtree(temp_dir)
                    except:
                        pass
            if progress_window.winfo_exists():
                progress_window.destroy()
            messagebox.showerror("下载失败", str(e))

    threading.Thread(target=run, daemon=True).start()
# ====================== 工具函数 ======================
def copy_to_clipboard(text, root):
    root.clipboard_clear()
    root.clipboard_append(text)
    root.update()
    tip = Toplevel(root)
    tip.title("提示")
    tip.geometry("220x80")
    tip.resizable(0, 0)
    tip.attributes("-topmost", True)
    tk.Label(tip, text="✅ 已复制到剪贴板！", font=("微软雅黑", 11)).pack(expand=True)
    tip.after(2000, tip.destroy)

def show_cover(image_url):
    try:
        response = requests.get(image_url, timeout=10)
        img_data = BytesIO(response.content)
        img = Image.open(img_data)
        img.thumbnail((600, 600))
        top = Toplevel()
        top.title("视频封面预览")
        top.resizable(False, False)
        img_tk = ImageTk.PhotoImage(img)
        label = tk.Label(top, image=img_tk)
        label.image = img_tk
        label.pack(padx=10, pady=10)
    except Exception as e:
        messagebox.showerror("预览失败", f"无法加载视频封面：{str(e)}")