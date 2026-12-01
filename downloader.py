# -*- coding: utf-8 -*-
"""Damen Data Downloader - independent Windows desktop helper."""
from __future__ import annotations
import os, sys, threading, queue, datetime, time
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import keyring

# In the packaged EXE, load the Playwright browser shipped inside the bundle.
if getattr(sys, "frozen", False):
    os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(Path(sys._MEIPASS) / "ms-playwright")

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError, Error as PlaywrightError

APP_NAME = "Damen Data Downloader"
PORTAL = "https://apps.damen.com.eg/"
SHEETS = [
    ("Damen's Store - 2", "1baqVJuhcZCD08RwQ1lb_19pPcwMxS6iXnJjnDA8owb4", "0"),
    ("جرد المخزن", "1J8lLWHvb2ajFH66f19df2uq7hZIds8cat02UtDDITyg", "1409278387"),
]
REPORTS = ["تقرير التجار والمحصلين", "تقرير التحويلات", "تقرير المعاملات"]
CREDENTIAL_SERVICE = "DamenDataDownloader.Portal"

def resource_dir():
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))

def app_dir():
    base = Path(os.getenv("LOCALAPPDATA") or Path.home())
    p = base / "DamenDataDownloader"
    p.mkdir(parents=True, exist_ok=True)
    return p

def unique_path(folder: Path, stem: str, suffix: str):
    candidate = folder / f"{stem}{suffix}"
    n = 2
    while candidate.exists():
        candidate = folder / f"{stem}_{n}{suffix}"
        n += 1
    return candidate

def today_folder(root: Path):
    p = root / datetime.date.today().isoformat()
    p.mkdir(parents=True, exist_ok=True)
    return p

class App:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("900x780")
        self.root.minsize(820, 700)
        self.q = queue.Queue()
        self.busy = False
        default = Path.home() / "Documents" / "Damen_POS_Manager" / "Portal_Reports"
        default.mkdir(parents=True, exist_ok=True)
        self.dest = tk.StringVar(value=str(default))
        self.status = {}
        self.account_vars = {
            "normal": (tk.StringVar(), tk.StringVar()),
            "merchants": (tk.StringVar(), tk.StringVar()),
        }
        self._build()
        self._load_saved_credentials()
        self.root.after(150, self._poll)

    def _build(self):
        style = ttk.Style()
        try: style.theme_use("vista")
        except tk.TclError: pass
        outer = ttk.Frame(self.root, padding=18); outer.pack(fill="both", expand=True)
        ttk.Label(outer, text=APP_NAME, font=("Segoe UI", 19, "bold")).pack(anchor="w")
        ttk.Label(outer, text="أداة مستقلة لتحميل الملفات دون تعديل Damen POS Manager", foreground="#555").pack(anchor="w", pady=(3,12))
        creds=ttk.LabelFrame(outer,text="بيانات حسابات بوابة ضامن (تُحفظ بأمان على هذا الجهاز)",padding=10)
        creds.pack(fill="x",pady=(0,10))
        for col,(profile,label) in enumerate((("normal","الحساب المعتاد"),("merchants","الحساب الثاني"))):
            panel=ttk.Frame(creds); panel.grid(row=0,column=col,sticky="nsew",padx=8)
            ttk.Label(panel,text=label,font=("Segoe UI",10,"bold")).pack(anchor="e")
            user_var,pass_var=self.account_vars[profile]
            ttk.Label(panel,text="اسم المستخدم").pack(anchor="e",pady=(4,0))
            ttk.Entry(panel,textvariable=user_var,justify="right").pack(fill="x")
            ttk.Label(panel,text="كلمة المرور").pack(anchor="e",pady=(4,0))
            entry=ttk.Entry(panel,textvariable=pass_var,show="*",justify="right")
            entry.pack(fill="x")
            ttk.Button(panel,text="حفظ / تحديث بيانات الحساب",command=lambda p=profile:self._save_credentials(p)).pack(fill="x",pady=(7,0))
        creds.columnconfigure(0,weight=1); creds.columnconfigure(1,weight=1)
        ttk.Label(outer, text="حالة المصادر الخمسة", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        self.rows = ttk.Frame(outer); self.rows.pack(fill="x", pady=7)
        items = [(REPORTS[0], "ضامن - الحساب الثاني"), (REPORTS[1], "ضامن - الحساب المعتاد"), (REPORTS[2], "ضامن - الحساب المعتاد"), (SHEETS[0][0], "Google Sheets"), (SHEETS[1][0], "Google Sheets")]
        for name, sub in items:
            row=ttk.Frame(self.rows); row.pack(fill="x", pady=3)
            ttk.Label(row,text=name,width=31).pack(side="left")
            ttk.Label(row,text=sub,width=27,foreground="#666").pack(side="left")
            v=ttk.Label(row,text="لم يبدأ",foreground="#777"); v.pack(side="right")
            self.status[name]=v
        ttk.Separator(outer).pack(fill="x", pady=10)
        ttk.Label(outer,text="مجلد حفظ الملفات").pack(anchor="w")
        r=ttk.Frame(outer); r.pack(fill="x",pady=5)
        ttk.Entry(r,textvariable=self.dest).pack(side="left",fill="x",expand=True)
        ttk.Button(r,text="استعراض",command=self._choose).pack(side="left",padx=6)
        actions=ttk.Frame(outer); actions.pack(fill="x",pady=8)
        ttk.Button(actions,text="تسجيل الدخول إلى ضامن (الحساب المعتاد)",command=lambda:self._thread(self._login_portal,"normal")).pack(side="left")
        ttk.Button(actions,text="تسجيل الدخول إلى ضامن (الحساب الثاني)",command=lambda:self._thread(self._login_portal,"merchants")).pack(side="left",padx=6)
        ttk.Button(actions,text="تسجيل الدخول إلى Google",command=lambda:self._thread(self._login_google)).pack(side="left")
        actions2=ttk.Frame(outer); actions2.pack(fill="x",pady=5)
        ttk.Button(actions2,text="تحميل تقرير التجار والمحصلين",command=lambda:self._thread(self._download_merchants)).pack(side="left")
        ttk.Button(actions2,text="تحميل التحويلات والمعاملات",command=lambda:self._thread(self._download_other_portal_reports)).pack(side="left",padx=6)
        self.start_btn=ttk.Button(actions2,text="تحميل ملفي Google Sheets",command=lambda:self._thread(self._download_sheets)); self.start_btn.pack(side="left",padx=6)
        ttk.Button(actions2,text="فتح مجلد الحفظ",command=self._open_folder).pack(side="left",padx=6)
        ttk.Label(outer,text="سجل العمليات",font=("Segoe UI",11,"bold")).pack(anchor="w",pady=(8,4))
        self.log=tk.Text(outer,height=10,wrap="word",state="disabled",font=("Segoe UI",9))
        self.log.pack(fill="both",expand=True)
        self._write("جاهز. سجّل الدخول من الأزرار أعلاه؛ ستُحفظ الجلسات محليًا على هذا الجهاز.")
        self._write("كلمات مرور ضامن تُحفظ في Windows Credential Manager ولا تُكتب في ملفات البرنامج. لا تشارك ملف تعريف Windows مع الآخرين.")
        self._write("تم تحديد حقول تقارير ضامن من المعلومات التي أرسلتها. سيتم التحقق من عناصر الصفحة عند أول تشغيل.")

    def _load_saved_credentials(self):
        for profile,(user_var,pass_var) in self.account_vars.items():
            try:
                username=keyring.get_password(CREDENTIAL_SERVICE,profile+":username") or ""
                user_var.set(username)
                if username:
                    pass_var.set(keyring.get_password(CREDENTIAL_SERVICE,profile+":password:"+username) or "")
            except Exception as e:
                self._write("تعذر قراءة بيانات الاعتماد المحفوظة من Windows: "+str(e))

    def _save_credentials(self,profile):
        user_var,pass_var=self.account_vars[profile]
        username=user_var.get().strip()
        password=pass_var.get()
        if not username or not password:
            messagebox.showwarning("بيانات ناقصة","أدخل اسم المستخدم وكلمة المرور للحساب قبل الحفظ.")
            return
        try:
            old=keyring.get_password(CREDENTIAL_SERVICE,profile+":username")
            if old and old != username:
                try: keyring.delete_password(CREDENTIAL_SERVICE,profile+":password:"+old)
                except keyring.errors.PasswordDeleteError: pass
            keyring.set_password(CREDENTIAL_SERVICE,profile+":username",username)
            keyring.set_password(CREDENTIAL_SERVICE,profile+":password:"+username,password)
            self._write("تم حفظ بيانات "+("الحساب المعتاد" if profile=="normal" else "الحساب الثاني")+" في Windows Credential Manager.")
            messagebox.showinfo("تم الحفظ","تم حفظ بيانات الحساب محليًا بأمان. لن تظهر كلمة المرور في سجل العمليات.")
        except Exception as e:
            messagebox.showerror("تعذر الحفظ","لم يتم حفظ بيانات الدخول في مخزن Windows الآمن: "+str(e))

    def _get_credentials(self,profile):
        username=keyring.get_password(CREDENTIAL_SERVICE,profile+":username")
        if not username:
            return None,None
        password=keyring.get_password(CREDENTIAL_SERVICE,profile+":password:"+username)
        return username,password

    def _choose(self):
        p=filedialog.askdirectory(initialdir=self.dest.get())
        if p:self.dest.set(p)

    def _open_folder(self):
        p=Path(self.dest.get()); p.mkdir(parents=True,exist_ok=True)
        os.startfile(str(p))

    def _write(self,s):
        self.q.put(("log",s))

    def _set_status(self,name,value,color="#555"):
        self.q.put(("status",name,value,color))

    def _thread(self,fn,*args):
        if self.busy:
            messagebox.showinfo("انتظر","هناك عملية أخرى قيد التنفيذ.")
            return
        self.busy=True
        self.start_btn.configure(state="disabled")
        threading.Thread(target=self._worker,args=(fn,args),daemon=True).start()

    def _worker(self,fn,args):
        try: fn(*args)
        except Exception as e: self._write("خطأ: "+str(e))
        finally:
            self.q.put(("busy",False))

    def _browser_context(self, pw, profile):
        user_data = app_dir() / "profiles" / profile
        user_data.mkdir(parents=True,exist_ok=True)
        return pw.chromium.launch_persistent_context(
            user_data_dir=str(user_data), headless=False, accept_downloads=True,
            downloads_path=str(Path(self.dest.get()))
        )

    def _open_portal_page(self, page):
        """Open the portal with a safe fallback and report HTTP/navigation failures clearly."""
        attempts = [PORTAL]
        errors = []
        for url in attempts:
            try:
                response = page.goto(url, wait_until="commit", timeout=60000)
                try:
                    page.wait_for_load_state("domcontentloaded", timeout=15000)
                except PlaywrightTimeoutError:
                    pass
                status = response.status if response else None
                if status is not None and status >= 400:
                    errors.append(f"{url} أعاد HTTP {status}")
                    self._write(f"استجابة بوابة ضامن للعنوان {url}: HTTP {status}. تجربة عنوان الدخول البديل.")
                    continue
                self._write(f"تم فتح بوابة ضامن: {page.url}" + (f" (HTTP {status})" if status else ""))
                return
            except PlaywrightError as e:
                errors.append(f"{url}: {str(e).splitlines()[0]}")
                self._write(f"تعذر فتح {url}. سأجرب العنوان الرئيسي للبوابة.")
        raise RuntimeError(
            "لم أتمكن من فتح بوابة ضامن. " + " | ".join(errors) +
            ". قد تكون البوابة ترفض الاتصال مؤقتًا أو تتطلب الوصول من جلسة/شبكة مصرح بها. "
            "تحقق من فتح https://apps.damen.com.eg/ يدويًا في Chrome ثم أعد المحاولة."
        )

    def _login_portal(self, profile):
        label = "الحساب الثاني" if profile=="merchants" else "الحساب المعتاد"
        self._write("فتح نافذة ضامن لتسجيل الدخول باستخدام "+label+". أدخل بياناتك بنفسك داخل نافذة المتصفح.")
        with sync_playwright() as pw:
            ctx=self._browser_context(pw,"portal_"+profile)
            page=ctx.pages[0] if ctx.pages else ctx.new_page()
            self._open_portal_page(page)
            username,password=self._get_credentials(profile)
            if username and password:
                try:
                    user_field=page.locator('input:not([type="password"]):visible').first
                    pass_field=page.locator('input[type="password"]:visible').first
                    if user_field.count() and pass_field.count():
                        user_field.fill(username,timeout=5000)
                        pass_field.fill(password,timeout=5000)
                        self._write("تمت تعبئة اسم المستخدم وكلمة المرور المحفوظين لـ"+label+". راجع البيانات واضغط زر الدخول بنفسك.")
                    else:
                        self._write("لم يتعرف البرنامج على حقول الدخول تلقائيًا؛ بيانات الحساب محفوظة ويمكنك إدخالها يدويًا من نافذة المتصفح.")
                except Exception:
                    self._write("تعذرت التعبئة التلقائية لحقول الدخول؛ يمكنك إدخال البيانات يدويًا، وهي محفوظة داخل البرنامج.")
            else:
                self._write("لا توجد بيانات محفوظة لهذا الحساب. أدخلها من قسم بيانات الحسابات ثم اضغط حفظ / تحديث.")
            self._write("اترك نافذة المتصفح مفتوحة بعد إتمام تسجيل الدخول. أغلقها عند الانتهاء لحفظ الجلسة.")
            while ctx.pages:
                time.sleep(1)
            ctx.close()
        self._write("أُغلقت نافذة ضامن. تم الاحتفاظ بملف الجلسة المحلي.")

    def _login_google(self):
        self._write("فتح Google لتسجيل الدخول. استخدم حسابك المعتاد داخل المتصفح، ثم أغلق النافذة.")
        with sync_playwright() as pw:
            ctx=self._browser_context(pw,"google")
            page=ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto("https://docs.google.com/",wait_until="domcontentloaded",timeout=60000)
            while ctx.pages:
                time.sleep(1)
            ctx.close()
        self._write("أُغلقت نافذة Google. تم الاحتفاظ بملف الجلسة المحلي.")

    def _download_merchants(self):
        self._download_portal_report("merchants","تقرير التجار والمحصلين","تقرير التجار و المحصلين",False)

    def _download_other_portal_reports(self):
        self._download_portal_report("normal","تقرير التحويلات","تقرير التحويلات",True)
        self._download_portal_report("normal","تقرير المعاملات","تقرير المعاملات",True)

    def _download_portal_report(self, profile, report, tab, use_dates):
        self._set_status(report,"جارٍ التحميل…","#996600")
        folder=today_folder(Path(self.dest.get()))
        with sync_playwright() as pw:
            ctx=self._browser_context(pw,"portal_"+profile)
            page=ctx.pages[0] if ctx.pages else ctx.new_page()
            try:
                # افتح البوابة من عنوانها الرئيسي ثم اتبع مسار التقارير من واجهة الموقع
                self._open_portal_page(page)
                page.get_by_text("التقارير",exact=True).first.click(timeout=15000)
                page.wait_for_timeout(700)
                page.get_by_text("تقارير النظام الجديد",exact=True).first.click(timeout=15000)
                page.wait_for_load_state("domcontentloaded",timeout=20000)
                page.get_by_text(tab,exact=True).first.click(timeout=15000)
                if use_dates:
                    start=datetime.date.today().replace(day=1).isoformat()
                    end=datetime.date.today().isoformat()
                    dates=page.locator('input[type="date"]')
                    if dates.count()<2:
                        raise RuntimeError("لم يتم العثور على حقلي التاريخ من/إلى بصيغة تاريخ؛ لم يتم التخمين.")
                    dates.nth(0).fill(start)
                    dates.nth(1).fill(end)
                page.get_by_role("button",name="بحث").click(timeout=15000)
                page.wait_for_timeout(2500)
                export=page.get_by_text("تحميل إلى اكسيل",exact=True).last
                with page.expect_download(timeout=30000) as info:
                    export.click(timeout=15000)
                download=info.value
                path=unique_path(folder,report+"_"+datetime.date.today().isoformat(),".xlsx")
                download.save_as(str(path))
                self._set_status(report,"تم الحفظ","#18733c")
                self._write("تم تنزيل "+report+": "+str(path))
            except Exception as e:
                self._set_status(report,"لم يكتمل","#b00020")
                self._write("تعذر تنزيل "+report+": "+str(e))
            finally:
                ctx.close()

    def _download_sheets(self):
        dest=Path(self.dest.get()); dest.mkdir(parents=True,exist_ok=True)
        folder=today_folder(dest)
        with sync_playwright() as pw:
            ctx=self._browser_context(pw,"google")
            page=ctx.pages[0] if ctx.pages else ctx.new_page()
            for name,sheet_id,gid in SHEETS:
                self._set_status(name,"جارٍ التحميل…","#996600")
                url=f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=xlsx&gid={gid}"
                try:
                    # Google export normally responds with a download directly.
                    try:
                        with page.expect_download(timeout=20000) as info:
                            page.goto(url,wait_until="domcontentloaded",timeout=60000)
                        download=info.value
                        path=unique_path(folder,name,".xlsx")
                        download.save_as(str(path))
                        self._set_status(name,"تم الحفظ","#18733c")
                        self._write(f"نجح تنزيل {name}: {path}")
                    except PlaywrightTimeoutError:
                        title=page.title()
                        self._set_status(name,"لم يتم","#b00020")
                        self._write(f"تعذر تنزيل {name}. الصفحة الحالية: {title}. تحقق من تسجيل الدخول والصلاحية، ثم أعد المحاولة.")
                except Exception as e:
                    self._set_status(name,"فشل","#b00020")
                    self._write(f"فشل تنزيل {name}: {e}")
            ctx.close()
        self._write("انتهت محاولة تنزيل ملفات Google Sheets.")

    def _poll(self):
        try:
            while True:
                item=self.q.get_nowait()
                if item[0]=="log":
                    self.log.configure(state="normal"); self.log.insert("end",item[1]+"\n"); self.log.see("end"); self.log.configure(state="disabled")
                elif item[0]=="status":
                    _,name,value,color=item
                    if name in self.status:self.status[name].configure(text=value,foreground=color)
                elif item[0]=="busy":
                    self.busy=item[1]
                    self.start_btn.configure(state="normal")
        except queue.Empty: pass
        self.root.after(150,self._poll)

def main():
    root=tk.Tk(); App(root); root.mainloop()

if __name__=="__main__": main()
