"""Local focus-only Windows test target. No hooks or logging to disk."""
import tkinter as tk
from tkinter import ttk
root=tk.Tk()
root.title("PDF Auto Input - synthetic keyboard test target")
root.geometry("760x550")
ttk.Label(root,text="Synthetic test target only. Focus a cell, then press F8.",padding=10).pack(fill="x")
grid=ttk.Frame(root,padding=10);grid.pack(fill="x")
for col,label in enumerate(("Date","Description","Amount")):
    ttk.Label(grid,text=label).grid(row=0,column=col,sticky="w")
cells=[]
for row in range(1,9):
    line=[]
    for col in range(3):
        entry=ttk.Entry(grid,width=24)
        entry.grid(row=row,column=col,padx=3,pady=2,sticky="ew")
        line.append(entry)
    cells.append(line)
for col in range(3):grid.columnconfigure(col,weight=1)
ttk.Label(root,text="Key events received in this window (in memory only)",padding=8).pack(fill="x")
events=tk.Text(root,height=10,state="disabled",font=("Consolas",10));events.pack(fill="both",expand=True,padx=10,pady=(0,10))
def bind_key(event):
    events.configure(state="normal")
    events.insert("end",f"keysym={event.keysym:<15} code={event.keycode:>4} char={event.char!r}\n")
    events.see("end");events.configure(state="disabled")
    for ri,line in enumerate(cells):
        if event.widget in line:
            ci=line.index(event.widget)
            if event.keysym in ("Down","KP_Down","Return","KP_Enter"):
                cells[(ri+1)%len(cells)][ci].focus_set()
                return "break"
            break
root.bind_all("<KeyPress>",bind_key)
cells[0][2].focus_set()
root.mainloop()
