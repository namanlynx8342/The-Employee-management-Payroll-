"""Employee Payroll Management System - Tkinter GUI.
Keep this file in the same folder as payroll.py, then run:  python payroll_gui.py
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from payroll import PayrollManager, build_employee, InvalidEmployeeError

TYPES = ["FullTime", "Manager", "PartTime", "Contract"]
COLUMNS = [("id", "ID", 70), ("name", "Name", 150), ("type", "Type", 80),
           ("dept", "Department", 100), ("gross", "Gross", 90),
           ("ded", "Deductions", 90), ("net", "Net Salary", 100)]


class PayrollApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Employee Payroll Management System")
        self.geometry("1050x640")
        self.minsize(900, 560)
        self.pm = PayrollManager()
        self.v = {k: tk.StringVar() for k in
                  ("type", "id", "name", "dept", "pay", "hours", "bonus", "search")}
        self.v["type"].set(TYPES[0])
        self.v["search"].trace_add("write", lambda *_: self.refresh())
        self._build_form()
        self._build_table()
        self._build_payslip()
        self.on_type_change()
        self.refresh()

    # ------------------------------------------------------------ layout
    def _build_form(self):
        form = ttk.LabelFrame(self, text="Employee Details", padding=10)
        form.grid(row=0, column=0, sticky="ns", padx=10, pady=10)

        ttk.Label(form, text="Type").grid(row=0, column=0, sticky="w", pady=4)
        self.type_box = ttk.Combobox(form, textvariable=self.v["type"],
                                     values=TYPES, state="readonly", width=22)
        self.type_box.grid(row=0, column=1, pady=4)
        self.type_box.bind("<<ComboboxSelected>>", lambda e: self.on_type_change())

        self.pay_label = ttk.Label(form, text="Basic Pay")
        rows = [("Employee ID", "id"), ("Name", "name"), ("Department", "dept"),
                (None, "pay"), ("Hours Worked", "hours"), ("Bonus", "bonus")]
        self.entries = {}
        for i, (text, key) in enumerate(rows, start=1):
            lbl = self.pay_label if key == "pay" else ttk.Label(form, text=text)
            lbl.grid(row=i, column=0, sticky="w", pady=4)
            ent = ttk.Entry(form, textvariable=self.v[key], width=25)
            ent.grid(row=i, column=1, pady=4)
            self.entries[key] = ent

        btns = ttk.Frame(form)
        btns.grid(row=8, column=0, columnspan=2, pady=(14, 0))
        for i, (text, cmd) in enumerate([("Add", self.add), ("Update", self.update),
                                         ("Delete", self.delete), ("Clear", self.clear)]):
            ttk.Button(btns, text=text, width=8, command=cmd).grid(
                row=i // 2, column=i % 2, padx=3, pady=3)

    def _build_table(self):
        frame = ttk.LabelFrame(self, text="Employees", padding=8)
        frame.grid(row=0, column=1, sticky="nsew", padx=(0, 10), pady=10)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(1, weight=1)

        top = ttk.Frame(frame)
        top.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        ttk.Label(top, text="Search:").pack(side="left")
        ttk.Entry(top, textvariable=self.v["search"], width=25).pack(side="left", padx=6)
        self.total_label = ttk.Label(top, text="", font=("TkDefaultFont", 10, "bold"))
        self.total_label.pack(side="right")

        self.tree = ttk.Treeview(frame, columns=[c[0] for c in COLUMNS],
                                 show="headings", selectmode="browse")
        for key, title, width in COLUMNS:
            self.tree.heading(key, text=title)
            self.tree.column(key, width=width, anchor="w" if key in ("name", "dept") else "center")
        sb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.grid(row=1, column=0, sticky="nsew")
        sb.grid(row=1, column=1, sticky="ns")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=3)

    def _build_payslip(self):
        frame = ttk.LabelFrame(self, text="Payslip", padding=8)
        frame.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=10, pady=(0, 10))
        self.rowconfigure(1, weight=2)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)
        self.slip = tk.Text(frame, height=10, font=("Courier", 10), state="disabled")
        self.slip.grid(row=0, column=0, sticky="nsew")
        ttk.Button(frame, text="Export Payslip", command=self.export).grid(
            row=0, column=1, sticky="n", padx=8)

    # ------------------------------------------------------------ helpers
    def on_type_change(self):
        t = self.v["type"].get()
        self.pay_label.config(text="Hourly Rate" if t == "PartTime" else "Monthly Basic Pay")
        self.entries["hours"].config(state="normal" if t == "PartTime" else "disabled")
        self.entries["bonus"].config(state="normal" if t == "Manager" else "disabled")

    def form_row(self):
        t = self.v["type"].get()
        return {"emp_type": t, "emp_id": self.v["id"].get(), "name": self.v["name"].get(),
                "department": self.v["dept"].get().strip() or "General",
                "basic_pay": self.v["pay"].get(),
                "hours_worked": self.v["hours"].get() if t == "PartTime" else "",
                "bonus": self.v["bonus"].get() if t == "Manager" else ""}

    def refresh(self):
        term = self.v["search"].get().strip().lower()
        self.tree.delete(*self.tree.get_children())
        for e in self.pm.employees.values():
            if term and term not in f"{e.emp_id} {e.name} {e.department} {e.emp_type}".lower():
                continue
            self.tree.insert("", "end", iid=e.emp_id, values=(
                e.emp_id, e.name, e.emp_type, e.department,
                f"{e.gross_salary:,.2f}", f"{e.total_deductions:,.2f}", f"{e.net_salary:,.2f}"))
        self.total_label.config(
            text=f"Employees: {len(self.pm.employees)}   |   Total Net Payroll: {self.pm.total_payroll():,.2f}")

    def show_slip(self, text):
        self.slip.config(state="normal")
        self.slip.delete("1.0", "end")
        self.slip.insert("1.0", text)
        self.slip.config(state="disabled")

    def on_select(self, _event=None):
        sel = self.tree.selection()
        if not sel:
            return
        e = self.pm.get(sel[0])
        self.v["type"].set(e.emp_type)
        self.on_type_change()
        self.v["id"].set(e.emp_id)
        self.v["name"].set(e.name)
        self.v["dept"].set(e.department)
        self.v["pay"].set(e.basic_pay)
        self.v["hours"].set(getattr(e, "hours_worked", ""))
        self.v["bonus"].set(getattr(e, "bonus", ""))
        self.show_slip(e.payslip())

    # ------------------------------------------------------------ actions
    def add(self):
        try:
            self.pm.add(build_employee(self.form_row()))
        except InvalidEmployeeError as err:
            messagebox.showerror("Invalid input", str(err))
            return
        self.refresh()
        self.clear()
        messagebox.showinfo("Success", "Employee added.")

    def update(self):
        try:
            new = build_employee(self.form_row())
            self.pm.get(new.emp_id)                 # must already exist
            self.pm.employees[new.emp_id] = new
            self.pm.save()
        except InvalidEmployeeError as err:
            messagebox.showerror("Invalid input", str(err))
            return
        self.refresh()
        self.show_slip(new.payslip())
        messagebox.showinfo("Success", "Employee updated.")

    def delete(self):
        emp_id = self.v["id"].get()
        try:
            emp = self.pm.get(emp_id)
        except InvalidEmployeeError as err:
            messagebox.showerror("Not found", str(err))
            return
        if messagebox.askyesno("Confirm", f"Delete {emp.name} ({emp.emp_id})?"):
            self.pm.remove(emp.emp_id)
            self.refresh()
            self.clear()

    def clear(self):
        for k in ("id", "name", "dept", "pay", "hours", "bonus"):
            self.v[k].set("")
        self.tree.selection_remove(self.tree.selection())
        self.show_slip("")

    def export(self):
        text = self.slip.get("1.0", "end").strip()
        if not text:
            messagebox.showwarning("Nothing to export", "Select an employee first.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".txt",
                                            initialfile=f"payslip_{self.v['id'].get()}.txt")
        if path:
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text + "\n")
            except OSError as err:
                messagebox.showerror("Error", f"Could not save file: {err}")


if __name__ == "__main__":
    PayrollApp().mainloop()
