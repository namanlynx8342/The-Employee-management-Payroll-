"""Employee Payroll Management System
Concepts: classes/objects, inheritance, @property, CSV storage, error handling.
Run:  python payroll.py
"""
import csv
from abc import ABC, abstractmethod

DATA_FILE = "employees.csv"
FIELDS = ["emp_type", "emp_id", "name", "department", "basic_pay", "hours_worked", "bonus"]


class InvalidEmployeeError(Exception):
    """Raised when employee data fails validation."""


# ---------------------------------------------------------------- models
class Employee(ABC):
    """Base class. Subclasses define allowances and deductions."""
    emp_type = "Employee"

    def __init__(self, emp_id, name, department, basic_pay):
        self.emp_id = emp_id            # validated by the property setters
        self.name = name
        self.department = department
        self.basic_pay = basic_pay

    # ---- validated properties
    @property
    def emp_id(self):
        return self._emp_id

    @emp_id.setter
    def emp_id(self, value):
        value = str(value).strip().upper()
        if not value:
            raise InvalidEmployeeError("Employee ID cannot be empty.")
        self._emp_id = value

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        value = str(value).strip()
        if not value or not value.replace(" ", "").isalpha():
            raise InvalidEmployeeError("Name must contain only letters and spaces.")
        self._name = value.title()

    @property
    def basic_pay(self):
        return self._basic_pay

    @basic_pay.setter
    def basic_pay(self, value):
        try:
            value = float(value)
        except (TypeError, ValueError):
            raise InvalidEmployeeError("Basic pay must be a number.")
        if value < 0:
            raise InvalidEmployeeError("Basic pay cannot be negative.")
        self._basic_pay = value

    # ---- salary calculation
    @property
    def earned_basic(self):
        """Basic salary actually earned this month."""
        return self.basic_pay

    @abstractmethod
    def allowances(self):
        """Return dict of allowance name -> amount."""

    @abstractmethod
    def deductions(self):
        """Return dict of deduction name -> amount."""

    @property
    def gross_salary(self):
        return self.earned_basic + sum(self.allowances().values())

    @property
    def total_deductions(self):
        return sum(self.deductions().values())

    @property
    def net_salary(self):
        return self.gross_salary - self.total_deductions

    # ---- persistence / display
    def to_row(self):
        return {"emp_type": self.emp_type, "emp_id": self.emp_id, "name": self.name,
                "department": self.department, "basic_pay": self.basic_pay,
                "hours_worked": "", "bonus": ""}

    def payslip(self):
        line = "-" * 38
        out = [line, f"PAYSLIP - {self.name} ({self.emp_id})",
               f"{self.emp_type} | {self.department}", line,
               f"{'Basic':<22}{self.earned_basic:>14,.2f}"]
        out += [f"{k:<22}{v:>14,.2f}" for k, v in self.allowances().items()]
        out += [f"{'GROSS SALARY':<22}{self.gross_salary:>14,.2f}", line]
        out += [f"{k:<22}{-v:>14,.2f}" for k, v in self.deductions().items()]
        out += [f"{'TOTAL DEDUCTIONS':<22}{-self.total_deductions:>14,.2f}", line,
                f"{'NET SALARY':<22}{self.net_salary:>14,.2f}", line]
        return "\n".join(out)

    def __str__(self):
        return (f"{self.emp_id:<8}{self.name:<20}{self.emp_type:<12}"
                f"{self.department:<12}Net: {self.net_salary:>12,.2f}")


class FullTimeEmployee(Employee):
    emp_type = "FullTime"

    def allowances(self):
        return {"HRA (20%)": self.basic_pay * 0.20, "DA (10%)": self.basic_pay * 0.10}

    def deductions(self):
        pf = self.basic_pay * 0.12
        gross = self.gross_salary
        tax = gross * 0.10 if gross > 50000 else 0.0
        return {"PF (12%)": pf, "Income Tax": tax}


class Manager(FullTimeEmployee):
    """Inherits from FullTimeEmployee and adds a bonus."""
    emp_type = "Manager"

    def __init__(self, emp_id, name, department, basic_pay, bonus=0):
        super().__init__(emp_id, name, department, basic_pay)
        self.bonus = bonus

    @property
    def bonus(self):
        return self._bonus

    @bonus.setter
    def bonus(self, value):
        try:
            value = float(value or 0)
        except ValueError:
            raise InvalidEmployeeError("Bonus must be a number.")
        if value < 0:
            raise InvalidEmployeeError("Bonus cannot be negative.")
        self._bonus = value

    def allowances(self):
        data = super().allowances()
        data["Manager Bonus"] = self.bonus
        return data

    def to_row(self):
        row = super().to_row()
        row["bonus"] = self.bonus
        return row


class PartTimeEmployee(Employee):
    """basic_pay is the HOURLY RATE here."""
    emp_type = "PartTime"

    def __init__(self, emp_id, name, department, hourly_rate, hours_worked):
        super().__init__(emp_id, name, department, hourly_rate)
        self.hours_worked = hours_worked

    @property
    def hours_worked(self):
        return self._hours

    @hours_worked.setter
    def hours_worked(self, value):
        try:
            value = float(value)
        except (TypeError, ValueError):
            raise InvalidEmployeeError("Hours worked must be a number.")
        if not 0 <= value <= 744:
            raise InvalidEmployeeError("Hours worked must be between 0 and 744.")
        self._hours = value

    @property
    def earned_basic(self):
        return self.basic_pay * self.hours_worked

    def allowances(self):
        return {}

    def deductions(self):
        return {"TDS (5%)": self.gross_salary * 0.05}

    def to_row(self):
        row = super().to_row()
        row["hours_worked"] = self.hours_worked
        return row


class ContractEmployee(Employee):
    emp_type = "Contract"

    def allowances(self):
        return {"Travel Allowance": 2000.0}

    def deductions(self):
        return {"TDS (10%)": self.gross_salary * 0.10}


# ---------------------------------------------------------------- factory
def build_employee(row):
    t = row["emp_type"]
    args = (row["emp_id"], row["name"], row["department"], row["basic_pay"])
    if t == "FullTime":
        return FullTimeEmployee(*args)
    if t == "Manager":
        return Manager(*args, bonus=row.get("bonus") or 0)
    if t == "PartTime":
        return PartTimeEmployee(*args, hours_worked=row.get("hours_worked") or 0)
    if t == "Contract":
        return ContractEmployee(*args)
    raise InvalidEmployeeError(f"Unknown employee type: {t}")


# ---------------------------------------------------------------- manager
class PayrollManager:
    def __init__(self, filename=DATA_FILE):
        self.filename = filename
        self.employees = {}
        self.load()

    def load(self):
        try:
            with open(self.filename, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    try:
                        emp = build_employee(row)
                        self.employees[emp.emp_id] = emp
                    except InvalidEmployeeError as e:
                        print(f"Skipped bad record {row.get('emp_id')}: {e}")
        except FileNotFoundError:
            pass        # first run: no data file yet, start with no employees
        except OSError as e:
            print(f"Could not read file: {e}")

    def save(self):
        try:
            with open(self.filename, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=FIELDS)
                writer.writeheader()
                for emp in self.employees.values():
                    writer.writerow(emp.to_row())
        except OSError as e:
            print(f"Could not save file: {e}")

    def add(self, emp):
        if emp.emp_id in self.employees:
            raise InvalidEmployeeError(f"ID {emp.emp_id} already exists.")
        self.employees[emp.emp_id] = emp
        self.save()

    def get(self, emp_id):
        emp = self.employees.get(str(emp_id).strip().upper())
        if emp is None:
            raise InvalidEmployeeError(f"No employee with ID {emp_id}.")
        return emp

    def remove(self, emp_id):
        emp = self.get(emp_id)
        del self.employees[emp.emp_id]
        self.save()

    def update_pay(self, emp_id, new_pay):
        self.get(emp_id).basic_pay = new_pay   # setter validates
        self.save()

    def total_payroll(self):
        return sum(e.net_salary for e in self.employees.values())


# ---------------------------------------------------------------- CLI
def ask_new_employee():
    print("Types: 1) FullTime  2) Manager  3) PartTime  4) Contract")
    choice = input("Choose type: ").strip()
    emp_id = input("Employee ID: ")
    name = input("Name: ")
    dept = input("Department: ")
    if choice == "3":
        return PartTimeEmployee(emp_id, name, dept,
                                input("Hourly rate: "), input("Hours worked: "))
    pay = input("Monthly basic pay: ")
    if choice == "1":
        return FullTimeEmployee(emp_id, name, dept, pay)
    if choice == "2":
        return Manager(emp_id, name, dept, pay, input("Bonus: "))
    if choice == "4":
        return ContractEmployee(emp_id, name, dept, pay)
    raise InvalidEmployeeError("Invalid employee type choice.")


MENU = """
===== PAYROLL SYSTEM =====
1. Add employee
2. View all employees
3. View payslip
4. Update basic pay
5. Remove employee
6. Total payroll cost
0. Exit"""


def main():
    pm = PayrollManager()
    while True:
        print(MENU)
        choice = input("Select: ").strip()
        try:
            if choice == "1":
                pm.add(ask_new_employee())
                print("Employee added.")
            elif choice == "2":
                if not pm.employees:
                    print("No employees yet.")
                for e in pm.employees.values():
                    print(e)
            elif choice == "3":
                print(pm.get(input("Employee ID: ")).payslip())
            elif choice == "4":
                pm.update_pay(input("Employee ID: "), input("New basic pay: "))
                print("Updated.")
            elif choice == "5":
                pm.remove(input("Employee ID: "))
                print("Removed.")
            elif choice == "6":
                print(f"Total net payroll: {pm.total_payroll():,.2f}")
            elif choice == "0":
                print("Goodbye!")
                break
            else:
                print("Invalid option.")
        except InvalidEmployeeError as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    main()
