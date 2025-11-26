# coding: utf-8
import os
import re
import time
import threading
import requests
from bs4 import BeautifulSoup as bs
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

class WeChatArticleDownloader:
    def __init__(self):
        # 创建下载目录
        self.download_dir = 'downloads'
        self.img_dir = os.path.join(self.download_dir, 'img')
        
        if not os.path.exists(self.download_dir):
            os.makedirs(self.download_dir)
        if not os.path.exists(self.img_dir):
            os.makedirs(self.img_dir)
    
    def download_article(self, url, callback=None):
        try:
            # 获取文章内容
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'zh-CN,zh;q=0.8,en-US;q=0.5,en;q=0.3',
                'Connection': 'keep-alive'
            }
            
            if callback:
                callback("正在获取文章内容...")
            
            # 增加超时时间以处理大型页面
            response = requests.get(url, headers=headers, timeout=60)
            response.encoding = 'utf-8'
            html = response.text
            
            # 提取文章标题
            title = self._extract_title(html)
            safe_title = self._sanitize_filename(title)
            
            if callback:
                callback(f"已提取文章标题: {title}")
            
            # 处理图片
            if callback:
                callback("开始下载图片...")
            
            html_with_local_images = self._process_images(html, callback)
            
            # 保存HTML文件
            html_path = os.path.join(self.download_dir, safe_title + '.html')
            with open(html_path, 'w', encoding='utf-8') as f:
                f.write(html_with_local_images)
            
            result = {
                'success': True,
                'message': '文章下载成功!',
                'html_path': html_path,
                'img_dir': self.img_dir,
                'title': title
            }
            
            if callback:
                callback(f"下载完成! HTML文件已保存至: {html_path}")
            
            return result
            
        except Exception as e:
            error_msg = str(e)
            if callback:
                callback(f"下载失败: {error_msg}")
            
            return {
                'success': False,
                'message': f'下载失败: {error_msg}'
            }
    
    def _extract_title(self, html):
        """提取文章标题"""
        try:
            soup = bs(html, 'lxml')
            
            # 尝试从meta标签获取
            meta_title = soup.find('meta', property='og:title')
            if meta_title and meta_title.get('content'):
                return meta_title['content'].strip()
            
            # 尝试从h1标签获取
            h1 = soup.find('h1')
            if h1:
                return h1.get_text().strip()
            
            # 尝试从h2标签获取
            h2 = soup.find('h2', class_='rich_media_title')
            if h2:
                return h2.get_text().strip()
            
            # 默认标题
            return '微信文章_' + str(int(time.time()))
        except:
            return '微信文章_' + str(int(time.time()))
    
    def _sanitize_filename(self, filename):
        """清理文件名中的非法字符"""
        illegal_chars = '<>:"/\\|?*'
        for char in illegal_chars:
            filename = filename.replace(char, '_')
        return filename[:100]  # 限制文件名长度
    
    def _process_images(self, html, callback=None):
        """下载图片并替换HTML中的图片链接"""
        soup = bs(html, 'lxml')
        img_tags = soup.find_all('img')
        total_imgs = len(img_tags)
        downloaded_count = 0
        
        for i, img in enumerate(img_tags):
            # 获取图片URL
            img_url = None
            if 'data-src' in img.attrs:
                img_url = img['data-src']
            elif 'src' in img.attrs:
                img_url = img['src']
            
            if img_url and ('mmbiz.qpic.cn' in img_url or 'wx_fmt=' in img_url):
                # 确保URL完整并将http转换为https
                if img_url.startswith('//'):
                    img_url = 'https:' + img_url
                elif img_url.startswith('http:'):
                    # 转换http为https以提高兼容性
                    img_url = img_url.replace('http:', 'https:')
                elif not img_url.startswith('http'):
                    img_url = 'https://' + img_url
                
                # 下载图片
                img_path = self._download_single_image(img_url, i)
                if img_path:
                    # 获取原始图片的尺寸信息（如果有）
                    width = img.get('width', '')
                    height = img.get('height', '')
                    
                    # 清除所有属性并设置基本属性
                    img.attrs.clear()
                    
                    # 简化图片标签，只保留src属性
                    img_filename = os.path.basename(img_path)
                    # 清除所有属性后只设置src属性
                    img.attrs.clear()
                    img['src'] = f'img/{img_filename}'
                    
                    downloaded_count += 1
                    if callback:
                        callback(f"正在下载图片 ({downloaded_count}/{total_imgs})")
        
        if callback:
            callback(f"图片下载完成，共下载 {downloaded_count} 张图片")
        
        return str(soup)
    
    def _download_single_image(self, img_url, index):
        """下载单个图片，避免文件名冲突，并增加错误处理"""
        try:
            # 生成文件名（包含时间戳和索引确保唯一性）
            timestamp = int(time.time() * 1000)
            img_ext = 'jpg'  # 默认扩展名
            
            # 更健壮的扩展名提取逻辑
            if '.' in img_url:
                # 尝试从URL中提取扩展名
                parts = img_url.split('.')[-1].split('?')[0]
                # 提取可能的扩展名（最多取5个字符）
                ext_match = re.search(r'^([a-zA-Z0-9]{1,5})', parts)
                if ext_match:
                    ext = ext_match.group(1).lower()
                    if ext in ['jpg', 'jpeg', 'png', 'gif', 'webp']:
                        img_ext = ext
                    else:
                        img_ext = 'jpg'
                else:
                    img_ext = 'jpg'
            
            # 创建基础文件名
            base_filename = f"img_{timestamp}_{index}.{img_ext}"
            img_path = os.path.join(self.img_dir, base_filename)
            
            # 检查文件是否存在，如果存在则添加计数器避免覆盖
            counter = 1
            while os.path.exists(img_path):
                img_path = os.path.join(self.img_dir, f"img_{timestamp}_{index}_{counter}.{img_ext}")
                counter += 1
            
            # 下载图片，增加超时时间和重试机制
            max_retries = 3
            retry_count = 0
            success = False
            
            while retry_count < max_retries and not success:
                try:
                    # 使用更完整的请求头
                    headers = {
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                        'Accept': 'image/webp,image/apng,image/*,*/*;q=0.8',
                        'Connection': 'keep-alive'
                    }
                    
                    response = requests.get(img_url, headers=headers, timeout=30)
                    response.raise_for_status()  # 检查HTTP错误
                    
                    # 确保目录存在
                    os.makedirs(os.path.dirname(img_path), exist_ok=True)
                    
                    with open(img_path, 'wb') as f:
                        f.write(response.content)
                    
                    success = True
                except Exception as e:
                    retry_count += 1
                    if retry_count >= max_retries:
                        print(f"下载图片失败(尝试{max_retries}次): {str(e)}")
                        print(f"图片URL: {img_url}")
                        return None
                    print(f"重试下载图片 ({retry_count}/{max_retries})...")
                    time.sleep(1)  # 等待一秒后重试
            
            return img_path
        except Exception as e:
            print(f"下载图片失败: {str(e)}")
            print(f"图片URL: {img_url}")
            return None

class WeChatArticleDownloaderGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("微信公众号文章下载器")
        self.root.geometry("900x650")  # 窗口扩大为原来的1.5倍（600×1.5=900，430×1.5≈650）
        self.root.resizable(True, True)
        
        # 设置窗口居中显示
        self._center_window()
        
        # 设置中文字体支持
        self._setup_ui()
        
        # 下载器实例
        self.downloader = WeChatArticleDownloader()
        
        # 默认URL
        self.url_entry.insert("1.0", "https://mp.weixin.qq.com/s/Btkf3iMzrdg8eA-bdqqyrg")
        
    def _center_window(self):
        # 计算窗口居中位置
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")
    
    def _setup_ui(self):
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # URL输入区域
        url_frame = ttk.LabelFrame(main_frame, text="文章URL（每行一个）", padding="10")
        url_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 使用Text控件替代Entry，支持多行URL输入
        self.url_entry = tk.Text(url_frame, width=60, height=5, wrap=tk.WORD)
        self.url_entry.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        # 为Text控件添加滚动条
        url_scrollbar = ttk.Scrollbar(url_frame, command=self.url_entry.yview)
        url_scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=5)
        self.url_entry.config(yscrollcommand=url_scrollbar.set)
        
        paste_button = ttk.Button(url_frame, text="粘贴", command=self._paste_from_clipboard)
        paste_button.pack(side=tk.BOTTOM, pady=5)
        
        # 下载按钮
        self.download_button = ttk.Button(main_frame, text="开始下载", command=self._start_download)
        self.download_button.pack(pady=10)
        
        # 状态栏和进度条
        status_frame = ttk.Frame(main_frame)
        status_frame.pack(fill=tk.X, pady=5)
        
        self.status_var = tk.StringVar()
        self.status_var.set("就绪")
        status_label = ttk.Label(status_frame, textvariable=self.status_var)
        status_label.pack(side=tk.LEFT, padx=5)
        
        # 进度条
        self.progress_bar = ttk.Progressbar(status_frame, mode='indeterminate')
        self.progress_bar.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=5)
        
        # 日志文本框
        log_frame = ttk.LabelFrame(main_frame, text="下载日志", padding="10")
        log_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        self.log_text = tk.Text(log_frame, height=10, wrap=tk.WORD)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(log_frame, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.log_text.config(yscrollcommand=scrollbar.set)
        
        # 底部信息
        footer_frame = ttk.Frame(main_frame)
        footer_frame.pack(fill=tk.X, pady=5)
        
        info_label = ttk.Label(footer_frame, text="下载的文章将保存在 downloads 文件夹中")
        info_label.pack(side=tk.LEFT, padx=5)
        
        # 版权信息
        copyright_frame = ttk.Frame(main_frame)
        copyright_frame.pack(fill=tk.X, pady=2)
        
        copyright_label = ttk.Label(copyright_frame, text="版权所有 © 速光网络软件开发 suguang.cc 抖音号：dubaishun12", 
                                   font=('SimHei', 9))
        copyright_label.pack(anchor=tk.CENTER)
        
        # 添加右键菜单支持
        self._setup_context_menu()
    
    def _setup_context_menu(self):
        # 创建右键菜单
        self.context_menu = tk.Menu(self.root, tearoff=0)
        self.context_menu.add_command(label="复制", command=lambda: self.root.event_generate("<Control-c>"))
        self.context_menu.add_command(label="粘贴", command=self._paste_from_clipboard)
        self.context_menu.add_command(label="全选", command=lambda: self.root.event_generate("<Control-a>"))
        
        # 绑定右键菜单到URL输入框
        self.url_entry.bind("<Button-3>", self._show_context_menu)
        self.log_text.bind("<Button-3>", self._show_context_menu)
    
    def _show_context_menu(self, event):
        # 显示右键菜单
        self.context_menu.post(event.x_root, event.y_root)
    
    def _paste_from_clipboard(self):
        # 从剪贴板粘贴
        try:
            clipboard_text = self.root.clipboard_get()
            self.url_entry.delete(1.0, tk.END)
            self.url_entry.insert(tk.END, clipboard_text)
        except Exception as e:
            messagebox.showerror("粘贴失败", f"无法从剪贴板获取内容: {str(e)}")
    
    def _update_status(self, message):
        # 更新状态文本和日志
        self.status_var.set(message)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
    
    def _start_download(self):
        # 开始下载文章（支持多行URL）
        urls_text = self.url_entry.get(1.0, tk.END)
        urls = [url.strip() for url in urls_text.split('\n') if url.strip()]
        
        if not urls:
            messagebox.showwarning("警告", "请输入微信文章URL")
            return
        
        # 验证所有URL
        invalid_urls = [url for url in urls if not url.startswith("https://mp.weixin.qq.com/")]
        if invalid_urls:
            messagebox.showwarning("警告", f"以下URL无效：\n{chr(10).join(invalid_urls)}")
            return
        
        # 禁用下载按钮
        self.download_button.config(state=tk.DISABLED)
        self.progress_bar.start()
        
        # 在新线程中执行下载，避免界面卡死
        def download_thread():
            success_count = 0
            fail_count = 0
            fail_messages = []
            
            # 逐一下载每个URL
            for i, url in enumerate(urls, 1):
                self.root.after(0, lambda msg=f"开始下载第{i}/{len(urls)}个文章...": self._update_status(msg))
                
                # 执行下载
                result = self.downloader.download_article(url, callback=self._update_status)
                
                # 统计结果
                if result['success']:
                    success_count += 1
                    self.root.after(0, lambda title=result['title']: self._update_status(f"✓ 成功下载: {title}"))
                else:
                    fail_count += 1
                    fail_messages.append(f"{url}: {result['message']}")
                    self.root.after(0, lambda msg=result['message']: self._update_status(f"✗ 下载失败: {msg}"))
                
                # 如果不是最后一个URL，添加一个短暂延迟
                if i < len(urls):
                    time.sleep(1)
            
            # 恢复界面状态
            self.root.after(0, lambda: self.progress_bar.stop())
            self.root.after(0, lambda: self.download_button.config(state=tk.NORMAL))
            
            # 显示整体下载结果
            result_message = f"批量下载完成\n成功: {success_count}\n失败: {fail_count}"
            if fail_messages:
                result_message += f"\n\n失败详情:\n{chr(10).join(fail_messages)}"
            
            if fail_count == 0:
                self.root.after(0, lambda: messagebox.showinfo("下载完成", result_message))
            elif success_count == 0:
                self.root.after(0, lambda: messagebox.showerror("下载失败", result_message))
            else:
                self.root.after(0, lambda: messagebox.showwarning("部分下载", result_message))
        
        # 启动下载线程
        threading.Thread(target=download_thread, daemon=True).start()

def main():
    # 创建Tkinter应用
    root = tk.Tk()
    
    # 创建下载器GUI
    app = WeChatArticleDownloaderGUI(root)
    
    # 启动主循环
    root.mainloop()

if __name__ == '__main__':
    main()