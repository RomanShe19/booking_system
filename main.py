import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
from typing import Optional

from backend import (
    create_tables,
    create_user,
    get_user_by_id,
    get_all_users,
    update_user,
    delete_user,
    create_table_record,
    get_table_by_id,
    get_all_tables,
    update_table,
    delete_table,
    create_booking,
    get_booking_by_id,
    get_all_bookings,
    update_booking,
    delete_booking,
    check_table_availability,
)
from models.user import User
from models.tables import Table
from models.booking import Booking


class BookingApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Система бронирования ресторана")
        self.geometry("900x600")

        # Создаём таблицы в БД при старте
        try:
            create_tables()
        except Exception as e:
            messagebox.showerror("Ошибка БД", f"Ошибка инициализации базы данных:\n{e}")

        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True)

        self.users_tab = ttk.Frame(notebook)
        self.tables_tab = ttk.Frame(notebook)
        self.bookings_tab = ttk.Frame(notebook)
        self.availability_tab = ttk.Frame(notebook)

        notebook.add(self.users_tab, text="Пользователи")
        notebook.add(self.tables_tab, text="Столы")
        notebook.add(self.bookings_tab, text="Бронирования")
        notebook.add(self.availability_tab, text="Доступность")

        self._build_users_tab()
        self._build_tables_tab()
        self._build_bookings_tab()
        self._build_availability_tab()

    # ---------- Users tab ----------

    def _build_users_tab(self) -> None:
        frame_form = ttk.LabelFrame(self.users_tab, text="Данные пользователя")
        frame_form.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)

        ttk.Label(frame_form, text="ID:").grid(row=0, column=0, sticky="e", pady=2)
        ttk.Label(frame_form, text="ФИО:").grid(row=1, column=0, sticky="e", pady=2)
        ttk.Label(frame_form, text="Email:").grid(row=2, column=0, sticky="e", pady=2)
        ttk.Label(frame_form, text="Телефон:").grid(row=3, column=0, sticky="e", pady=2)
        ttk.Label(frame_form, text="Пароль (hash):").grid(row=4, column=0, sticky="e", pady=2)

        self.user_id_var = tk.StringVar()
        self.user_name_var = tk.StringVar()
        self.user_email_var = tk.StringVar()
        self.user_phone_var = tk.StringVar()
        self.user_password_var = tk.StringVar()

        ttk.Entry(frame_form, textvariable=self.user_id_var).grid(row=0, column=1, pady=2)
        ttk.Entry(frame_form, textvariable=self.user_name_var).grid(row=1, column=1, pady=2)
        ttk.Entry(frame_form, textvariable=self.user_email_var).grid(row=2, column=1, pady=2)
        ttk.Entry(frame_form, textvariable=self.user_phone_var).grid(row=3, column=1, pady=2)
        ttk.Entry(frame_form, textvariable=self.user_password_var, show="*").grid(row=4, column=1, pady=2)

        frame_buttons = ttk.Frame(frame_form)
        frame_buttons.grid(row=5, column=0, columnspan=2, pady=10)

        ttk.Button(frame_buttons, text="Создать", command=self._on_create_user).grid(row=0, column=0, padx=3)
        ttk.Button(frame_buttons, text="Обновить", command=self._on_update_user).grid(row=0, column=1, padx=3)
        ttk.Button(frame_buttons, text="Удалить", command=self._on_delete_user).grid(row=0, column=2, padx=3)

        frame_list = ttk.LabelFrame(self.users_tab, text="Список пользователей")
        frame_list.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)

        columns = ("id", "full_name", "email", "phone", "is_active", "role")
        self.users_tree = ttk.Treeview(frame_list, columns=columns, show="headings")
        for col in columns:
            self.users_tree.heading(col, text=col)
            self.users_tree.column(col, width=120)
        self.users_tree.pack(fill=tk.BOTH, expand=True)
        self.users_tree.bind("<<TreeviewSelect>>", self._on_user_row_select)

        ttk.Button(frame_list, text="Обновить", command=self._refresh_users).pack(pady=5)
        self._refresh_users()

    def _on_create_user(self) -> None:
        try:
            user = User(
                full_name=self.user_name_var.get(),
                email=self.user_email_var.get(),
                phone=self.user_phone_var.get() or None,
                password_hash=self.user_password_var.get(),
            )
            user_id = create_user(user)
            if user_id:
                self.user_id_var.set(str(user_id))
                messagebox.showinfo("Успех", f"Пользователь создан, ID = {user_id}")
            else:
                messagebox.showerror("Ошибка", "Не удалось создать пользователя")
            self._refresh_users()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def _on_user_row_select(self, event=None) -> None:
        """Заполнить форму по выбранной строке в таблице пользователей."""
        selection = self.users_tree.selection()
        if not selection:
            return
        item = self.users_tree.item(selection[0])
        values = item.get("values", [])
        if not values:
            return
        # Порядок колонок: ("id", "full_name", "email", "phone", "is_active", "role")
        self.user_id_var.set(str(values[0]))
        self.user_name_var.set(values[1])
        self.user_email_var.set(values[2])
        self.user_phone_var.set(values[3] or "")

    def _on_update_user(self) -> None:
        try:
            if not self.user_id_var.get():
                messagebox.showwarning("Внимание", "Введите ID пользователя")
                return
            data = {
                "full_name": self.user_name_var.get(),
                "email": self.user_email_var.get(),
                "phone": self.user_phone_var.get() or None,
                "password_hash": self.user_password_var.get(),
            }
            updated = update_user(int(self.user_id_var.get()), data)
            messagebox.showinfo("Результат", f"Обновлено строк: {updated}")
            self._refresh_users()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def _on_delete_user(self) -> None:
        try:
            if not self.user_id_var.get():
                messagebox.showwarning("Внимание", "Введите ID пользователя")
                return
            deleted = delete_user(int(self.user_id_var.get()))
            messagebox.showinfo("Результат", f"Удалено строк: {deleted}")
            self._refresh_users()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def _refresh_users(self) -> None:
        for row in self.users_tree.get_children():
            self.users_tree.delete(row)
        try:
            users = get_all_users()
            for u in users:
                self.users_tree.insert(
                    "", tk.END,
                    values=(u.id, u.full_name, u.email, u.phone, u.is_active, u.role),
                )
            # Обновляем комбобокс пользователей в форме бронирования
            self._refresh_booking_user_combo()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    # ---------- Tables tab ----------

    def _build_tables_tab(self) -> None:
        frame_form = ttk.LabelFrame(self.tables_tab, text="Данные стола")
        frame_form.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)

        ttk.Label(frame_form, text="ID:").grid(row=0, column=0, sticky="e", pady=2)
        ttk.Label(frame_form, text="Номер:").grid(row=1, column=0, sticky="e", pady=2)
        ttk.Label(frame_form, text="Мест:").grid(row=2, column=0, sticky="e", pady=2)
        ttk.Label(frame_form, text="Локация:").grid(row=3, column=0, sticky="e", pady=2)
        ttk.Label(frame_form, text="Описание:").grid(row=4, column=0, sticky="e", pady=2)

        self.table_id_var = tk.StringVar()
        self.table_number_var = tk.StringVar()
        self.table_seats_var = tk.StringVar(value="2")
        self.table_location_var = tk.StringVar(value="main_hall")
        self.table_description_var = tk.StringVar()

        ttk.Entry(frame_form, textvariable=self.table_id_var).grid(row=0, column=1, pady=2)
        ttk.Entry(frame_form, textvariable=self.table_number_var).grid(row=1, column=1, pady=2)
        ttk.Entry(frame_form, textvariable=self.table_seats_var).grid(row=2, column=1, pady=2)
        ttk.Entry(frame_form, textvariable=self.table_location_var).grid(row=3, column=1, pady=2)
        ttk.Entry(frame_form, textvariable=self.table_description_var).grid(row=4, column=1, pady=2)

        frame_buttons = ttk.Frame(frame_form)
        frame_buttons.grid(row=5, column=0, columnspan=2, pady=10)

        ttk.Button(frame_buttons, text="Создать", command=self._on_create_table).grid(row=0, column=0, padx=3)
        ttk.Button(frame_buttons, text="Обновить", command=self._on_update_table).grid(row=0, column=1, padx=3)
        ttk.Button(frame_buttons, text="Удалить", command=self._on_delete_table).grid(row=0, column=2, padx=3)

        frame_list = ttk.LabelFrame(self.tables_tab, text="Список столов")
        frame_list.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)

        columns = ("id", "number", "seats", "location", "is_active", "description")
        self.tables_tree = ttk.Treeview(frame_list, columns=columns, show="headings")
        for col in columns:
            self.tables_tree.heading(col, text=col)
            self.tables_tree.column(col, width=110)
        self.tables_tree.pack(fill=tk.BOTH, expand=True)
        self.tables_tree.bind("<<TreeviewSelect>>", self._on_table_row_select)

        ttk.Button(frame_list, text="Обновить", command=self._refresh_tables).pack(pady=5)
        self._refresh_tables()

    def _on_create_table(self) -> None:
        try:
            table = Table(
                number=int(self.table_number_var.get() or 0),
                seats=int(self.table_seats_var.get() or 2),
                location=self.table_location_var.get(),
                description=self.table_description_var.get() or None,
            )
            table_id = create_table_record(table)
            if table_id:
                self.table_id_var.set(str(table_id))
                messagebox.showinfo("Успех", f"Стол создан, ID = {table_id}")
            else:
                messagebox.showerror("Ошибка", "Не удалось создать стол")
            self._refresh_tables()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def _on_table_row_select(self, event=None) -> None:
        """Заполнить форму по выбранной строке в таблице столов."""
        selection = self.tables_tree.selection()
        if not selection:
            return
        item = self.tables_tree.item(selection[0])
        values = item.get("values", [])
        if not values:
            return
        # Порядок колонок: ("id", "number", "seats", "location", "is_active", "description")
        self.table_id_var.set(str(values[0]))
        self.table_number_var.set(str(values[1]))
        self.table_seats_var.set(str(values[2]))
        self.table_location_var.set(values[3])
        self.table_description_var.set(values[5] or "")

    def _on_update_table(self) -> None:
        try:
            if not self.table_id_var.get():
                messagebox.showwarning("Внимание", "Введите ID стола")
                return
            data = {
                "number": int(self.table_number_var.get() or 0),
                "seats": int(self.table_seats_var.get() or 2),
                "location": self.table_location_var.get(),
                "description": self.table_description_var.get() or None,
            }
            updated = update_table(int(self.table_id_var.get()), data)
            messagebox.showinfo("Результат", f"Обновлено строк: {updated}")
            self._refresh_tables()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def _on_delete_table(self) -> None:
        try:
            if not self.table_id_var.get():
                messagebox.showwarning("Внимание", "Введите ID стола")
                return
            deleted = delete_table(int(self.table_id_var.get()))
            messagebox.showinfo("Результат", f"Удалено строк: {deleted}")
            self._refresh_tables()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def _refresh_tables(self) -> None:
        for row in self.tables_tree.get_children():
            self.tables_tree.delete(row)
        try:
            tables = get_all_tables()
            for t in tables:
                self.tables_tree.insert(
                    "", tk.END,
                    values=(t.id, t.number, t.seats, t.location, t.is_active, t.description),
                )
            # Обновляем комбобокс столов в форме бронирования
            self._refresh_booking_table_combo()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    # ---------- Bookings tab ----------

    def _build_bookings_tab(self) -> None:
        frame_form = ttk.LabelFrame(self.bookings_tab, text="Данные бронирования")
        frame_form.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)

        labels = [
            "ID:", "ID пользователя:", "ID стола:",
            "Начало (ГГГГ-ММ-ДД ЧЧ:ММ):",
            "Окончание (ГГГГ-ММ-ДД ЧЧ:ММ):",
            "Количество гостей:", "Статус:", "Комментарий:",
        ]
        for i, text in enumerate(labels):
            ttk.Label(frame_form, text=text).grid(row=i, column=0, sticky="e", pady=2)

        self.booking_id_var = tk.StringVar()
        self.booking_user_id_var = tk.StringVar()
        self.booking_table_id_var = tk.StringVar()
        self.booking_start_var = tk.StringVar()
        self.booking_end_var = tk.StringVar()
        self.booking_guests_var = tk.StringVar(value="1")
        self.booking_status_var = tk.StringVar(value="pending")
        self.booking_comment_var = tk.StringVar()

        now = datetime.now().replace(second=0, microsecond=0)
        self.booking_start_var.set(now.strftime("%Y-%m-%d %H:%M"))
        self.booking_end_var.set((now + timedelta(hours=2)).strftime("%Y-%m-%d %H:%M"))

        ttk.Entry(frame_form, textvariable=self.booking_id_var).grid(row=0, column=1, pady=2)

        # Выпадающий список пользователей
        self.booking_user_combo_var = tk.StringVar()
        self.booking_user_combo = ttk.Combobox(
            frame_form,
            textvariable=self.booking_user_combo_var,
            state="readonly",
            width=30,
        )
        self.booking_user_combo.grid(row=1, column=1, pady=2)

        # Выпадающий список столов
        self.booking_table_combo_var = tk.StringVar()
        self.booking_table_combo = ttk.Combobox(
            frame_form,
            textvariable=self.booking_table_combo_var,
            state="readonly",
            width=30,
        )
        self.booking_table_combo.grid(row=2, column=1, pady=2)
        ttk.Entry(frame_form, textvariable=self.booking_start_var).grid(row=3, column=1, pady=2)
        ttk.Entry(frame_form, textvariable=self.booking_end_var).grid(row=4, column=1, pady=2)
        ttk.Entry(frame_form, textvariable=self.booking_guests_var).grid(row=5, column=1, pady=2)
        ttk.Entry(frame_form, textvariable=self.booking_status_var).grid(row=6, column=1, pady=2)
        ttk.Entry(frame_form, textvariable=self.booking_comment_var).grid(row=7, column=1, pady=2)

        frame_buttons = ttk.Frame(frame_form)
        frame_buttons.grid(row=8, column=0, columnspan=2, pady=10)

        ttk.Button(frame_buttons, text="Создать", command=self._on_create_booking).grid(row=0, column=0, padx=3)
        ttk.Button(frame_buttons, text="Обновить", command=self._on_update_booking).grid(row=0, column=1, padx=3)
        ttk.Button(frame_buttons, text="Удалить", command=self._on_delete_booking).grid(row=0, column=2, padx=3)

        frame_list = ttk.LabelFrame(self.bookings_tab, text="Список бронирований")
        frame_list.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)

        columns = ("id", "user_id", "table_id", "start_time", "end_time", "guests_count", "status", "comment")
        self.bookings_tree = ttk.Treeview(frame_list, columns=columns, show="headings")
        for col in columns:
            self.bookings_tree.heading(col, text=col)
            self.bookings_tree.column(col, width=110)
        self.bookings_tree.pack(fill=tk.BOTH, expand=True)
        self.bookings_tree.bind("<<TreeviewSelect>>", self._on_booking_row_select)

        ttk.Button(frame_list, text="Обновить", command=self._refresh_bookings).pack(pady=5)
        # Загрузить значения для комбобоксов и список бронирований
        self._refresh_booking_user_combo()
        self._refresh_booking_table_combo()
        self._refresh_bookings()

    def _parse_dt(self, value: str) -> datetime:
        """
        Разбор даты/времени из строки в формате "ГГГГ-ММ-ДД ЧЧ:ММ".
        При неверном формате выбрасывает понятную ошибку для пользователя.
        """
        text = value.strip()
        try:
            return datetime.strptime(text, "%Y-%m-%d %H:%M")
        except ValueError:
            raise ValueError(
                'Неверный формат даты/времени. Используйте формат "ГГГГ-ММ-ДД ЧЧ:ММ", '
                'например: 2025-11-26 19:30'
            )

    def _on_create_booking(self) -> None:
        try:
            # Получаем ID пользователя и стола из комбобоксов
            user_id = self._get_selected_user_id_from_combo()
            table_id = self._get_selected_table_id_from_combo()
            if user_id is None or table_id is None:
                messagebox.showwarning("Внимание", "Выберите пользователя и стол")
                return

            booking = Booking(
                user_id=user_id,
                table_id=table_id,
                start_time=self._parse_dt(self.booking_start_var.get()),
                end_time=self._parse_dt(self.booking_end_var.get()),
                guests_count=int(self.booking_guests_var.get() or 1),
                status=self.booking_status_var.get() or "pending",
                comment=self.booking_comment_var.get() or None,
            )
            booking_id = create_booking(booking)
            if booking_id:
                self.booking_id_var.set(str(booking_id))
                messagebox.showinfo("Успех", f"Бронирование создано, ID = {booking_id}")
            else:
                messagebox.showerror("Ошибка", "Не удалось создать бронирование")
            self._refresh_bookings()
        except ValueError as e:
            msg = str(e)
            # Понятные тексты ошибок для пользователя
            if "Стол уже забронирован" in msg:
                messagebox.showwarning("Бронирование отклонено", msg)
            elif "Неверный формат даты/времени" in msg:
                messagebox.showwarning("Неверная дата/время", msg)
            else:
                messagebox.showwarning("Ошибка ввода", msg)
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def _on_load_booking(self) -> None:
        try:
            if not self.booking_id_var.get():
                messagebox.showwarning("Внимание", "Введите ID бронирования")
                return
            booking = get_booking_by_id(int(self.booking_id_var.get()))
            if not booking:
                messagebox.showinfo("Не найдено", "Бронирование не найдено")
                return
            self.booking_user_id_var.set(str(booking.user_id))
            self.booking_table_id_var.set(str(booking.table_id))
            self.booking_start_var.set(booking.start_time.strftime("%Y-%m-%d %H:%M"))
            self.booking_end_var.set(booking.end_time.strftime("%Y-%m-%d %H:%M"))
            self.booking_guests_var.set(str(booking.guests_count))
            self.booking_status_var.set(booking.status)
            self.booking_comment_var.set(booking.comment or "")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def _on_update_booking(self) -> None:
        try:
            if not self.booking_id_var.get():
                messagebox.showwarning("Внимание", "Введите ID бронирования")
                return
            user_id = self._get_selected_user_id_from_combo()
            table_id = self._get_selected_table_id_from_combo()
            if user_id is None or table_id is None:
                messagebox.showwarning("Внимание", "Выберите пользователя и стол")
                return
            data = {
                "user_id": user_id,
                "table_id": table_id,
                "start_time": self._parse_dt(self.booking_start_var.get()),
                "end_time": self._parse_dt(self.booking_end_var.get()),
                "guests_count": int(self.booking_guests_var.get() or 1),
                "status": self.booking_status_var.get() or "pending",
                "comment": self.booking_comment_var.get() or None,
            }
            updated = update_booking(int(self.booking_id_var.get()), data)
            messagebox.showinfo("Результат", f"Обновлено строк: {updated}")
            self._refresh_bookings()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def _on_delete_booking(self) -> None:
        try:
            if not self.booking_id_var.get():
                messagebox.showwarning("Внимание", "Введите ID бронирования")
                return
            deleted = delete_booking(int(self.booking_id_var.get()))
            messagebox.showinfo("Результат", f"Удалено строк: {deleted}")
            self._refresh_bookings()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def _refresh_bookings(self) -> None:
        for row in self.bookings_tree.get_children():
            self.bookings_tree.delete(row)
        try:
            for b in get_all_bookings():
                self.bookings_tree.insert(
                    "", tk.END,
                    values=(
                        b.id,
                        b.user_id,
                        b.table_id,
                        b.start_time,
                        b.end_time,
                        b.guests_count,
                        b.status,
                        b.comment,
                    ),
                )
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _on_booking_row_select(self, event=None) -> None:
        """Заполнить форму по выбранной строке в таблице бронирований."""
        selection = self.bookings_tree.selection()
        if not selection:
            return
        item = self.bookings_tree.item(selection[0])
        values = item.get("values", [])
        if not values:
            return
        # Порядок колонок: ("id", "user_id", "table_id", "start_time", "end_time", "guests_count", "status", "comment")
        self.booking_id_var.set(str(values[0]))
        self.booking_user_id_var.set(str(values[1]))
        self.booking_table_id_var.set(str(values[2]))
        self.booking_start_var.set(str(values[3]))
        self.booking_end_var.set(str(values[4]))
        self.booking_guests_var.set(str(values[5]))
        self.booking_status_var.set(str(values[6]))
        self.booking_comment_var.set(values[7] or "")

        # Также обновим выбранные значения комбобоксов пользователя и стола
        try:
            user_display = next(
                (opt for opt in self.booking_user_combo["values"] if opt.startswith(f"{values[1]} ")),
                ""
            )
            table_display = next(
                (opt for opt in self.booking_table_combo["values"] if opt.startswith(f"{values[2]} ")),
                ""
            )
            if user_display:
                self.booking_user_combo_var.set(user_display)
            if table_display:
                self.booking_table_combo_var.set(table_display)
        except Exception:
            pass

    # ---------- Вспомогательные методы для комбобоксов ----------

    def _refresh_booking_user_combo(self) -> None:
        """Обновить список пользователей в комбобоксе бронирования."""
        try:
            users = get_all_users()
            values = [f"{u.id} - {u.full_name} ({u.email})" for u in users]
            self.booking_user_combo["values"] = values
        except Exception:
            self.booking_user_combo["values"] = []

    def _refresh_booking_table_combo(self) -> None:
        """Обновить список столов в комбобоксе бронирования."""
        try:
            tables = get_all_tables()
            values = [f"{t.id} - стол #{t.number} ({t.location})" for t in tables]
            self.booking_table_combo["values"] = values
        except Exception:
            self.booking_table_combo["values"] = []

    def _get_selected_user_id_from_combo(self) -> Optional[int]:
        value = self.booking_user_combo_var.get().strip()
        if not value:
            return None
        try:
            return int(value.split(" ", 1)[0])
        except Exception:
            return None

    def _get_selected_table_id_from_combo(self) -> Optional[int]:
        value = self.booking_table_combo_var.get().strip()
        if not value:
            return None
        try:
            return int(value.split(" ", 1)[0])
        except Exception:
            return None

    # ---------- Availability tab ----------

    def _build_availability_tab(self) -> None:
        frame = ttk.LabelFrame(self.availability_tab, text="Проверка доступности стола")
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        ttk.Label(frame, text="ID стола:").grid(row=0, column=0, sticky="e", pady=5)
        ttk.Label(frame, text="Начало (ГГГГ-ММ-ДД ЧЧ:ММ):").grid(row=1, column=0, sticky="e", pady=5)
        ttk.Label(frame, text="Окончание (ГГГГ-ММ-ДД ЧЧ:ММ):").grid(row=2, column=0, sticky="e", pady=5)

        self.av_table_id_var = tk.StringVar()
        self.av_start_var = tk.StringVar()
        self.av_end_var = tk.StringVar()

        now = datetime.now().replace(second=0, microsecond=0)
        self.av_start_var.set(now.strftime("%Y-%m-%d %H:%M"))
        self.av_end_var.set((now + timedelta(hours=2)).strftime("%Y-%m-%d %H:%M"))

        ttk.Entry(frame, textvariable=self.av_table_id_var).grid(row=0, column=1, pady=5)
        ttk.Entry(frame, textvariable=self.av_start_var).grid(row=1, column=1, pady=5)
        ttk.Entry(frame, textvariable=self.av_end_var).grid(row=2, column=1, pady=5)

        ttk.Button(frame, text="Проверить", command=self._on_check_availability).grid(row=3, column=0, columnspan=2, pady=10)

        self.av_result_label = ttk.Label(frame, text="", font=("Segoe UI", 11, "bold"))
        self.av_result_label.grid(row=4, column=0, columnspan=2, pady=10)

    def _on_check_availability(self) -> None:
        try:
            table_id = int(self.av_table_id_var.get())
            start = self._parse_dt(self.av_start_var.get())
            end = self._parse_dt(self.av_end_var.get())
            available = check_table_availability(table_id, start, end)
            if available:
                self.av_result_label.config(text="Стол СВОБОДЕН ✅", foreground="green")
            else:
                self.av_result_label.config(text="Стол ЗАНЯТ ❌", foreground="red")
        except ValueError as e:
            msg = str(e)
            if "Неверный формат даты/времени" in msg:
                messagebox.showwarning("Неверная дата/время", msg)
            else:
                messagebox.showwarning("Ошибка ввода", msg)
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))


if __name__ == "__main__":
    app = BookingApp()
    app.mainloop()

