import pro, studio, engine, desktop_control as pc, pc_operator, tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import pathlib, threading, json, os, sys, subprocess, re, webbrowser

class Final(pro.Pro):
    def __init__(self,w):
        super().__init__(w)
        w.title('MEXI AI Studio | Final Edition'); self.mode.config(width=35)
        bar=ttk.Frame(w);bar.pack(fill='x',before=self.status)
        for label,fn in [('Открыть файл',self.preview),('Подобрать контекст',self.select_context),('Терминал',self.terminal),('Проверить синтаксис Python',self.syntax),('Создать проект',self.create_project),('Управление ПК',self.control_panel)]:
            ttk.Button(bar,text=label,command=fn).pack(side='left',padx=3)
        self.tree.bind('<Double-Button-1>',lambda e:self.preview())
    def control_panel(self):
        pc_operator.open_control_panel(self.win, self.status, self.root, lambda: self.model.get())
    def preview(self):
        if not self.root or not self.tree.curselection():return
        try:
            n=self.files[self.tree.curselection()[0]]; s=engine.path(self.root,n).read_text(encoding='utf-8')
            w=tk.Toplevel(self.win);w.title(n);w.geometry('850x600'); t=studio.ScrolledText(w);t.pack(fill='both',expand=True);t.insert('1.0',s);t.config(state='disabled')
        except Exception as e:messagebox.showerror('MEXI AI',str(e))
    def select_context(self):
        if self.busy or not self.root:return
        task=self.prompt.get('1.0','end').strip(); words=set(re.findall(r'[\w]{3,}',task.casefold())); ranked=[]
        for i,n in enumerate(self.files):
            try:
                p=engine.path(self.root,n); s=p.read_text(encoding='utf-8'); score=sum(5*(w in n.casefold())+min(3,s.casefold().count(w)) for w in words)
                if score:ranked.append((score,i,len(s)))
            except (OSError,ValueError):continue
        self.tree.selection_clear(0,'end'); total=len(task)
        for _,i,size in sorted(ranked,reverse=True):
            if total+size+len(self.files[i])+20<=9000:self.tree.selection_set(i);total+=size+len(self.files[i])+20
        self.status.config(text='Подбор по словам: проверь выбранные файлы перед отправкой')
    def terminal(self):
        if self.root and os.name=='nt':subprocess.Popen(['cmd.exe'],cwd=self.root,creationflags=subprocess.CREATE_NEW_CONSOLE)
    def syntax(self):
        if not self.root or self.busy:return
        import ast
        errors=[]; count=0
        for n in self.files:
            if n.endswith('.py'):
                try:ast.parse(engine.path(self.root,n).read_text(encoding='utf-8'),filename=n);count+=1
                except Exception as e:errors.append(str(e))
        self.output.insert('end','\nPython syntax: '+str(count)+' OK\n'+'\n'.join(errors)+'\n')
    def create_project(self):
        if self.busy:return
        before=self.root
        self.open()
        if self.root is not None and self.root != before:
            self.mode.current(2);self.prompt.delete('1.0','end');self.prompt.insert('1.0','Создай проект: ');self.prompt.focus_set()
    def send(self):
        if self.busy:return
        self.transaction=None;self.pending=None;self.apply.config(state='disabled');super().send()
    def commit(self):
        if self.busy:return
        if self.transaction is None and self.pending:
            n,old,new=self.pending
            try:
                b=engine.path(self.root,n).read_bytes()
                if b.decode('utf-8').replace('\r\n','\n')!=old:raise ValueError('Файл изменился')
                self.transaction=[(n,b,new.encode('utf-8'))];self.pending=None
            except Exception as e:messagebox.showerror('MEXI AI',str(e));return
        super().commit()
    def undo(self):self.history()

if __name__=='__main__':
    w=tk.Tk();Final(w);w.mainloop()
