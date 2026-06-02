import json
import re
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog


class RoundedButton(tk.Canvas):
    def __init__(self, master, text, command=None, radius=10, height=40,
                 bg="#6d3adb", fg="#ffffff", activebg="#764df0", font=("Segoe UI", 11, "bold"), **kwargs):
        # determine master background safely (ttk widgets may use 'background' instead of 'bg')
        master_bg = '#0f1118'
        try:
            if hasattr(master, 'cget'):
                try:
                    master_bg = master.cget('background')
                except Exception:
                    try:
                        master_bg = master.cget('bg')
                    except Exception:
                        master_bg = master.cget('background') if hasattr(master, 'cget') else master_bg
        except Exception:
            master_bg = '#0f1118'
        super().__init__(master, height=height, highlightthickness=0, bg=master_bg, **kwargs)
        self._text = text
        self.command = command
        self.radius = radius
        self._bg = bg
        self._fg = fg
        self._activebg = activebg
        self._font = font
        self.bind('<Configure>', self._draw)
        self.bind('<Button-1>', self._on_click)
        self.bind('<Enter>', lambda e: self.configure(cursor='hand2'))

    def _draw(self, event=None):
        self.delete('all')
        w = max(self.winfo_width(), 120)
        h = self.winfo_height()
        r = min(self.radius, h//2, w//2)
        bg = self._bg

        # corners
        self.create_arc((0, 0, 2*r, 2*r), start=90, extent=90, fill=bg, outline=bg)
        self.create_arc((w-2*r, 0, w, 2*r), start=0, extent=90, fill=bg, outline=bg)
        self.create_arc((0, h-2*r, 2*r, h), start=180, extent=90, fill=bg, outline=bg)
        self.create_arc((w-2*r, h-2*r, w, h), start=270, extent=90, fill=bg, outline=bg)

        # center rects
        self.create_rectangle((r, 0, w-r, h), fill=bg, outline=bg)
        self.create_rectangle((0, r, w, h-r), fill=bg, outline=bg)

        # text
        self.create_text(w/2, h/2, text=self._text, fill=self._fg, font=self._font)

    def _on_click(self, event=None):
        prev = self._bg
        self._bg = self._activebg
        self._draw()
        if self.command:
            self.after(80, self.command)
        self.after(160, lambda: setattr(self, '_bg', prev) or self._draw())


class JSONDatabaseManager:
    def __init__(self, db_path=None):
        self.db_path = Path(db_path) if db_path else Path(__file__).with_name("scanner.json")
        if not self.db_path.exists():
            self.data = {"settings": {}}
            self._save()
        else:
            self._load()

    def _load(self):
        try:
            with open(self.db_path, "r", encoding="utf-8") as f:
                self.data = json.load(f)
        except Exception:
            self.data = {"events": [], "settings": {}}

    def _save(self):
        with open(self.db_path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    def set_setting(self, key, value):
        self.data.setdefault("settings", {})[key] = value
        self._save()

    def get_setting(self, key, default=None):
        return self.data.get("settings", {}).get(key, default)

    def close(self):
        self._save()


class FifaCheckerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Fifa Checker")
        self.configure(bg="#0f1118")
        self.geometry("440x420")
        self.resizable(False, False)

        # bring window to front briefly to ensure visibility
        try:
            self.lift()
            self.attributes('-topmost', True)
            self.after(150, lambda: self.attributes('-topmost', False))
        except Exception:
            pass

        self.db = JSONDatabaseManager()

        self.style = ttk.Style(self)
        self._configure_styles()
        self._build_interface()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def _configure_styles(self):
        self.style.theme_use("clam")
        self.style.configure(
            "Card.TFrame",
            background="#14151d",
            borderwidth=0,
            relief="flat"
        )
        self.style.configure(
            "Header.TLabel",
            background="#14151d",
            foreground="#f7f7f7",
            font=("Segoe UI", 20, "bold")
        )
        self.style.configure(
            "Subtitle.TLabel",
            background="#14151d",
            foreground="#a5a7b5",
            font=("Segoe UI", 10)
        )
        self.style.configure(
            "Info.TLabel",
            background="#0f1118",
            foreground="#e2e4ed",
            font=("Segoe UI", 9)
        )

    def _build_interface(self):
        card = ttk.Frame(self, style="Card.TFrame", padding=(20, 20))
        card.pack(expand=True, fill="both", padx=8, pady=8)

        self.main_page = ttk.Frame(card, style="Card.TFrame")
        self.main_page.pack(expand=True, fill="both")

        title = ttk.Label(self.main_page, text="Fifa Checker", style="Header.TLabel")
        title.pack()

        subtitle = ttk.Label(
            self.main_page,
            text="The best PANIN 2026 checker. By Blackz",
            style="Subtitle.TLabel"
        )
        subtitle.pack(pady=(6, 22))

        button_config = {
            "font": ("Segoe UI", 11, "bold"),
            "bg": "#6d3adb",
            "fg": "#ffffff",
            "activebackground": "#764df0",
            "activeforeground": "#ffffff",
            "bd": 0,
            "relief": "flat",
            "highlightthickness": 0,
            "cursor": "hand2",
            "width": 24,
            "height": 1,
        }

        self.start_button = RoundedButton(self.main_page, text="Start", command=self.on_start,
                          bg=button_config["bg"], fg=button_config["fg"],
                          activebg=button_config["activebackground"], height=44)
        self.start_button.pack(fill="x", pady=6)

        self.settings_button = RoundedButton(self.main_page, text="Settings", command=self.on_settings,
                             bg=button_config["bg"], fg=button_config["fg"],
                             activebg=button_config["activebackground"], height=44)
        self.settings_button.pack(fill="x", pady=6)

        self.exit_button = RoundedButton(self.main_page, text="Exit", command=self.on_close,
                         bg="#9b59b6", fg=button_config["fg"], activebg="#7a3fb0", height=44)
        self.exit_button.pack(fill="x", pady=6)

        self.action_frame = tk.Frame(self.main_page, bg="#14151d")

        self.button_1 = RoundedButton(self.action_frame, text="Register", command=self.on_button_1,
                          bg=button_config["bg"], fg=button_config["fg"], activebg=button_config["activebackground"], height=40)
        self.button_2 = RoundedButton(self.action_frame, text="Checker", command=self.on_button_2,
                          bg=button_config["bg"], fg=button_config["fg"], activebg=button_config["activebackground"], height=40)
        self.return_button = RoundedButton(self.action_frame, text="Return", command=self.on_return,
                           bg="#444", fg=button_config["fg"], activebg="#666", height=40)

        self.checker_frame = ttk.Frame(card, style="Card.TFrame")
        self.checker_frame.pack(expand=True, fill="both")
        self.checker_frame.pack_forget()

        checker_title = ttk.Label(self.checker_frame, text="Checker", style="Header.TLabel")
        checker_title.pack()

        checker_label = ttk.Label(self.checker_frame, text="Digite o valor para checar:", style="Subtitle.TLabel")
        checker_label.pack(pady=(6, 6))

        self.checker_entry = tk.Text(
            self.checker_frame,
            bg="#1f1f29",
            fg="#ffffff",
            insertbackground="#ffffff",
            bd=0,
            highlightthickness=0,
            wrap="word",
            height=6,
            padx=8,
            pady=8
        )
        self.checker_entry.pack(expand=False, fill="x", pady=(0, 12), padx=8)

        checker_btn_frame = ttk.Frame(self.checker_frame, style="Card.TFrame")
        checker_btn_frame.pack(fill="x")

        submit_btn = RoundedButton(checker_btn_frame, text="Submit", command=self.submit_checker,
                                   bg="#6d3adb", fg="#fff", activebg="#764df0", height=36)
        submit_btn.pack(side="left", expand=True, fill="x", padx=(0, 6))

        clear_btn = RoundedButton(checker_btn_frame, text="Clear", command=self.clear_checker_input,
                                  bg="#444", fg="#fff", activebg="#666", height=36)
        clear_btn.pack(side="left", expand=True, fill="x", padx=(6, 0))

        self.checker_return_button = RoundedButton(self.checker_frame, text="Back to Menu", command=self.on_return_to_action,
                                                  bg="#444", fg=button_config["fg"], activebg="#666", height=36)
        self.checker_return_button.pack(fill="x", pady=(12, 0))
        try:
            self.checker_return_button.lift()
        except Exception:
            pass

        self.checker_results = tk.Text(self.checker_frame, bg="#1f1f1f", fg="#f7f7f7", bd=0, wrap="word",
                                       height=6, padx=8, pady=8)
        self.checker_results.configure(state="disabled")
        self.checker_results.pack(expand=False, fill="x", pady=(12, 0), padx=8)

        self.register_frame = ttk.Frame(card, style="Card.TFrame")
        self.register_frame.pack(expand=True, fill="both")
        self.register_frame.pack_forget()

        register_title = ttk.Label(self.register_frame, text="Register", style="Header.TLabel")
        register_title.pack()

        register_label = ttk.Label(self.register_frame, text="Digite as figurinhas para registrar:", style="Subtitle.TLabel")
        register_label.pack(pady=(6, 6))

        self.register_entry = tk.Text(
            self.register_frame,
            bg="#1f1f29",
            fg="#ffffff",
            insertbackground="#ffffff",
            bd=0,
            highlightthickness=0,
            wrap="word",
            height=6,
            padx=8,
            pady=8
        )
        self.register_entry.pack(expand=False, fill="x", pady=(0, 12), padx=8)

        register_btn_frame = ttk.Frame(self.register_frame, style="Card.TFrame")
        register_btn_frame.pack(fill="x")

        register_submit_btn = RoundedButton(register_btn_frame, text="Submit", command=self.submit_register,
                                           bg="#6d3adb", fg="#fff", activebg="#764df0", height=36)
        register_submit_btn.pack(side="left", expand=True, fill="x", padx=(0, 6))

        register_clear_btn = RoundedButton(register_btn_frame, text="Clear", command=self.clear_register_input,
                                          bg="#444", fg="#fff", activebg="#666", height=36)
        register_clear_btn.pack(side="left", expand=True, fill="x", padx=(6, 0))

        # Return button directly below Submit/Clear for easier access
        self.register_return_top_button = RoundedButton(self.register_frame, text="Back to Menu", command=self.on_return_to_action,
                                   bg="#444", fg=button_config["fg"], activebg="#666", height=36)
        self.register_return_top_button.pack(fill="x", pady=(8, 6))

        self.register_results = tk.Text(self.register_frame, bg="#1f1f1f", fg="#f7f7f7", bd=0, wrap="word",
                                       height=6, padx=8, pady=8)
        self.register_results.configure(state="disabled")
        self.register_results.pack(expand=False, fill="x", pady=(12, 0), padx=8)

        # (bottom return removed; top return provides quicker access)
        try:
            self.register_return_button.lift()
        except Exception:
            pass

        # Settings page (initially hidden)
        self.settings_frame = ttk.Frame(card, style="Card.TFrame")
        self.settings_frame.pack(expand=True, fill="both")
        self.settings_frame.pack_forget()

        settings_title = ttk.Label(self.settings_frame, text="Settings", style="Header.TLabel")
        settings_title.pack()

        settings_label = ttk.Label(self.settings_frame, text="Opções de configuração:", style="Subtitle.TLabel")
        settings_label.pack(pady=(6, 6))

        settings_btn_frame = ttk.Frame(self.settings_frame, style="Card.TFrame")
        settings_btn_frame.pack(fill="x", pady=(6, 12))

        register_all_btn = RoundedButton(settings_btn_frame, text="Register All", command=self.open_register_all_page,
                         bg=button_config["bg"], fg=button_config["fg"], activebg=button_config["activebackground"], height=40)
        register_all_btn.pack(fill="x", pady=6)

        # Clear: same color as register (non-destructive settings clear)
        settings_clear_btn = RoundedButton(settings_btn_frame, text="Clear", command=self.open_clear_page,
                           bg=button_config["bg"], fg=button_config["fg"], activebg=button_config["activebackground"], height=40)
        settings_clear_btn.pack(fill="x", pady=6)

        # Clear All: destructive action to remove all registered stickers and settings
        clear_all_btn = RoundedButton(settings_btn_frame, text="Clear All", command=self.on_clear_all,
                          bg="#e74c3c", fg=button_config["fg"], activebg="#c0392b", height=40)
        clear_all_btn.pack(fill="x", pady=6)

        settings_return_btn = RoundedButton(self.settings_frame, text="Return", command=self.on_return,
                            bg="#444", fg=button_config["fg"], activebg="#666", height=36)
        settings_return_btn.pack(fill="x", pady=(12, 0))

        # Register All UI page (under settings)
        self.register_all_frame = ttk.Frame(card, style="Card.TFrame")
        self.register_all_frame.pack(expand=True, fill="both")
        self.register_all_frame.pack_forget()

        ra_title = ttk.Label(self.register_all_frame, text="Register All", style="Header.TLabel")
        ra_title.pack()

        ra_label = ttk.Label(self.register_all_frame, text="Digite as figurinhas FALTANTES por categoria:", style="Subtitle.TLabel")
        ra_label.pack(pady=(6, 6))

        self.register_all_entry = tk.Text(
            self.register_all_frame,
            bg="#1f1f29",
            fg="#ffffff",
            insertbackground="#ffffff",
            bd=0,
            highlightthickness=0,
            wrap="word",
            height=6,
            padx=8,
            pady=8
        )
        self.register_all_entry.pack(expand=False, fill="x", pady=(0, 12), padx=8)

        ra_btn_frame = ttk.Frame(self.register_all_frame, style="Card.TFrame")
        ra_btn_frame.pack(fill="x")

        ra_submit_btn = RoundedButton(ra_btn_frame, text="Submit", command=self.submit_register_all_ui,
                                      bg=button_config["bg"], fg="#fff", activebg=button_config["activebackground"], height=36)
        ra_submit_btn.pack(side="left", expand=True, fill="x", padx=(0, 6))

        ra_clear_btn = RoundedButton(ra_btn_frame, text="Clear", command=lambda: self.register_all_entry.delete("1.0", "end"),
                                     bg=button_config["bg"], fg="#fff", activebg=button_config["activebackground"], height=36)
        ra_clear_btn.pack(side="left", expand=True, fill="x", padx=(6, 0))

        self.register_all_return_button = RoundedButton(self.register_all_frame, text="Return", command=self.on_return_to_settings,
                                                       bg="#444", fg=button_config["fg"], activebg="#666", height=36)
        self.register_all_return_button.pack(fill="x", pady=(12, 0))

        # Clear (remove) UI page (under settings)
        self.clear_page_frame = ttk.Frame(card, style="Card.TFrame")
        self.clear_page_frame.pack(expand=True, fill="both")
        self.clear_page_frame.pack_forget()

        clr_title = ttk.Label(self.clear_page_frame, text="Clear Stickers", style="Header.TLabel")
        clr_title.pack()

        clr_label = ttk.Label(self.clear_page_frame, text="Digite as figurinhas para remover:", style="Subtitle.TLabel")
        clr_label.pack(pady=(6, 6))

        self.clear_entry = tk.Text(
            self.clear_page_frame,
            bg="#1f1f29",
            fg="#ffffff",
            insertbackground="#ffffff",
            bd=0,
            highlightthickness=0,
            wrap="word",
            height=6,
            padx=8,
            pady=8
        )
        self.clear_entry.pack(expand=False, fill="x", pady=(0, 12), padx=8)

        clr_btn_frame = ttk.Frame(self.clear_page_frame, style="Card.TFrame")
        clr_btn_frame.pack(fill="x")

        clr_submit_btn = RoundedButton(clr_btn_frame, text="Submit", command=self.submit_clear_ui,
                                       bg=button_config["bg"], fg="#fff", activebg=button_config["activebackground"], height=36)
        clr_submit_btn.pack(side="left", expand=True, fill="x", padx=(0, 6))

        clr_clear_btn = RoundedButton(clr_btn_frame, text="Clear", command=lambda: self.clear_entry.delete("1.0", "end"),
                                      bg=button_config["bg"], fg="#fff", activebg=button_config["activebackground"], height=36)
        clr_clear_btn.pack(side="left", expand=True, fill="x", padx=(6, 0))

        self.clear_return_button = RoundedButton(self.clear_page_frame, text="Return", command=self.on_return_to_settings,
                                                bg="#444", fg=button_config["fg"], activebg="#666", height=36)
        self.clear_return_button.pack(fill="x", pady=(12, 0))

        self.status_label = ttk.Label(
            card,
            text="",
            style="Info.TLabel"
        )
        self.status_label.pack(side="bottom", pady=(12, 0), fill="x")

    def on_start(self):
        self.start_button.pack_forget()
        self.settings_button.pack_forget()
        self.exit_button.pack_forget()

        # show action frame first, then its buttons
        self.action_frame.pack(fill="x", pady=6)
        self.button_1.pack(fill="x", pady=6)
        self.button_2.pack(fill="x", pady=6)
        self.return_button.pack(fill="x", pady=6)

        self.status_label.config(text="Escolha Button 1 ou Button 2")

    def on_button_1(self):
        self.open_register_page()

    def on_button_2(self):
        self.open_checker_page()

    def open_checker_page(self):
        self.main_page.pack_forget()
        self.register_frame.pack_forget()
        self.checker_frame.pack(expand=True, fill="both")
        self.clear_checker_input()
        self.clear_checker_results()
        self.status_label.config(text="Digite as figurinhas e clique em Submit")

    def open_register_page(self):
        self.main_page.pack_forget()
        self.checker_frame.pack_forget()
        self.register_frame.pack(expand=True, fill="both")
        self.clear_register_input()
        self.clear_register_results()
        self.status_label.config(text="Digite as figurinhas e clique em Submit")

    def submit_checker(self):
        value = self.checker_entry.get("1.0", "end").strip()
        if not value:
            messagebox.showerror("Erro", "Digite o valor para checar antes de submeter.")
            return
        try:
            parsed = self.parse_checker_input(value)
            missing = self.check_missing_stickers(parsed)
            self.db.set_setting("last_checked", value)
            self.show_missing_results(missing)
            self.status_label.config(text="Verificação concluída.")
        except ValueError as error:
            messagebox.showerror("Erro de formato", str(error))
        except Exception as error:
            messagebox.showerror("Erro", f"Ocorreu um erro inesperado: {error}")

    def clear_checker_input(self):
        self.checker_entry.delete("1.0", "end")
        self.clear_checker_results()

    def clear_checker_results(self):
        self.checker_results.configure(state="normal")
        self.checker_results.delete("1.0", "end")
        self.checker_results.configure(state="disabled")

    def clear_register_input(self):
        self.register_entry.delete("1.0", "end")
        self.clear_register_results()

    def clear_register_results(self):
        self.register_results.configure(state="normal")
        self.register_results.delete("1.0", "end")
        self.register_results.configure(state="disabled")

    def show_missing_results(self, missing):
        if not missing:
            message = "Você possui todas as figurinhas informadas."
        else:
            lines = [f"{category}: {', '.join(str(n) for n in numbers)}" for category, numbers in sorted(missing.items())]
            message = "\n".join(lines)

        self.checker_results.configure(state="normal")
        self.checker_results.delete("1.0", "end")
        self.checker_results.insert("1.0", message)
        self.checker_results.configure(state="disabled")

    def parse_checker_input(self, raw_value):
        entries = {}
        if not raw_value or not raw_value.strip():
            raise ValueError("Digite pelo menos uma figurinha para processar.")

        text = re.sub(r"\(.*?\)", " ", raw_value)
        text = text.replace("\n", " ")

        # first parse explicit colon syntax: BRA: 1, 2, 3
        for match in re.finditer(r"\b([A-Za-z]{2,3})\s*:\s*((?:\d+\s*(?:,\s*\d+\s*)*))", text):
            category = match.group(1).upper()
            numbers = [int(num) for num in re.findall(r"\d+", match.group(2))]
            if numbers:
                entries.setdefault(category, []).extend(numbers)
            text = text[:match.start()] + ' ' * (match.end() - match.start()) + text[match.end():]

        # then parse concatenated patterns: BRA1 BRA2 BRA3
        for match in re.finditer(r"\b([A-Za-z]{2,3})(\d+)\b", text):
            category = match.group(1).upper()
            number = int(match.group(2))
            entries.setdefault(category, []).append(number)

        parsed = {}
        for category, numbers in entries.items():
            cleaned = sorted({n for n in numbers if isinstance(n, int)})
            if cleaned:
                parsed[category] = cleaned

        if not parsed:
            raise ValueError("Nenhum valor válido encontrado. Use formatos como 'BRA: 1, 2' ou 'BRA1, BRA2'.")

        return parsed

    def check_missing_stickers(self, parsed_entries):
        categories = self.db.data.get("categories", {})
        missing = {}
        unknown = []
        for category, numbers in parsed_entries.items():
            if category not in categories:
                unknown.append(category)
                continue
            owned = categories[category].get("owned", []) or []
            missing_numbers = [n for n in numbers if n not in owned]
            if missing_numbers:
                missing[category] = missing_numbers
        if unknown:
            raise ValueError(f"Categoria(s) não encontrada(s): {', '.join(unknown)}")
        return missing

    def submit_register(self):
        value = self.register_entry.get("1.0", "end").strip()
        if not value:
            messagebox.showerror("Erro", "Digite o valor para registrar antes de submeter.")
            return
        try:
            parsed = self.parse_checker_input(value)
            added = self.register_stickers(parsed)
            self.db.set_setting("last_registered", value)
            self.show_register_results(added)
            self.status_label.config(text="Registro concluído.")
        except ValueError as error:
            messagebox.showerror("Erro de formato", str(error))
        except Exception as error:
            messagebox.showerror("Erro", f"Ocorreu um erro inesperado: {error}")

    def register_stickers(self, parsed_entries):
        categories = self.db.data.setdefault("categories", {})
        added = {}
        unknown = []
        for category, numbers in parsed_entries.items():
            if category not in categories:
                unknown.append(category)
                continue
            owned = set(categories[category].get("owned", []) or [])
            newly_added = []
            for number in numbers:
                if number not in owned:
                    owned.add(number)
                    newly_added.append(number)
            if newly_added:
                categories[category]["owned"] = sorted(owned)
                added[category] = newly_added
        self.db._save()
        if unknown:
            raise ValueError(f"Categoria(s) não encontrada(s): {', '.join(unknown)}")
        return added

    def remove_stickers(self, parsed_entries):
        categories = self.db.data.get("categories", {})
        removed = {}
        unknown = []
        for category, numbers in parsed_entries.items():
            if category not in categories:
                unknown.append(category)
                continue
            owned = set(categories[category].get("owned", []) or [])
            removed_nums = []
            for number in numbers:
                if number in owned:
                    owned.remove(number)
                    removed_nums.append(number)
            if removed_nums:
                categories[category]["owned"] = sorted(owned)
                removed[category] = removed_nums
        self.db._save()
        if unknown:
            raise ValueError(f"Categoria(s) não encontrada(s): {', '.join(unknown)}")
        return removed

    def show_register_results(self, added):
        if not added:
            message = "Nenhuma figurinha nova foi adicionada; todas já estavam registradas."
        else:
            lines = [f"{category}: {', '.join(str(n) for n in numbers)}" for category, numbers in sorted(added.items())]
            message = "Figurinhas adicionadas:\n" + "\n".join(lines)

        self.register_results.configure(state="normal")
        self.register_results.delete("1.0", "end")
        self.register_results.insert("1.0", message)
        self.register_results.configure(state="disabled")

    def on_return(self):
        if self.checker_frame.winfo_ismapped() or self.register_frame.winfo_ismapped() or self.settings_frame.winfo_ismapped():
            self.checker_frame.pack_forget()
            self.register_frame.pack_forget()
            try:
                self.settings_frame.pack_forget()
            except Exception:
                pass
            self.main_page.pack(expand=True, fill="both")
            self.status_label.config(text="Escolha Button 1 ou Button 2")
            return

        # hide secondary buttons
        self.button_1.pack_forget()
        self.button_2.pack_forget()
        self.return_button.pack_forget()
        self.action_frame.pack_forget()

        # restore main buttons
        self.start_button.pack(fill="x", pady=6)
        self.settings_button.pack(fill="x", pady=6)
        self.exit_button.pack(fill="x", pady=6)

        self.status_label.config(text="")

    def on_settings(self):
        # hide other pages
        self.main_page.pack_forget()
        self.checker_frame.pack_forget()
        self.register_frame.pack_forget()

        # show settings page
        self.settings_frame.pack(expand=True, fill="both")
        self.status_label.config(text="Configurações")

    def on_register_all(self):
        # kept for compatibility; prefer using the UI page
        self.open_register_all_page()

    def on_settings_clear(self):
        # kept for compatibility; prefer using the UI page
        self.open_clear_page()

    def on_clear_all(self):
        confirm = messagebox.askyesno("Confirmar", "Deseja apagar todas as figurinhas registradas E as configurações? Esta ação não pode ser desfeita.")
        if not confirm:
            return
        try:
            # clear owned lists for every category
            categories = self.db.data.get("categories", {})
            for cat in categories.values():
                cat["owned"] = []
            # clear settings as well
            self.db.data["settings"] = {}
            self.db._save()
        except Exception as e:
            messagebox.showerror("Erro", f"Ocorreu um erro ao limpar: {e}")
            return
        messagebox.showinfo("Clear All", "Todas as figurinhas e configurações foram apagadas.")
        self.status_label.config(text="Dados apagados")

    def on_close(self):
        self.db.close()
        self.destroy()

    # --- settings subpage navigation and submit handlers ---
    def open_register_all_page(self):
        self.settings_frame.pack_forget()
        self.register_all_frame.pack(expand=True, fill="both")

    def open_clear_page(self):
        self.settings_frame.pack_forget()
        self.clear_page_frame.pack(expand=True, fill="both")

    def on_return_to_settings(self):
        try:
            self.register_all_frame.pack_forget()
        except Exception:
            pass
        try:
            self.clear_page_frame.pack_forget()
        except Exception:
            pass
        self.settings_frame.pack(expand=True, fill="both")

    def on_return_to_action(self):
        # hide any open pages and show the action menu (Start -> Register/Checker/Return)
        for frame in (self.checker_frame, self.register_frame, self.settings_frame, self.register_all_frame, self.clear_page_frame):
            try:
                frame.pack_forget()
            except Exception:
                pass

        # ensure main page is visible (action_frame is a child of main_page)
        try:
            self.main_page.pack(expand=True, fill="both")
        except Exception:
            pass

        # hide main buttons (Start/Settings/Exit) and show action buttons
        try:
            self.start_button.pack_forget()
            self.settings_button.pack_forget()
            self.exit_button.pack_forget()
        except Exception:
            pass

        self.action_frame.pack(fill="x", pady=6)
        self.button_1.pack(fill="x", pady=6)
        self.button_2.pack(fill="x", pady=6)
        self.return_button.pack(fill="x", pady=6)
        self.status_label.config(text="Escolha Button 1 ou Button 2")

    def submit_register_all_ui(self):
        value = self.register_all_entry.get("1.0", "end").strip()
        if not value:
            messagebox.showerror("Erro", "Digite as figurinhas faltantes antes de submeter.")
            return
        try:
            parsed = self.parse_checker_input(value)
            categories = self.db.data.setdefault("categories", {})
            added_summary = {}
            for cat, missing_list in parsed.items():
                all_nums = set(range(1, 21))
                missing_set = set(missing_list)
                new_owned = sorted(all_nums - missing_set)
                prev_owned = set(categories.get(cat, {}).get("owned", []) or [])
                categories.setdefault(cat, {})["owned"] = new_owned
                newly_added = [n for n in new_owned if n not in prev_owned]
                if newly_added:
                    added_summary[cat] = newly_added

            self.db._save()
            self.db.set_setting("registered_all", datetime.now().isoformat())

            if not added_summary:
                messagebox.showinfo("Register All", "Nenhuma nova figurinha foi adicionada; todas já estavam registradas.")
                self.status_label.config(text="Register all: nenhuma mudança")
            else:
                lines = [f"{c}: {', '.join(str(n) for n in nums)}" for c, nums in sorted(added_summary.items())]
                message = "Figurinhas adicionadas:\n" + "\n".join(lines)
                messagebox.showinfo("Register All", message)
                self.status_label.config(text="Register all concluído")
        except ValueError as error:
            messagebox.showerror("Erro de formato", str(error))
        except Exception as error:
            messagebox.showerror("Erro", f"Ocorreu um erro inesperado: {error}")

    def submit_clear_ui(self):
        value = self.clear_entry.get("1.0", "end").strip()
        if not value:
            messagebox.showerror("Erro", "Digite as figurinhas para remover antes de submeter.")
            return
        try:
            parsed = self.parse_checker_input(value)
            removed = self.remove_stickers(parsed)
            if not removed:
                messagebox.showinfo("Clear", "Nenhuma figurinha foi removida (não estavam registradas).")
                self.status_label.config(text="Nenhuma figurinha removida")
            else:
                lines = [f"{cat}: {', '.join(str(n) for n in nums)}" for cat, nums in sorted(removed.items())]
                message = "Figurinhas removidas:\n" + "\n".join(lines)
                messagebox.showinfo("Clear", message)
                self.status_label.config(text="Figurinhas removidas")
        except ValueError as error:
            messagebox.showerror("Erro de formato", str(error))
        except Exception as error:
            messagebox.showerror("Erro", f"Ocorreu um erro inesperado: {error}")

if __name__ == "__main__":
    app = FifaCheckerApp()
    app.mainloop()
