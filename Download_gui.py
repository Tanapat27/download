import os
import sys
import subprocess
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from urllib.request import urlopen
import json

def install_if_missing(package):
    try:
        __import__(package)
    except ImportError:
        print(f"Installing {package}...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])

# Install yt-dlp if missing
install_if_missing('yt-dlp')
import yt_dlp

class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title('YouTube Downloader')
        self.root.geometry('900x700')
        self.root.resizable(True, True)  # Allow window resizing
        
        style = ttk.Style()
        style.theme_use('clam')  # modern look

        # Main frame
        main = ttk.Frame(self.root, padding="10")
        main.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        
        # URL input
        ttk.Label(main, text='YouTube URL หรือรายการ URL (แต่ละบรรทัด):', font=('Helvetica', 10)).grid(column=0, row=0, sticky=tk.W)
        self.url_text = tk.Text(main, height=3, width=80)
        self.url_text.grid(column=0, row=1, columnspan=3, sticky=(tk.W, tk.E), padx=5)
        self.url_text.focus_set()  # Set focus to URL input when program starts
        
        # Buttons frame
        btn_frame = ttk.Frame(main)
        btn_frame.grid(column=0, row=2, columnspan=3, pady=10)
        
        ttk.Button(btn_frame, text='โหลดจากไฟล์', command=self.load_file).grid(column=0, row=0, padx=5)
        ttk.Button(btn_frame, text='ล้าง', command=lambda: self.url_text.delete(1.0, tk.END)).grid(column=1, row=0, padx=5)
        
        # Output directory
        ttk.Label(main, text='โฟลเดอร์เก็บไฟล์:', font=('Helvetica', 10)).grid(column=0, row=3, sticky=tk.W, pady=(10,0))
        self.outdir = tk.StringVar(value=os.path.join(os.getcwd(), 'downloads'))
        outdir_frame = ttk.Frame(main)
        outdir_frame.grid(column=0, row=4, columnspan=3, sticky=(tk.W, tk.E))
        ttk.Entry(outdir_frame, textvariable=self.outdir).grid(column=0, row=0, sticky=(tk.W, tk.E))
        ttk.Button(outdir_frame, text='เลือก...', command=self.browse_outdir).grid(column=1, row=0, padx=5)
        outdir_frame.columnconfigure(0, weight=1)
        
        # Format options
        fmt_frame = ttk.LabelFrame(main, text='ตัวเลือก', padding=10)
        fmt_frame.grid(column=0, row=5, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        
        self.format_var = tk.StringVar(value='mp4')
        ttk.Radiobutton(fmt_frame, text='MP4 (วิดีโอ)', variable=self.format_var, value='mp4').grid(column=0, row=0, padx=10)
        ttk.Radiobutton(fmt_frame, text='MP3 (เสียง)', variable=self.format_var, value='mp3').grid(column=1, row=0, padx=10)
        
        quality_frame = ttk.Frame(fmt_frame)
        quality_frame.grid(column=2, row=0, padx=10)
        ttk.Label(quality_frame, text='คุณภาพเสียง:').grid(column=0, row=0, padx=(0,5))
        self.quality_var = tk.StringVar(value='192')
        ttk.Entry(quality_frame, textvariable=self.quality_var, width=5).grid(column=1, row=0)
        ttk.Label(quality_frame, text='kbps').grid(column=2, row=0, padx=(2,0))

        # Action buttons
        action_frame = ttk.Frame(main)
        action_frame.grid(column=0, row=6, columnspan=3, pady=10)
        
        self.start_btn = ttk.Button(action_frame, text='เริ่มดาวน์โหลด', command=self.start_download)
        self.start_btn.grid(column=0, row=0, padx=5)
        
        self.stop_btn = ttk.Button(action_frame, text='หยุด', command=self.stop_download, state='disabled')
        self.stop_btn.grid(column=1, row=0, padx=5)
        
        # Progress
        ttk.Label(main, text='สถานะ:', font=('Helvetica', 10)).grid(column=0, row=7, sticky=tk.W)
        self.progress = ttk.Progressbar(main, length=300, mode='determinate')
        self.progress.grid(column=0, row=8, columnspan=3, sticky=(tk.W, tk.E), pady=(0,10))
        
        # Status text with scrollbar
        self.status_text = tk.Text(main, height=10, width=70)
        scroll = ttk.Scrollbar(main, orient=tk.VERTICAL, command=self.status_text.yview)
        self.status_text.configure(yscrollcommand=scroll.set)
        self.status_text.grid(column=0, row=9, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S))
        scroll.grid(column=2, row=9, sticky=(tk.N, tk.S))
        
        main.columnconfigure(0, weight=1)

        self.downloading = False
        self.download_thread = None

    def load_file(self):
        file = filedialog.askopenfilename(filetypes=[('Text files', '*.txt'), ('All files', '*.*')])
        if file:
            try:
                with open(file, 'r', encoding='utf-8') as f:
                    self.url_text.delete(1.0, tk.END)
                    self.url_text.insert(1.0, f.read())
            except Exception as e:
                messagebox.showerror('Error', f'ไม่สามารถโหลดไฟล์ได้: {e}')

    def browse_outdir(self):
        dir = filedialog.askdirectory()
        if dir:
            self.outdir.set(dir)

    def log(self, msg):
        self.status_text.insert(tk.END, f"{msg}\n")
        self.status_text.see(tk.END)

    def download_completed(self):
        self.downloading = False
        self.start_btn['state'] = 'normal'
        self.stop_btn['state'] = 'disabled'
        self.progress['value'] = 0
        self.log("เสร็จสิ้น")
        messagebox.showinfo('เสร็จสิ้น', 'ดาวน์โหลดเสร็จแล้ว\nไฟล์อยู่ในโฟลเดอร์ที่เลือก')
        if messagebox.askyesno('เปิดโฟลเดอร์', 'ต้องการเปิดโฟลเดอร์ที่เก็บไฟล์หรือไม่?'):
            outdir = self.outdir.get()
            if os.path.exists(outdir):
                os.startfile(outdir)

    def progress_hook(self, d):
        if d['status'] == 'downloading':
            try:
                percent = d.get('percent', 0)
                if percent > 0:
                    self.progress['value'] = percent
            except:
                pass
        elif d['status'] == 'finished':
            self.log(f"แปลงไฟล์: {os.path.basename(d['filename'])}")

    def download_worker(self, urls):
        outdir = self.outdir.get()
        os.makedirs(outdir, exist_ok=True)
        
        opts = {
            'outtmpl': os.path.join(outdir, '%(title)s.%(ext)s'),
            'progress_hooks': [self.progress_hook],
            'quiet': True
        }
        
        if self.format_var.get() == 'mp3':
            opts.update({
                'format': 'bestaudio/best',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': self.quality_var.get()
                }]
            })
        else:
            opts['format'] = 'bestvideo+bestaudio/best'
        
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                for url in urls:
                    if not self.downloading:
                        break
                    self.log(f"เริ่มดาวน์โหลด: {url}")
                    try:
                        ydl.download([url])
                    except Exception as e:
                        self.log(f"ผิดพลาด {url}: {str(e)}")
        except Exception as e:
            self.log(f"ผิดพลาด: {str(e)}")
        
        self.root.after(0, self.download_completed)

    def start_download(self):
        if self.downloading:
            return
        
        urls = [u.strip() for u in self.url_text.get(1.0, tk.END).splitlines() if u.strip()]
        if not urls:
            messagebox.showwarning('ข้อผิดพลาด', 'กรุณาใส่ URL อย่างน้อยหนึ่งรายการ')
            return
            
        self.downloading = True
        self.start_btn['state'] = 'disabled'
        self.stop_btn['state'] = 'normal'
        self.progress['value'] = 0
        self.status_text.delete(1.0, tk.END)
        
        self.download_thread = threading.Thread(
            target=self.download_worker,
            args=(urls,),
            daemon=True
        )
        self.download_thread.start()

    def stop_download(self):
        if self.downloading:
            self.downloading = False
            self.log("กำลังหยุด...")
            self.stop_btn['state'] = 'disabled'

    def run(self):
        self.root.mainloop()

if __name__ == '__main__':
    try:
        app = App()
        app.run()
    except Exception as e:
        messagebox.showerror('Error', f'เกิดข้อผิดพลาด: {str(e)}')
