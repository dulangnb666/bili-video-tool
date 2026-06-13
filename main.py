import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
from io import BytesIO
import base64
import threading
import icon

from bilibili_tools import (
    getbilibili,
    get_bilibili_hot,
    bilibili_search,
    play_video,
    download_video,
    copy_to_clipboard,
    show_cover
)

# 全局变量
hot_page = 1
hot_ps = 10
loading_hot = False
next_page_btn = None
search_page = 1
search_keyword = ""
loading_search = False
search_next_btn = None
search_index = 1

# ====================== UI 滚动/渲染 ======================
def mouse_scroll(event):
    if event.delta:
        canvas.yview_scroll(-int(event.delta / 120), "units")
    elif event.num == 4:
        canvas.yview_scroll(-3, "units")
    elif event.num == 5:
        canvas.yview_scroll(3, "units")

def update_scroll(event=None):
    result_frame.update_idletasks()
    canvas.config(scrollregion=canvas.bbox("all"))

def render_hot_videos(video_list):
    global next_page_btn, hot_page
    if next_page_btn:
        next_page_btn.destroy()
        next_page_btn = None

    for video in video_list:
        video_title = video.get("标题", "视频")
        for k, v in video.items():
            line_frame = tk.Frame(result_frame, bg="#f0f4f8")
            line_frame.pack(fill=tk.X, pady=2, padx=5)
            show_text = f"🔥 {k}：{v}" if k == "排名" else f"   {k}：{v}"
            text_label = tk.Label(line_frame, text=show_text, font=("微软雅黑", 10), bg="#f0f4f8", wraplength=550, justify="left")
            text_label.pack(side=tk.LEFT, anchor="w")

            copy_btn = tk.Button(line_frame, text="复制", command=lambda text=v: copy_to_clipboard(text, root),
                                 font=("微软雅黑", 8), bg="#4CAF50", fg="white", relief=tk.FLAT)
            copy_btn.pack(side=tk.RIGHT, padx=3)

            if k == "视频封面":
                preview_btn = tk.Button(line_frame, text="预览封面", command=lambda url=v: show_cover(url),
                                        font=("微软雅黑", 8), bg="#2196F3", fg="white", relief=tk.FLAT)
                preview_btn.pack(side=tk.RIGHT, padx=3)

            if k == "视频链接":
                download_btn = tk.Button(line_frame, text="下载",
                                         command=lambda url=v, t=video_title: download_video(url, t, root),
                                         font=("微软雅黑", 8), bg="#9C27B0", fg="white", relief=tk.FLAT)
                download_btn.pack(side=tk.RIGHT, padx=3)

                play_btn = tk.Button(line_frame, text="播放", font=("微软雅黑", 8), bg="#FF5722", fg="white", relief=tk.FLAT)
                play_btn.config(command=lambda url=v, btn=play_btn: play_video(url, btn))
                play_btn.pack(side=tk.RIGHT, padx=3)

    current_top = (hot_page - 1) * hot_ps
    if current_top < 100:
        next_page_btn = tk.Button(result_frame, text="下一页", command=search_hot, font=("微软雅黑", 11, "bold"),
                                 bg="#38b2ac", fg="white", relief=tk.FLAT, padx=30, pady=8)
        next_page_btn.pack(pady=20)
    update_scroll()

# ====================== 按钮事件 ======================
def search_video(reset=False):

    global search_page
    global search_keyword
    global loading_search
    global search_next_btn
    global search_index

    if loading_search:
        return

    loading_search = True

    text = entry_url.get().strip()

    if not text:
        messagebox.showwarning("提示", "请输入视频链接或关键词！")
        loading_search = False
        return

    # ⭐关键词变化自动重置（防止“叠加搜索”核心修复）
    if text != search_keyword:
        reset = True

    # ======================
    # 重置搜索
    # ======================
    if reset:

        search_page = 1
        search_keyword = text
        search_index = 1

        # 清空旧UI
        for widget in result_frame.winfo_children():
            widget.destroy()

        # 清理下一页按钮
        if search_next_btn:
            search_next_btn.destroy()
            search_next_btn = None

    btn.config(
        text="查询中...",
        state=tk.DISABLED
    )

    def render_result(video_data):

        video_title = video_data.get("标题") or video_data.get("视频标题", "视频")

        for k, v in video_data.items():

            line_frame = tk.Frame(result_frame, bg="#f0f4f8")
            line_frame.pack(fill=tk.X, pady=3, padx=5)

            text_label = tk.Label(
                line_frame,
                text=f"✅ {k}：{v}",
                font=("微软雅黑", 10),
                bg="#f0f4f8",
                wraplength=550,
                justify="left"
            )
            text_label.pack(side=tk.LEFT, anchor="w")

            copy_btn = tk.Button(
                line_frame,
                text="复制",
                command=lambda text=v: copy_to_clipboard(text, root),
                font=("微软雅黑", 9),
                bg="#4CAF50",
                fg="white",
                relief=tk.FLAT
            )
            copy_btn.pack(side=tk.RIGHT, padx=5)

            if k == "视频封面":
                preview_btn = tk.Button(
                    line_frame,
                    text="预览封面",
                    command=lambda url=v: show_cover(url),
                    font=("微软雅黑", 9),
                    bg="#2196F3",
                    fg="white",
                    relief=tk.FLAT
                )
                preview_btn.pack(side=tk.RIGHT, padx=5)

            if k == "视频链接":
                download_btn = tk.Button(
                    line_frame,
                    text="下载",
                    command=lambda url=v, t=video_title: download_video(url, t, root),
                    font=("微软雅黑", 9),
                    bg="#9C27B0",
                    fg="white",
                    relief=tk.FLAT
                )
                download_btn.pack(side=tk.RIGHT, padx=5)

                play_btn = tk.Button(
                    line_frame,
                    text="播放",
                    font=("微软雅黑", 9),
                    bg="#FF5722",
                    fg="white",
                    relief=tk.FLAT
                )
                play_btn.config(
                    command=lambda url=v, btn=play_btn: play_video(url, btn)
                )
                play_btn.pack(side=tk.RIGHT, padx=5)

    def run():

        global search_page
        global loading_search
        global search_next_btn
        global search_index

        try:

            current_keyword = search_keyword  # ⭐防止旧线程污染新搜索

            # ======================
            # 视频链接解析模式
            # ======================
            if "bilibili.com/video/" in text:

                result = getbilibili(text)

                if isinstance(result, dict):
                    render_result(result)
                else:
                    messagebox.showerror("失败", result)

            # ======================
            # 关键词搜索模式
            # ======================
            else:

                result = bilibili_search(search_keyword, search_page)

                if isinstance(result, list):

                    if not result:
                        messagebox.showinfo("提示", "没有更多视频了")
                        return

                    # 删除旧下一页按钮
                    if search_next_btn:
                        search_next_btn.destroy()
                        search_next_btn = None

                    # ⭐防止旧请求回写UI（关键修复点）
                    if text != current_keyword:
                        return

                    for video in result:

                        top_label = tk.Label(
                            result_frame,
                            text=f"========== 搜索结果 {search_index} ==========",
                            font=("微软雅黑", 11, "bold"),
                            bg="#f0f4f8",
                            fg="#e91e63",
                            anchor="center",
                            justify="center"
                        )
                        top_label.pack(fill=tk.X, pady=8)

                        render_result(video)
                        search_index += 1

                    # 下一页按钮
                    search_next_btn = tk.Button(
                        result_frame,
                        text="下一页",
                        command=search_video,
                        font=("微软雅黑", 11, "bold"),
                        bg="#38b2ac",
                        fg="white",
                        relief=tk.FLAT,
                        padx=30,
                        pady=8
                    )
                    search_next_btn.pack(pady=20)

                    search_page += 1

                else:
                    messagebox.showerror("失败", result)

            update_scroll()

        finally:
            loading_search = False
            btn.config(text="立即查询", state=tk.NORMAL)

    threading.Thread(target=run, daemon=True).start()
def search_hot(reset=False):
    global hot_page, loading_hot, next_page_btn
    if loading_hot:
        return
    loading_hot = True
    if reset:
        hot_page = 1
        for widget in result_frame.winfo_children():
            widget.destroy()
        if next_page_btn:
            next_page_btn.destroy()
            next_page_btn = None

    btn_hot.config(text="加载中...", state=tk.DISABLED)

    def run():
        global hot_page, loading_hot
        try:
            result = get_bilibili_hot(page=hot_page, ps=hot_ps)
            if isinstance(result, list):
                if not result:
                    if next_page_btn:
                        next_page_btn.destroy()
                    messagebox.showinfo("提示", "已经没有更多热门视频了")
                    return
                render_hot_videos(result)
                hot_page += 1
            else:
                messagebox.showerror("失败", result)
        finally:
            loading_hot = False
            btn_hot.config(text="查看热门视频", state=tk.NORMAL)

    threading.Thread(target=run, daemon=True).start()

# ====================== 主窗口 ======================
root = tk.Tk()
# 设置图标
icon_data = base64.b64decode(icon.icon_base64)
icon_img = Image.open(BytesIO(icon_data))
root.iconphoto(True, ImageTk.PhotoImage(icon_img))

root.title("B站视频数据采集器")
root.geometry("750x700")
root.resizable(False, False)
root.config(bg="#f0f4f8")

# 标题
title = tk.Label(root, text="📺 B站视频数据采集器", font=("微软雅黑", 20, "bold"), bg="#f0f4f8", fg="#2d3748")
title.pack(pady=20)

# 输入框
frame = tk.Frame(root, bg="#f0f4f8")
frame.pack(pady=5)
tk.Label(frame, text="视频链接/关键词：", font=("微软雅黑", 12), bg="#f0f4f8").grid(row=0, column=0)
entry_url = ttk.Entry(frame, font=("微软雅黑", 11), width=50)
entry_url.bind("<Return>", lambda event: search_video(True))
entry_url.grid(row=0, column=1, padx=10, ipady=4)

# 按钮
btn_frame = tk.Frame(root, bg="#f0f4f8")
btn_frame.pack(pady=10)
btn = tk.Button(btn_frame, text="立即查询", command=lambda: search_video(True), font=("微软雅黑", 11, "bold"),
               bg="#4299e1", fg="white", relief=tk.FLAT, padx=20, pady=6)
btn.grid(row=0, column=0, padx=10)

btn_hot = tk.Button(btn_frame, text="查看热门视频", command=lambda: search_hot(True), font=("微软雅黑", 11, "bold"),
                    bg="#f56565", fg="white", relief=tk.FLAT, padx=20, pady=6)
btn_hot.grid(row=0, column=1, padx=10)

# 结果区域
tk.Label(root, text="查询结果", font=("微软雅黑", 13), bg="#f0f4f8").pack()
result_container = tk.Frame(root, bg="#f0f4f8")
result_container.pack(pady=10, padx=20, fill=tk.BOTH, expand=True)

canvas = tk.Canvas(result_container, bg="#f0f4f8", highlightthickness=1, highlightbackground="#ccc")
scrollbar = ttk.Scrollbar(result_container, orient=tk.VERTICAL, command=canvas.yview)
canvas.configure(yscrollcommand=scrollbar.set)
scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

result_frame = tk.Frame(canvas, bg="#f0f4f8")
win_id = canvas.create_window((0, 0), window=result_frame, anchor="nw")

# 滚动绑定
canvas.bind_all("<MouseWheel>", mouse_scroll)
canvas.bind_all("<Button-4>", mouse_scroll)
canvas.bind_all("<Button-5>", mouse_scroll)
result_frame.bind("<Configure>", update_scroll)
canvas.bind("<Configure>", lambda e: canvas.itemconfig(win_id, width=canvas.winfo_width()))

root.mainloop()