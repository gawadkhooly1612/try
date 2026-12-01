# -*- coding: utf-8 -*-
"""Damen Data Downloader - independent Windows desktop helper."""
from __future__ import annotations
import os, sys, threading, queue, datetime, webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

APP_NAME = "Damen Data Downloader"
PORTAL = "https://apps.damen.com.eg/home"
SHEETS = [
    ("Damen's Store - 2", "1baqVJuhcZCD08RwQ1lb_19pPcwMxS6iXnJjnDA8owb4", "0"),
    ("جرد المخزن", "1J8lLWHvb2ajFH66f19df2uq7hZIds8cat02UtDDITyg", "1409278387"),
]
REPORTS = ["تقرير التجار والمحصلين", "تقرير التحويلات", "تقرير المعاملات"]

def app_dir():
    base = os.getenv("LOCALAPPDATA") or str(Path.home())
    p = Path(base) / "DamenDataDownloader"
    p.mkdir(parents=True, exist_ok=True)
    return p

def output_dir():
    p = Path.home() / "Documents" / "Damen_POS_Manager" / "Portal_Reports" / datetime.date.today().isoformat()
    p.mkdir(parents=True, exist_ok=True)
    return p

class App:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("760x590")
        self.root.minsize(700, 520)
        self.q = queue.Queue()
        self.busy = False
        self.dest = tk.StringVar(value=str(output_dir()))
        self.status = {}
        self._build()
        self.root.after(150, self._poll)

    def _build(self):
        style = ttk.Style()
        try: style.theme_use("vista")
        except tk.TclError: pass
        outer = ttk.Frame(self.root, padding=18); outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="Damen Data Downloader", font=("Segoe UI", 19, "bold")).pack(anchor="w")
        ttk.Label(outer, text="أداة مستقلة لتحميل التقارير والملفات دون تعديل Damen POS Manager", foreground="#555").pack(anchor="w", pady=(3,14))
        ttk.Label(outer, text="مصادر التحميل", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        self.rows = ttk.Frame(outer); self.rows.pack(fill="x", pady=8)
        items = [(REPORTS[0], "بوابة ضامن - الحساب الثاني"), (REPORTS[1], "بوابة ضامن - الحساب المعتاد"), (REPORTS[2], "بوابة ضامن - الحساب المعتاد"), (SHEETS[0][0], "Google Sheets"), (SHEETS[1][0], "Google Sheets")]
        for i,(name,sub) in enumerate(items):
            row=ttk.Frame(self.rows); row.pack(fill="x", pady=4)
            ttk.Label(row,text=name,width=31).pack(side="left")
            ttk.Label(row,text=sub,width=30,foreground="#666").pack(side="left")
            v=ttk.Label(row,text="لم يبدأ",foreground="#777"); v.pack(side="right")
            self.status[name]=v
        ttk.Separator(outer).pack(fill="x", pady=12)
        ttk.Label(outer,text="مجلد حفظ الملفات").pack(anchor="w")
        r=ttk.Frame(outer); r.pack(fill="x",pady=5)
        ttk.Entry(r,textvariable=self.dest).pack(side="left",fill="x",expand=True)
        ttk.Button(r,text="استعراض",command=self._choose).pack(side="left",padx=6)
        actions=ttk.Frame(outer); actions.pack(fill="x",pady=12)
        self.start_btn=ttk.Button(actions,text="بدء التحميل",command=self.start); self.start_btn.pack(side="left")
        ttk.Button(actions,text="تسجيل الدخول إلى ضامن",command=lambda:self.open_site(PORTAL)).pack(side="left",padx=7)
        ttk.Button(actions,text="فتح Google Sheets",command=lambda:self.open_site("https://docs.google.com/")).pack(side="left")
        ttk.Label(outer,text="سجل العمليات",font=("Segoe UI",11,"bold")).pack(anchor="w",pady=(8,4))
        self.log=tk.Text(outer,height=9,wrap="word",state="disabled",font=("Consolas",9))
        self.log.pack(fill="both",expand=True)
        self._write("تم تشغيل الأداة. لم يتم إجراء أي اتصال أو تنزيل تلقائي بعد.")
        self._write("المرحلة التالية: استكمال وفحص خطوات التقارير داخل بوابة ضامن بعد تسجيل الدخول.")

    def _choose(self):
        p=filedialog.askdirectory(initialdir=self.dest.get())
        if p:self.dest.set(p)

    def _write(self,s):
        self.log.configure(state="normal"); self.log.insert("end",s+"\n"); self.log.see("end"); self.log.configure(state="disabled")

    def open_site(self,url):
        webbrowser.open(url)
        self._write("تم فتح المتصفح الافتراضي: "+url)

    def start(self):
        messagebox.showinfo("إعداد التشغيل","واجهة البرنامج جاهزة. لم يتم تفعيل التنزيل الآلي قبل التحقق من مسارات وأزرار التقارير الفعلية وتسجيل الدخول الآمن. لن ننفذ تنزيلًا تخمينيًا أو نطلب كلمة المرور داخل البرنامج.")
        self._write("طلب بدء التحميل: بانتظار استكمال معاينة صفحات البوابة وتأكيد محددات التنزيل.")

    def _poll(self):
        try:
            while True:
                item=self.q.get_nowait()
                self._write(item)
        except queue.Empty: pass
        self.root.after(150,self._poll)

def main():
    root=tk.Tk(); App(root); root.mainloop()

if __name__=="__main__": main()
