from __future__ import annotations

import tkinter as tk
from datetime import date
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .core import DATE_FORMAT, Expense, ExpenseBook, ValidationError, parse_date


DEFAULT_DATA_FILE = Path("expenses.json")


class ExpenseTrackerApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Трекер расходов")
        self.geometry("920x620")
        self.minsize(760, 520)

        self.book = ExpenseBook()
        self.filtered_expenses: list[Expense] = []

        self.amount_var = tk.StringVar()
        self.category_var = tk.StringVar()
        self.date_var = tk.StringVar(value=date.today().strftime(DATE_FORMAT))
        self.filter_category_var = tk.StringVar()
        self.start_date_var = tk.StringVar()
        self.end_date_var = tk.StringVar()
        self.total_var = tk.StringVar(value="Итого: 0.00")
        self.status_var = tk.StringVar(value="Готово")

        self._build_ui()
        self._refresh_table()

    def _build_ui(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        form = ttk.LabelFrame(self, text="Добавить расход", padding=12)
        form.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 6))
        for index in range(7):
            form.columnconfigure(index, weight=1 if index in {1, 3, 5} else 0)

        ttk.Label(form, text="Сумма").grid(row=0, column=0, sticky="w", padx=(0, 6))
        ttk.Entry(form, textvariable=self.amount_var, width=14).grid(
            row=0, column=1, sticky="ew", padx=(0, 12)
        )

        ttk.Label(form, text="Категория").grid(row=0, column=2, sticky="w", padx=(0, 6))
        ttk.Entry(form, textvariable=self.category_var, width=20).grid(
            row=0, column=3, sticky="ew", padx=(0, 12)
        )

        ttk.Label(form, text="Дата").grid(row=0, column=4, sticky="w", padx=(0, 6))
        ttk.Entry(form, textvariable=self.date_var, width=14).grid(
            row=0, column=5, sticky="ew", padx=(0, 12)
        )

        ttk.Button(form, text="Добавить расход", command=self._add_expense).grid(
            row=0, column=6, sticky="ew"
        )

        content = ttk.Frame(self, padding=(12, 6))
        content.grid(row=1, column=0, sticky="nsew")
        content.columnconfigure(0, weight=1)
        content.rowconfigure(1, weight=1)

        filters = ttk.LabelFrame(content, text="Фильтры и сумма за период", padding=12)
        filters.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        for index in range(9):
            filters.columnconfigure(index, weight=1 if index in {1, 3, 5} else 0)

        ttk.Label(filters, text="Категория").grid(row=0, column=0, sticky="w", padx=(0, 6))
        self.filter_category_combo = ttk.Combobox(
            filters,
            textvariable=self.filter_category_var,
            values=[],
            width=20,
        )
        self.filter_category_combo.grid(row=0, column=1, sticky="ew", padx=(0, 12))

        ttk.Label(filters, text="С").grid(row=0, column=2, sticky="w", padx=(0, 6))
        ttk.Entry(filters, textvariable=self.start_date_var, width=14).grid(
            row=0, column=3, sticky="ew", padx=(0, 12)
        )

        ttk.Label(filters, text="По").grid(row=0, column=4, sticky="w", padx=(0, 6))
        ttk.Entry(filters, textvariable=self.end_date_var, width=14).grid(
            row=0, column=5, sticky="ew", padx=(0, 12)
        )

        ttk.Button(filters, text="Применить", command=self._refresh_table).grid(
            row=0, column=6, sticky="ew", padx=(0, 6)
        )
        ttk.Button(filters, text="Сбросить", command=self._reset_filters).grid(
            row=0, column=7, sticky="ew", padx=(0, 12)
        )
        ttk.Label(filters, textvariable=self.total_var, font=("", 10, "bold")).grid(
            row=0, column=8, sticky="e"
        )

        table_frame = ttk.Frame(content)
        table_frame.grid(row=1, column=0, sticky="nsew")
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)

        columns = ("date", "category", "amount")
        self.table = ttk.Treeview(table_frame, columns=columns, show="headings")
        self.table.heading("date", text="Дата")
        self.table.heading("category", text="Категория")
        self.table.heading("amount", text="Сумма")
        self.table.column("date", width=130, anchor="center")
        self.table.column("category", width=360)
        self.table.column("amount", width=130, anchor="e")
        self.table.grid(row=0, column=0, sticky="nsew")

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.table.configure(yscrollcommand=scrollbar.set)

        actions = ttk.Frame(self, padding=(12, 6, 12, 12))
        actions.grid(row=2, column=0, sticky="ew")
        actions.columnconfigure(4, weight=1)

        ttk.Button(actions, text="Сохранить JSON", command=self._save_json).grid(
            row=0, column=0, padx=(0, 8)
        )
        ttk.Button(actions, text="Загрузить JSON", command=self._load_json).grid(
            row=0, column=1, padx=(0, 8)
        )
        ttk.Button(actions, text="Удалить выбранное", command=self._delete_selected_expense).grid(
            row=0, column=2, padx=(0, 8)
        )
        ttk.Button(actions, text="Очистить", command=self._clear_expenses).grid(
            row=0, column=3, padx=(0, 8)
        )
        ttk.Label(actions, textvariable=self.status_var).grid(row=0, column=4, sticky="e")

        self.bind("<Return>", lambda _event: self._add_expense())

    def _add_expense(self) -> None:
        try:
            expense = self.book.add(
                self.amount_var.get(),
                self.category_var.get(),
                self.date_var.get(),
            )
        except ValidationError as exc:
            messagebox.showerror("Ошибка ввода", str(exc))
            return

        self.amount_var.set("")
        self.category_var.set(expense.category)
        self.status_var.set("Расход добавлен")
        self._refresh_categories()
        self._refresh_table()

    def _filter_dates(self) -> tuple[date | None, date | None]:
        start_date = self._optional_date(self.start_date_var.get(), "Дата начала")
        end_date = self._optional_date(self.end_date_var.get(), "Дата окончания")
        if start_date and end_date and start_date > end_date:
            raise ValidationError("Дата начала не может быть позже даты окончания")
        return start_date, end_date

    def _optional_date(self, value: str, label: str) -> date | None:
        if not value.strip():
            return None
        try:
            return parse_date(value)
        except ValidationError as exc:
            raise ValidationError(f"{label}: {exc}") from exc

    def _refresh_table(self) -> None:
        try:
            start_date, end_date = self._filter_dates()
        except ValidationError as exc:
            messagebox.showerror("Ошибка фильтра", str(exc))
            return

        category = self.filter_category_var.get()
        self.filtered_expenses = self.book.filter(
            category=category,
            start_date=start_date,
            end_date=end_date,
        )

        for item in self.table.get_children():
            self.table.delete(item)

        for expense in self.filtered_expenses:
            self.table.insert(
                "",
                "end",
                values=(
                    expense.date.strftime(DATE_FORMAT),
                    expense.category,
                    f"{expense.amount:.2f}",
                ),
            )

        total = self.book.total(
            category=category,
            start_date=start_date,
            end_date=end_date,
        )
        self.total_var.set(f"Итого: {total:.2f}")
        self.status_var.set(f"Показано записей: {len(self.filtered_expenses)}")

    def _refresh_categories(self) -> None:
        self.filter_category_combo.configure(values=self.book.categories())

    def _reset_filters(self) -> None:
        self.filter_category_var.set("")
        self.start_date_var.set("")
        self.end_date_var.set("")
        self._refresh_table()

    def _save_json(self) -> None:
        path = filedialog.asksaveasfilename(
            title="Сохранить расходы",
            defaultextension=".json",
            initialfile=DEFAULT_DATA_FILE.name,
            filetypes=(("JSON-файлы", "*.json"), ("Все файлы", "*.*")),
        )
        if not path:
            return

        try:
            self.book.save_json(path)
        except OSError as exc:
            messagebox.showerror("Ошибка сохранения", str(exc))
            return

        self.status_var.set(f"Сохранено в {Path(path).name}")

    def _load_json(self) -> None:
        path = filedialog.askopenfilename(
            title="Загрузить расходы",
            filetypes=(("JSON-файлы", "*.json"), ("Все файлы", "*.*")),
        )
        if not path:
            return

        try:
            self.book = ExpenseBook.load_json(path)
        except (OSError, ValidationError) as exc:
            messagebox.showerror("Ошибка загрузки", str(exc))
            return

        self._refresh_categories()
        self._refresh_table()
        self.status_var.set(f"Загружено из {Path(path).name}")

    def _delete_selected_expense(self) -> None:
        selected = self.table.selection()
        if not selected:
            messagebox.showinfo("Удаление", "Сначала выберите запись в таблице")
            return

        index = self.table.index(selected[0])
        expense = self.filtered_expenses[index]
        self.book.remove(expense)
        self._refresh_categories()
        self._refresh_table()
        self.status_var.set("Запись удалена")

    def _clear_expenses(self) -> None:
        if not self.book.expenses:
            return
        if not messagebox.askyesno("Очистить расходы", "Удалить все записи из таблицы?"):
            return
        self.book.clear()
        self._refresh_categories()
        self._refresh_table()
        self.status_var.set("Все записи очищены")


def main() -> None:
    app = ExpenseTrackerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
