import tkinter as tk
from tkinter import ttk, messagebox
import psycopg2
from db_config import DB_CONFIG


APP_BG = "#FFFFFF"
SECOND_BG = "#7FFF00"
ACCENT_BG = "#00FA9A"

FONT_MAIN = ("Times New Roman", 12)
FONT_TITLE = ("Times New Roman", 16, "bold")

def get_connection():
    conn = psycopg2.connect(
        host=DB_CONFIG["host"],
        port=DB_CONFIG["port"],
        dbname=DB_CONFIG["dbname"],
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"],
    )
    # У многих готовых БД кодировка по умолчанию не UTF-8 (часто WIN1251),
    # поэтому явно выставляем client_encoding, чтобы psycopg2 корректно декодировал строки.
    try:
        conn.set_client_encoding("WIN1251")
    except Exception:
        # Если такая кодировка не поддерживается сервером, оставляем стандартную.
        pass
    return conn

def hash_password(p):
    return p

current_user_id = None
current_login = None
current_role = "guest"  # guest, client, manager, admin

root = tk.Tk()
root.title("Легкий шаг - АРМ")
root.configure(bg=APP_BG)
root.geometry("1000x650")

try:
    root.iconbitmap(default="icon.ico")
except Exception:
    pass

main_frame = tk.Frame(root, bg=APP_BG)
main_frame.pack(fill="both", expand=True)

# Логотип приложения (если файл существует рядом с программой)
app_logo = None
try:
    app_logo = tk.PhotoImage(file="logo.png")
except Exception:
    app_logo = None

products_tree = None
orders_tree = None
order_items_tree = None
search_entry = None
brand_entry = None
min_price_entry = None
max_price_entry = None
size_entry = None
sort_var = None

def clear_main_frame():
    children = main_frame.winfo_children()
    i = 0
    while i < len(children):
        children[i].destroy()
        i = i + 1

def set_guest():
    global current_user_id, current_login, current_role
    current_user_id = None
    current_login = None
    current_role = "guest"

def set_user(user_id, login, role_name):
    global current_user_id, current_login, current_role
    current_user_id = user_id
    current_login = login
    if role_name == "Менеджер":
        current_role = "manager"
    elif role_name == "Администратор":
        current_role = "admin"
    else:
        current_role = "client"

def show_login_screen():
    clear_main_frame()

    title = tk.Label(main_frame, text="Вход в систему", font=FONT_TITLE, bg=APP_BG)
    # Фрейм для логотипа и заголовка
    header_frame = tk.Frame(main_frame, bg=APP_BG)
    header_frame.pack(pady=15)

    if app_logo is not None:
        logo_label = tk.Label(header_frame, image=app_logo, bg=APP_BG)
        logo_label.pack(side="top", pady=(0, 5))

    title = tk.Label(header_frame, text="Вход в систему", font=FONT_TITLE, bg=APP_BG)
    title.pack(side="top")

    form = tk.Frame(main_frame, bg=APP_BG)
    form.pack(pady=10)

    tk.Label(form, text="Логин:", font=FONT_MAIN, bg=APP_BG).grid(row=0, column=0, sticky="e", padx=5, pady=5)
    tk.Label(form, text="Пароль:", font=FONT_MAIN, bg=APP_BG).grid(row=1, column=0, sticky="e", padx=5, pady=5)

    login_entry = tk.Entry(form, font=FONT_MAIN)
    pass_entry = tk.Entry(form, show="*", font=FONT_MAIN)

    login_entry.grid(row=0, column=1, padx=5, pady=5)
    pass_entry.grid(row=1, column=1, padx=5, pady=5)

    btns = tk.Frame(main_frame, bg=APP_BG)
    btns.pack(pady=15)

    def do_login():
        login = login_entry.get().strip()
        password = pass_entry.get().strip()

        if login == "" or password == "":
            messagebox.showerror("Ошибка", "Введите логин и пароль")
            return
        
        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute(
                """
                SELECT u.id, u.login, r.role_name
                FROM users u
                JOIN roles r ON u.role_id::integer = r.id
                WHERE u.login = %s AND (u.password_hash = %s OR u.password_hash = %s)
                """,
                (login, hash_password(password), password),
            )
            row = cur.fetchone()
            cur.close()
            conn.close()
        except Exception as e:
            messagebox.showerror("Ошибка БД", str(e))
            return

        if row is None:
            messagebox.showerror("Ошибка", "Неверный логин или пароль")
            return

        set_user(row[0], row[1], row[2])
        show_main_menu()

    def login_guest():
        set_guest()
        show_products_screen()

    btn_login = tk.Button(btns, text="Войти", font=FONT_MAIN, bg=ACCENT_BG, command=do_login)
    btn_login.grid(row=0, column=0, padx=10)

    btn_guest = tk.Button(btns, text="Войти как гость", font=FONT_MAIN, bg=SECOND_BG, command=login_guest)
    btn_guest.grid(row=0, column=1, padx=10)

def show_main_menu():
    clear_main_frame()

    text = "Главное меню (Роль: Гость)"
    if current_role == "client":
        text = "Главное меню (Роль: Клиент)"
    if current_role == "manager":
        text = "Главное меню (Роль: Менеджер)"
    if current_role == "admin":
        text = "Главное меню (Роль: Администратор)"

    title = tk.Label(main_frame, text=text, font=FONT_TITLE, bg=APP_BG)
    title.pack(pady=15)

    menu = tk.Frame(main_frame, bg=APP_BG)
    menu.pack(pady=10)

    btn_products = tk.Button(
        menu,
        text="Каталог товаров",
        font=FONT_MAIN,
        bg=ACCENT_BG,
        command=show_products_screen,
    )
    btn_products.grid(row=0, column=0, padx=10, pady=5)

    def open_orders():
        if current_role in ("manager", "admin"):
            show_orders_screen()
        else:
            messagebox.showinfo("Информация", "Раздел доступен только менеджеру и администратору")

    btn_orders = tk.Button(
        menu,
        text="Заказы",
        font=FONT_MAIN,
        bg=SECOND_BG,
        command=open_orders,
    )
    btn_orders.grid(row=0, column=1, padx=10, pady=5)

    def logout():
        set_guest()
        show_login_screen()

    btn_logout = tk.Button(menu, text="Выход", font=FONT_MAIN, bg="#ff8080", command=logout)
    btn_logout.grid(row=0, column=2, padx=10, pady=5)

def show_products_screen():
    global products_tree, search_entry, brand_entry, min_price_entry, max_price_entry, size_entry, sort_var

    clear_main_frame()

    header = tk.Frame(main_frame, bg=APP_BG)
    header.pack(fill="x", pady=5)

    tk.Label(header, text="Каталог товаров", font=FONT_TITLE, bg=APP_BG).pack(side="left", padx=10)

    btn_back = tk.Button(
        header,
        text="В меню",
        font=FONT_MAIN,
        bg=SECOND_BG,
        command=show_main_menu,
    )
    btn_back.pack(side="right", padx=10)

    filters_frame = tk.Frame(main_frame, bg=APP_BG)
    filters_frame.pack(fill="x", padx=10, pady=5)

    tk.Label(filters_frame, text="Поиск:", font=FONT_MAIN, bg=APP_BG).grid(row=0, column=0, padx=5, pady=2)
    search_entry = tk.Entry(filters_frame, font=FONT_MAIN, width=20)
    search_entry.grid(row=0, column=1, padx=5, pady=2)

    tk.Label(filters_frame, text="Фильтр бренд:", font=FONT_MAIN, bg=APP_BG).grid(row=0, column=2, padx=5, pady=2)
    brand_entry = tk.Entry(filters_frame, font=FONT_MAIN, width=15)
    brand_entry.grid(row=0, column=3, padx=5, pady=2)

    tk.Label(filters_frame, text="Мин. цена:", font=FONT_MAIN, bg=APP_BG).grid(row=1, column=0, padx=5, pady=2)
    min_price_entry = tk.Entry(filters_frame, font=FONT_MAIN, width=10)
    min_price_entry.grid(row=1, column=1, padx=5, pady=2)

    tk.Label(filters_frame, text="Макс. цена:", font=FONT_MAIN, bg=APP_BG).grid(row=1, column=2, padx=5, pady=2)
    max_price_entry = tk.Entry(filters_frame, font=FONT_MAIN, width=10)
    max_price_entry.grid(row=1, column=3, padx=5, pady=2)

    tk.Label(filters_frame, text="Размер:", font=FONT_MAIN, bg=APP_BG).grid(row=1, column=4, padx=5, pady=2)
    size_entry = tk.Entry(filters_frame, font=FONT_MAIN, width=10)
    size_entry.grid(row=1, column=5, padx=5, pady=2)

    tk.Label(filters_frame, text="Сортировка:", font=FONT_MAIN, bg=APP_BG).grid(row=0, column=4, padx=5, pady=2)
    sort_var = tk.StringVar()
    sort_box = ttk.Combobox(
        filters_frame,
        textvariable=sort_var,
        values=[
            "По цене (возр.)",
            "По цене (убыв.)",
            "По названию (А-Я)",
            "По названию (Я-А)",
            "",
        ],
        width=20,
        state="readonly",
    )
    sort_box.grid(row=0, column=5, padx=5, pady=2)
    sort_box.set("")

    btn_apply = tk.Button(filters_frame, text="Применить", font=FONT_MAIN, bg=ACCENT_BG, command=load_products)
    btn_apply.grid(row=0, column=6, padx=5, pady=2)

    columns = ("id", "name", "article", "price", "size", "brand", "quantity")
    products_tree = ttk.Treeview(main_frame, columns=columns, show="headings", height=15)
    products_tree.pack(fill="both", expand=True, padx=10, pady=5)

    products_tree.heading("id", text="ID")
    products_tree.heading("name", text="Название")
    products_tree.heading("article", text="Артикул")
    products_tree.heading("price", text="Цена")
    products_tree.heading("size", text="Размер")
    products_tree.heading("brand", text="Бренд")
    products_tree.heading("quantity", text="Кол-во")

    products_tree.column("id", width=40, anchor="center")
    products_tree.column("name", width=150)
    products_tree.column("article", width=80)
    products_tree.column("price", width=80, anchor="e")
    products_tree.column("size", width=60, anchor="center")
    products_tree.column("brand", width=100)
    products_tree.column("quantity", width=80, anchor="center")

    admin_frame = tk.Frame(main_frame, bg=APP_BG)
    admin_frame.pack(fill="x", padx=10, pady=5)

    btn_add = tk.Button(admin_frame, text="Добавить", font=FONT_MAIN, bg=SECOND_BG, command=add_product)
    btn_edit = tk.Button(admin_frame, text="Изменить", font=FONT_MAIN, bg=SECOND_BG, command=edit_product)
    btn_delete = tk.Button(admin_frame, text="Удалить", font=FONT_MAIN, bg="#ff8080", command=delete_product)

    if current_role == "admin":
        btn_add.pack(side="left", padx=5)
        btn_edit.pack(side="left", padx=5)
        btn_delete.pack(side="left", padx=5)

    if current_role in ("guest", "client"):
        filters_frame.pack_forget()

    load_products()

def load_products():
    if products_tree is None:
        return

    items = products_tree.get_children()
    i = 0
    while i < len(items):
        products_tree.delete(items[i])
        i = i + 1

    sql = "SELECT id, name, article, price, size, brand, quantity FROM products"
    params = []

    if current_role in ("manager", "admin"):
        where_parts = []

        if search_entry is not None:
            s = search_entry.get().strip()
        else:
            s = ""

        if s != "":
            where_parts.append("(LOWER(name) LIKE %s OR LOWER(article) LIKE %s)")
            s2 = "%" + s.lower() + "%"
            params.append(s2)
            params.append(s2)

        if brand_entry is not None:
            b = brand_entry.get().strip()
        else:
            b = ""

        if b != "":
            where_parts.append("LOWER(brand) = %s")
            params.append(b.lower())

        if min_price_entry is not None:
            min_p = min_price_entry.get().strip()
        else:
            min_p = ""
        if max_price_entry is not None:
            max_p = max_price_entry.get().strip()
        else:
            max_p = ""

        if min_p != "":
            try:
                mp = float(min_p)
                if mp >= 0:
                    where_parts.append("price >= %s")
                    params.append(mp)
            except Exception:
                pass

        if max_p != "":
            try:
                mp2 = float(max_p)
                if mp2 >= 0:
                    where_parts.append("price <= %s")
                    params.append(mp2)
            except Exception:
                pass

        if size_entry is not None:
            sz_txt = size_entry.get().strip()
        else:
            sz_txt = ""

        if sz_txt != "":
            try:
                sz = int(sz_txt)
                where_parts.append("size = %s")
                params.append(sz)
            except Exception:
                pass

        if len(where_parts) > 0:
            sql = sql + " WHERE " + " AND ".join(where_parts)

        if sort_var is not None:
            sort_val = sort_var.get()
        else:
            sort_val = ""

        if sort_val == "По цене (возр.)":
            sql = sql + " ORDER BY price ASC"
        elif sort_val == "По цене (убыв.)":
            sql = sql + " ORDER BY price DESC"
        elif sort_val == "По названию (А-Я)":
            sql = sql + " ORDER BY name ASC"
        elif sort_val == "По названию (Я-А)":
            sql = sql + " ORDER BY name DESC"

    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(sql, params)
        rows = cur.fetchall()
        cur.close()
        conn.close()
    except Exception as e:
        messagebox.showerror("Ошибка БД", str(e))
        return

    i = 0
    while i < len(rows):
        products_tree.insert("", "end", values=rows[i])
        i = i + 1

def get_selected_product_id():
    if products_tree is None:
        return None
    sel = products_tree.selection()
    if len(sel) == 0:
        return None
    vals = products_tree.item(sel[0], "values")
    if len(vals) == 0:
        return None
    return vals[0]

def add_product():
    if current_role != "admin":
        return
    open_product_dialog(None)

def edit_product():
    if current_role != "admin":
        return
    pid = get_selected_product_id()
    if pid is None:
        messagebox.showwarning("Внимание", "Выберите товар")
        return
    open_product_dialog(pid)

def delete_product():
    if current_role != "admin":
        return
    pid = get_selected_product_id()
    if pid is None:
        messagebox.showwarning("Внимание", "Выберите товар")
        return
    if not messagebox.askyesno("Удаление", "Удалить товар?"):
        return
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM products WHERE id = %s", (pid,))
        conn.commit()
        cur.close()
        conn.close()
        load_products()
    except Exception as e:
        messagebox.showerror("Ошибка БД", str(e))

def open_product_dialog(product_id):
    win = tk.Toplevel(root)
    win.title("Товар")
    win.configure(bg=APP_BG)
    win.grab_set()

    form = tk.Frame(win, bg=APP_BG)
    form.pack(padx=10, pady=10)

    labels = ["Название", "Артикул", "Цена", "Размер", "Бренд", "Количество"]
    entries = []

    r = 0
    while r < len(labels):
        tk.Label(form, text=labels[r] + ":", font=FONT_MAIN, bg=APP_BG).grid(
            row=r, column=0, sticky="e", padx=5, pady=3
        )
        ent = tk.Entry(form, font=FONT_MAIN, width=25)
        ent.grid(row=r, column=1, padx=5, pady=3)
        entries.append(ent)
        r = r + 1

    if product_id is not None:
        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute(
                "SELECT name, article, price, size, brand, quantity FROM products WHERE id = %s",
                (product_id,),
            )
            row = cur.fetchone()
            cur.close()
            conn.close()
            if row is not None:
                i = 0
                while i < len(entries):
                    entries[i].delete(0, "end")
                    entries[i].insert(0, str(row[i]))
                    i = i + 1
        except Exception as e:
            messagebox.showerror("Ошибка БД", str(e))

    btns = tk.Frame(win, bg=APP_BG)
    btns.pack(pady=5)

    def save_product():
        name = entries[0].get().strip()
        article = entries[1].get().strip()
        price_txt = entries[2].get().strip()
        size_txt = entries[3].get().strip()
        brand = entries[4].get().strip()
        qty_txt = entries[5].get().strip()

        if name == "" or article == "" or price_txt == "" or size_txt == "" or brand == "" or qty_txt == "":
            messagebox.showerror("Ошибка", "Все поля обязательны")
            return

        try:
            price = float(price_txt)
            size = int(size_txt)
            qty = int(qty_txt)
        except Exception:
            messagebox.showerror("Ошибка", "Цена, размер и количество должны быть числами")
            return

        if price <= 0:
            messagebox.showerror("Ошибка", "Цена должна быть больше 0")
            return

        try:
            conn = get_connection()
            cur = conn.cursor()
            if product_id is None:
                cur.execute(
                    """
                    INSERT INTO products (name, article, price, size, brand, quantity)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (name, article, price, size, brand, qty),
                )
            else:
                cur.execute(
                    """
                    UPDATE products
                    SET name=%s, article=%s, price=%s, size=%s, brand=%s, quantity=%s
                    WHERE id=%s
                    """,
                    (name, article, price, size, brand, qty, product_id),
                )
            conn.commit()
            cur.close()
            conn.close()
        except Exception as e:
            messagebox.showerror("Ошибка БД", str(e))
            return

        load_products()
        win.destroy()

    btn_ok = tk.Button(btns, text="Сохранить", font=FONT_MAIN, bg=ACCENT_BG, command=save_product)
    btn_ok.grid(row=0, column=0, padx=5)

    btn_cancel = tk.Button(btns, text="Отмена", font=FONT_MAIN, bg="#ff8080", command=win.destroy)
    btn_cancel.grid(row=0, column=1, padx=5)

def show_orders_screen():
    global orders_tree, order_items_tree

    clear_main_frame()

    header = tk.Frame(main_frame, bg=APP_BG)
    header.pack(fill="x", pady=5)

    tk.Label(header, text="Заказы", font=FONT_TITLE, bg=APP_BG).pack(side="left", padx=10)

    btn_back = tk.Button(
        header,
        text="В меню",
        font=FONT_MAIN,
        bg=SECOND_BG,
        command=show_main_menu,
    )
    btn_back.pack(side="right", padx=10)

    main = tk.Frame(main_frame, bg=APP_BG)
    main.pack(fill="both", expand=True, padx=10, pady=5)

    left = tk.Frame(main, bg=APP_BG)
    left.pack(side="left", fill="both", expand=True)

    right = tk.Frame(main, bg=APP_BG)
    right.pack(side="right", fill="both", expand=True)

    columns = ("id", "date", "user", "status", "total")
    orders_tree = ttk.Treeview(left, columns=columns, show="headings", height=15)
    orders_tree.pack(fill="both", expand=True)

    orders_tree.heading("id", text="№")
    orders_tree.heading("date", text="Дата")
    orders_tree.heading("user", text="Клиент")
    orders_tree.heading("status", text="Статус")
    orders_tree.heading("total", text="Сумма")

    orders_tree.column("id", width=50, anchor="center")
    orders_tree.column("date", width=100, anchor="center")
    orders_tree.column("user", width=120)
    orders_tree.column("status", width=100)
    orders_tree.column("total", width=100, anchor="e")

    items_columns = ("product", "count", "price")
    order_items_tree = ttk.Treeview(right, columns=items_columns, show="headings", height=15)
    order_items_tree.pack(fill="both", expand=True)

    order_items_tree.heading("product", text="Товар")
    order_items_tree.heading("count", text="Кол-во")
    order_items_tree.heading("price", text="Цена (на момент)")

    order_items_tree.column("product", width=180)
    order_items_tree.column("count", width=80, anchor="center")
    order_items_tree.column("price", width=120, anchor="e")

    orders_tree.bind("<<TreeviewSelect>>", on_order_select)

    admin_frame = tk.Frame(main_frame, bg=APP_BG)
    admin_frame.pack(fill="x", padx=10, pady=5)

    btn_add = tk.Button(admin_frame, text="Создать заказ", font=FONT_MAIN, bg=SECOND_BG, command=add_order)
    btn_edit = tk.Button(admin_frame, text="Изменить заказ", font=FONT_MAIN, bg=SECOND_BG, command=edit_order)
    btn_delete = tk.Button(admin_frame, text="Удалить заказ", font=FONT_MAIN, bg="#ff8080", command=delete_order)

    btn_add_item = tk.Button(
        admin_frame,
        text="Добавить позицию",
        font=FONT_MAIN,
        bg=SECOND_BG,
        command=add_order_item,
    )
    btn_del_item = tk.Button(
        admin_frame,
        text="Удалить позицию",
        font=FONT_MAIN,
        bg="#ff8080",
        command=delete_order_item,
    )

    if current_role == "admin":
        btn_add.pack(side="left", padx=5)
        btn_edit.pack(side="left", padx=5)
        btn_delete.pack(side="left", padx=5)
        btn_add_item.pack(side="left", padx=5)
        btn_del_item.pack(side="left", padx=5)
    load_orders()

def load_orders():
    if orders_tree is None:
        return

    items = orders_tree.get_children()
    i = 0
    while i < len(items):
        orders_tree.delete(items[i])
        i = i + 1

    if order_items_tree is not None:
        items2 = order_items_tree.get_children()
        j = 0
        while j < len(items2):
            order_items_tree.delete(items2[j])
            j = j + 1

    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            """
            SELECT o.id, o.date, u.login, o.status, o.total_amount
            FROM orders o
            LEFT JOIN users u ON o.user_id = u.id
            ORDER BY o.id
            """
        )
        rows = cur.fetchall()
        cur.close()
        conn.close()
    except Exception as e:
        messagebox.showerror("Ошибка БД", str(e))
        return

    i = 0
    while i < len(rows):
        orders_tree.insert("", "end", values=rows[i])
        i = i + 1

def on_order_select(event):
    if orders_tree is None or order_items_tree is None:
        return
    sel = orders_tree.selection()
    items = order_items_tree.get_children()
    i = 0
    while i < len(items):
        order_items_tree.delete(items[i])
        i = i + 1
    if len(sel) == 0:
        return
    vals = orders_tree.item(sel[0], "values")
    if len(vals) == 0:
        return
    order_id = vals[0]
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            """
            SELECT p.name, oi.count, oi.price_at_moment
            FROM orders_items oi
            JOIN products p ON oi.product_id = p.id
            WHERE oi.order_id = %s
            """,
            (order_id,),
        )
        rows = cur.fetchall()
        cur.close()
        conn.close()
    except Exception as e:
        messagebox.showerror("Ошибка БД", str(e))
        return
    i = 0
    while i < len(rows):
        order_items_tree.insert("", "end", values=rows[i])
        i = i + 1

def get_selected_order_id():
    if orders_tree is None:
        return None
    sel = orders_tree.selection()
    if len(sel) == 0:
        return None
    vals = orders_tree.item(sel[0], "values")
    if len(vals) == 0:
        return None
    return vals[0]

def add_order():
    if current_role != "admin":
        return
    open_order_dialog(None)

def edit_order():
    if current_role != "admin":
        return
    oid = get_selected_order_id()
    if oid is None:
        messagebox.showwarning("Внимание", "Выберите заказ")
        return
    open_order_dialog(oid)

def delete_order():
    if current_role != "admin":
        return
    oid = get_selected_order_id()
    if oid is None:
        messagebox.showwarning("Внимание", "Выберите заказ")
        return
    if not messagebox.askyesno("Удаление", "Удалить заказ?"):
        return
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM orders_items WHERE order_id = %s", (oid,))
        cur.execute("DELETE FROM orders WHERE id = %s", (oid,))
        conn.commit()
        cur.close()
        conn.close()
        load_orders()
    except Exception as e:
        messagebox.showerror("Ошибка БД", str(e))

def open_order_dialog(order_id):
    win = tk.Toplevel(root)
    win.title("Заказ")
    win.configure(bg=APP_BG)
    win.grab_set()

    form = tk.Frame(win, bg=APP_BG)
    form.pack(padx=10, pady=10)

    tk.Label(form, text="ID клиента:", font=FONT_MAIN, bg=APP_BG).grid(row=0, column=0, sticky="e", padx=5, pady=3)
    tk.Label(form, text="Дата:", font=FONT_MAIN, bg=APP_BG).grid(row=1, column=0, sticky="e", padx=5, pady=3)
    tk.Label(form, text="Статус:", font=FONT_MAIN, bg=APP_BG).grid(row=2, column=0, sticky="e", padx=5, pady=3)
    tk.Label(form, text="Сумма:", font=FONT_MAIN, bg=APP_BG).grid(row=3, column=0, sticky="e", padx=5, pady=3)

    user_entry = tk.Entry(form, font=FONT_MAIN, width=20)
    date_entry = tk.Entry(form, font=FONT_MAIN, width=20)
    status_entry = tk.Entry(form, font=FONT_MAIN, width=20)
    total_entry = tk.Entry(form, font=FONT_MAIN, width=20)

    user_entry.grid(row=0, column=1, padx=5, pady=3)
    date_entry.grid(row=1, column=1, padx=5, pady=3)
    status_entry.grid(row=2, column=1, padx=5, pady=3)
    total_entry.grid(row=3, column=1, padx=5, pady=3)

    if order_id is not None:
        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute(
                "SELECT user_id, date, status, total_amount FROM orders WHERE id = %s",
                (order_id,),
            )
            row = cur.fetchone()
            cur.close()
            conn.close()
            if row is not None:
                user_entry.insert(0, str(row[0]))
                date_entry.insert(0, str(row[1]))
                status_entry.insert(0, str(row[2]))
                total_entry.insert(0, str(row[3]))
        except Exception as e:
            messagebox.showerror("Ошибка БД", str(e))

    btns = tk.Frame(win, bg=APP_BG)
    btns.pack(pady=5)

    def save_order():
        uid_txt = user_entry.get().strip()
        date_txt = date_entry.get().strip()
        status_txt = status_entry.get().strip()
        total_txt = total_entry.get().strip()

        if uid_txt == "" or date_txt == "" or status_txt == "" or total_txt == "":
            messagebox.showerror("Ошибка", "Все поля обязательны")
            return
        try:
            uid = int(uid_txt)
            total = float(total_txt)
        except Exception:
            messagebox.showerror("Ошибка", "ID клиента и сумма должны быть числами")
            return

        try:
            conn = get_connection()
            cur = conn.cursor()
            if order_id is None:
                cur.execute(
                    """
                    INSERT INTO orders (user_id, date, status, total_amount)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (uid, date_txt, status_txt, total),
                )
            else:
                cur.execute(
                    """
                    UPDATE orders
                    SET user_id=%s, date=%s, status=%s, total_amount=%s
                    WHERE id=%s
                    """,
                    (uid, date_txt, status_txt, total, order_id),
                )
            conn.commit()
            cur.close()
            conn.close()
        except Exception as e:
            messagebox.showerror("Ошибка БД", str(e))
            return

        load_orders()
        win.destroy()

    btn_ok = tk.Button(btns, text="Сохранить", font=FONT_MAIN, bg=ACCENT_BG, command=save_order)
    btn_ok.grid(row=0, column=0, padx=5)

    btn_cancel = tk.Button(btns, text="Отмена", font=FONT_MAIN, bg="#ff8080", command=win.destroy)
    btn_cancel.grid(row=0, column=1, padx=5)

def get_selected_order_item():
    if order_items_tree is None:
        return None
    sel = order_items_tree.selection()
    if len(sel) == 0:
        return None
    vals = order_items_tree.item(sel[0], "values")
    if len(vals) == 0:
        return None
    return vals

def add_order_item():
    if current_role != "admin":
        return
    oid = get_selected_order_id()
    if oid is None:
        messagebox.showwarning("Внимание", "Выберите заказ")
        return

    win = tk.Toplevel(root)
    win.title("Позиция заказа")
    win.configure(bg=APP_BG)
    win.grab_set()

    form = tk.Frame(win, bg=APP_BG)
    form.pack(padx=10, pady=10)

    tk.Label(form, text="ID товара:", font=FONT_MAIN, bg=APP_BG).grid(row=0, column=0, sticky="e", padx=5, pady=3)
    tk.Label(form, text="Кол-во:", font=FONT_MAIN, bg=APP_BG).grid(row=1, column=0, sticky="e", padx=5, pady=3)
    tk.Label(form, text="Цена:", font=FONT_MAIN, bg=APP_BG).grid(row=2, column=0, sticky="e", padx=5, pady=3)

    prod_entry = tk.Entry(form, font=FONT_MAIN, width=20)
    count_entry = tk.Entry(form, font=FONT_MAIN, width=20)
    price_entry = tk.Entry(form, font=FONT_MAIN, width=20)

    prod_entry.grid(row=0, column=1, padx=5, pady=3)
    count_entry.grid(row=1, column=1, padx=5, pady=3)
    price_entry.grid(row=2, column=1, padx=5, pady=3)

    btns = tk.Frame(win, bg=APP_BG)
    btns.pack(pady=5)

    def save_item():
        pid_txt = prod_entry.get().strip()
        cnt_txt = count_entry.get().strip()
        price_txt = price_entry.get().strip()
        if pid_txt == "" or cnt_txt == "" or price_txt == "":
            messagebox.showerror("Ошибка", "Все поля обязательны")
            return
        try:
            pid = int(pid_txt)
            cnt = int(cnt_txt)
            pr = float(price_txt)
        except Exception:
            messagebox.showerror("Ошибка", "Поля должны быть числами")
            return
        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO orders_items (order_id, product_id, count, price_at_moment)
                VALUES (%s, %s, %s, %s)
                """,
                (oid, pid, cnt, pr),
            )
            conn.commit()
            cur.close()
            conn.close()
        except Exception as e:
            messagebox.showerror("Ошибка БД", str(e))
            return
        load_orders()
        win.destroy()

    btn_ok = tk.Button(btns, text="Сохранить", font=FONT_MAIN, bg=ACCENT_BG, command=save_item)
    btn_ok.grid(row=0, column=0, padx=5)

    btn_cancel = tk.Button(btns, text="Отмена", font=FONT_MAIN, bg="#ff8080", command=win.destroy)
    btn_cancel.grid(row=0, column=1, padx=5)

def delete_order_item():
    if current_role != "admin":
        return
    oid = get_selected_order_id()
    if oid is None:
        messagebox.showwarning("Внимание", "Выберите заказ")
        return
    vals = get_selected_order_item()
    if vals is None:
        messagebox.showwarning("Внимание", "Выберите позицию заказа")
        return
    product_name = vals[0]
    if not messagebox.askyesno("Удаление", "Удалить позицию '" + str(product_name) + "'?"):
        return
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            """
            DELETE FROM orders_items
            WHERE order_id = %s AND product_id = (
                SELECT id FROM products WHERE name = %s LIMIT 1
            )
            """,
            (oid, product_name),
        )
        conn.commit()
        cur.close()
        conn.close()
        load_orders()
    except Exception as e:
        messagebox.showerror("Ошибка БД", str(e))

if __name__ == "__main__":
    show_login_screen()
    root.mainloop()