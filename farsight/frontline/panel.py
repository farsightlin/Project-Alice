"""Frontline single-player controller. Run from mod/Frontline."""
from pathlib import Path
import os, re, time, subprocess, sys, tkinter as tk
from tkinter import ttk

root = Path(__file__).resolve().parent
game = root.parents[1]
names = {}
for path in (game / "assets/localisation/zh-CN").glob("*.csv"):
    for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        key, _, value = line.partition(";")
        if re.fullmatch(r"PROV\d+|[A-Z]{3}", key) and value:
            names[key] = value.split(";")[0]

orders = {}
borders = {}
token = ""
states = dict(manual="手操", busy="任务中", outside="境外 / 占领", march="行军",
              attack="进攻", fill="补位", wait="待命", hold="驻守")
app = tk.Tk()
app.title("前线  |  Project Alice")
scale = max(1,app.winfo_fpixels("1i") / 96)
app.geometry(f"{round(625*scale)}x{round(480*scale)}+18+65")
app.minsize(530, 340)
app.configure(bg="#132c35")
style = ttk.Style()
style.theme_use("clam")
style.configure(".", font=("Microsoft YaHei UI", 10))
style.configure("Treeview", rowheight=round(29*scale), background="#f6f5ef", foreground="#132c35")
style.map("Treeview", background=[("selected", "#22685f")],foreground=[("selected","white")])
title = tk.StringVar(value="选择国家后，让游戏走一天")
tk.Label(app, textvariable=title, font=("Microsoft YaHei UI", 13, "bold"),
         bg="#132c35", fg="#f3ddb0",anchor="w").pack(fill="x",padx=14,pady=8)
bar = ttk.Frame(app, padding=6)
bar.pack(fill="x")
target = ttk.Combobox(bar, state="readonly", width=17)
target.pack(side="left")
tree = ttk.Treeview(app, columns=("a","p","num","org","plan","state"), show="headings")
for key,label,width in zip(tree["columns"],["部队","驻地","兵力约","组织","战线","状态 / 目标"],[60,110,76,56,106,150]):
    tree.heading(key,text=label)
    tree.column(key,width=round(width*scale),minwidth=38,anchor="center")
def publish():
    if not token:
        return
    data = [f"{token} {int(time.time())+6}"]
    data.extend(f"{k} {m} {b}" for k,(m,b) in orders.items())
    tmp = root/"orders.tmp"
    try:
        tmp.write_text("\n".join(data)+"\n",encoding="ascii")
        tmp.replace(root/"orders")
    except OSError:
        title.set("写入遇到占用，正在重试")

def assign(mode, all_units=False):
    keys = tree.get_children() if all_units else tree.selection()
    if not keys:
        title.set("请先点选部队，或点击全选")
        return
    if mode and target.get() not in borders:
        title.set("等待陆地边境数据")
        return
    for k in keys:
        if mode:
            orders[k] = (mode,borders[target.get()])
        else:
            orders.pop(k,None)
    publish()
    refresh()

for label, action in [("全选",lambda:tree.selection_set(tree.get_children())),
                      ("守线",lambda:assign(1)),("推进",lambda:assign(2)),
                      ("手操",lambda:assign(0)),("全部交还",lambda:assign(0,True))]:
    ttk.Button(bar,text=label,width=len(label)+2,command=action).pack(side="left",padx=2)
foot = tk.Frame(app,bg="#132c35")
foot.pack(side="bottom",fill="x")
pin = tk.BooleanVar(value=True)
app.attributes("-topmost",True)
tk.Checkbutton(foot,text="置顶",variable=pin,command=lambda:app.attributes("-topmost",pin.get()),
               bg="#132c35",fg="white",selectcolor="#22685f").pack(side="right")
tk.Label(foot,text="选邻国 → 选部队 → 守线或推进。交还后可在地图上改令。",fg="white",
         bg="#132c35",anchor="w").pack(side="left",padx=8,pady=9)
scroll = ttk.Scrollbar(app,command=tree.yview)
scroll.pack(side="right",fill="y")
tree.configure(yscrollcommand=scroll.set)
tree.pack(fill="both",expand=True)
def province(code):
    return names.get("PROV"+code,"#"+code)

def refresh():
    global token,borders
    try:
        rows = (root/"snapshot").read_text(encoding="ascii").splitlines()
        if not rows or rows[-1]!="END":
            return
        new,country,day = rows[0].split()
        if token!=new:
            token=new
            orders.clear()
            tree.delete(*tree.get_children())
        choices = {}
        tags = {}
        units = {}
        for row in rows[1:-1]:
            kind,k,*v=row.split()
            if kind=="B":
                t,war=v
                tags[k]=names.get(t,t)
                choices[("⚔ " if war=="1" else "")+tags[k]+" · "+t]=k
            elif kind=="A":
                units[k]=v
        borders=choices
        target["values"]=sorted(choices,key=lambda x:not x.startswith("⚔"))
        if target.get() not in choices:
            target.set("")
            if choices:
                target.current(0)
        for k in list(orders):
            if k not in units or orders[k][1] not in tags:
                del orders[k]
        for k in tree.get_children():
            if k not in units:
                tree.delete(k)
        for k,(p,num,org,state,dest) in units.items():
            m,b=orders.get(k,(0,""))
            plan=("手操","守 ","攻 ")[m]+tags.get(b,"")
            status=states.get(state,state)
            if (m==0 and state!="manual") or (m and state=="manual"):
                status="下日更新"
                dest="0"
            if dest!="0":
                status+=" → "+province(dest)
            values=("#"+k.split("_")[0],province(p),f"{int(num):,}",org+"%",plan,status)
            if tree.exists(k):
                tree.item(k,values=values)
            else:
                tree.insert("","end",iid=k,values=values)
        title.set(f"{names.get(country,country)}    |    托管 {len(orders)} / {len(units)}    ·    已运行 {day} 天")
    except (OSError, ValueError, UnicodeError):
        pass

def close():
    orders.clear()
    publish()
    app.destroy()

def poll():
    refresh()
    publish()
    if process and process.poll() is not None:
        close()
        return
    app.after(900,poll)

app.protocol("WM_DELETE_WINDOW",close)
process=None
if "--launch" in sys.argv:
    for name in ("orders","snapshot"):
        (root/name).unlink(missing_ok=True)
    process=subprocess.Popen([str(game/"Alice.exe"),"Frontline-ee85eaa.bin"],cwd=game)
poll()
app.mainloop()
