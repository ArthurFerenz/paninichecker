import json
import re
import uuid
import hashlib
import os
from pathlib import Path
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session

from flask import Flask

app = Flask(__name__)


class JSONDatabaseManager:
    def __init__(self, db_path=None):
        self.db_path = Path(db_path) if db_path else Path(__file__).with_name("scanner.json")
        if not self.db_path.exists():
            # Create default categories template with all teams
            default_categories = {
                cat: {"owned": []} for cat in [
                    "MEX", "RSA", "KOR", "CZE", "CAN", "BIH", "QAT", "SUI", "BRA",
                    "MAR", "HAI", "SCO", "USA", "PAR", "AUS", "CIV", "CUW", "NED",
                    "JPN", "SWE", "IRN", "NZL", "ESP", "KSA", "FRA", "SEN", "NOR",
                    "ALG", "AUT", "JOR", "POR", "CRO", "PAN", "FWC", "EX"
                ]
            }
            self.data = {"settings": {}, "categories": default_categories}
            self._save()
        else:
            self._load()

    def _load(self):
        try:
            with open(self.db_path, "r", encoding="utf-8") as f:
                self.data = json.load(f)
        except Exception:
            self.data = {"settings": {}, "categories": {}}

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


class UserDatabaseManager:
    def __init__(self, db_path=None):
        self.db_path = Path(db_path) if db_path else Path(__file__).with_name("users.json")
        if not self.db_path.exists():
            self.data = {"users": []}
            self._save()
        else:
            self._load()

    def _load(self):
        try:
            with open(self.db_path, "r", encoding="utf-8") as f:
                self.data = json.load(f)
        except Exception:
            self.data = {"users": []}

    def _save(self):
        with open(self.db_path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    def _find_user(self, name):
        normalized = name.strip().lower()
        for user in self.data.get("users", []):
            if user.get("name", "").strip().lower() == normalized:
                return user
        return None

    def add_user(self, name, password):
        if not name or not password:
            raise ValueError("Nome e senha são obrigatórios.")
        if self._find_user(name):
            raise ValueError("Já existe um usuário com esse nome.")
        user_id = uuid.uuid4().hex
        password_hash = hash_password(password)
        self.data.setdefault("users", []).append({
            "id": user_id,
            "name": name.strip(),
            "password_hash": password_hash,
            "categories": {}
        })
        self._save()
        return user_id

    def verify_user(self, name, password):
        user = self._find_user(name)
        if not user:
            raise ValueError("Usuário ou senha inválidos.")
        if not verify_password(password, user.get("password_hash", "")):
            raise ValueError("Usuário ou senha inválidos.")
        return user

    def get_user_by_id(self, user_id):
        for user in self.data.get("users", []):
            if user.get("id") == user_id:
                return user
        return None

    def get_user_categories(self, user_id):
        user = self.get_user_by_id(user_id)
        if not user:
            return {}
        return user.setdefault("categories", {})

    def set_user_categories(self, user_id, categories):
        user = self.get_user_by_id(user_id)
        if not user:
            raise ValueError("Usuário não encontrado")
        user["categories"] = categories
        self._save()


def hash_password(password):
    salt = uuid.uuid4().hex
    digest = hashlib.sha256((salt + password).encode("utf-8")).hexdigest()
    return f"{salt}${digest}"


def verify_password(password, stored_hash):
    try:
        salt, digest = stored_hash.split("$", 1)
    except ValueError:
        return False
    return hashlib.sha256((salt + password).encode("utf-8")).hexdigest() == digest


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Faça login para acessar o app.", "error")
            return redirect(url_for("index"))
        return view(*args, **kwargs)
    return wrapped


app = Flask(__name__)
# Use environment variable for production secret; fallback for local dev
app.secret_key = os.environ.get("SECRET_KEY", "replace-with-a-secure-secret")
db = JSONDatabaseManager()
user_db = UserDatabaseManager()


def parse_input(raw_value):
    entries = {}
    if not raw_value or not raw_value.strip():
        raise ValueError("Digite pelo menos uma figurinha para processar.")

    text = re.sub(r"\(.*?\)", " ", raw_value)
    text = text.replace("\n", " ")

    for match in re.finditer(r"\b([A-Za-z]{2,3})\s*:\s*((?:\d+\s*(?:,\s*\d+\s*)*))", text):
        category = match.group(1).upper()
        numbers = [int(num) for num in re.findall(r"\d+", match.group(2))]
        if numbers:
            entries.setdefault(category, []).extend(numbers)
        text = text[:match.start()] + ' ' * (match.end() - match.start()) + text[match.end():]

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


def show_summary(data):
    if not data:
        return None
    lines = [f"{category}: {', '.join(str(n) for n in numbers)}" for category, numbers in sorted(data.items())]
    return "\n".join(lines)


def get_categories_summary(user_id=None):
    if user_id:
        categories = user_db.get_user_categories(user_id)
    else:
        categories = db.data.get("categories", {})
    summary = []
    total_owned = 0
    for category in sorted(categories):
        owned_items = categories[category].get("owned", []) or []
        owned_count = len(owned_items)
        total_owned += owned_count
        summary.append({
            "category": category,
            "owned": owned_count,
            "missing": max(0, 20 - owned_count),
        })
    return summary, len(summary), total_owned


@app.route("/", methods=["GET"])
def index():
    logged_in = "user_id" in session
    last_checked = db.get_setting("last_checked", "")
    last_registered = db.get_setting("last_registered", "")
    registered_all = db.get_setting("registered_all", "")
    category_summary, total_categories, total_owned = get_categories_summary(session.get("user_id") if logged_in else None)
    return render_template(
        "index.html",
        logged_in=logged_in,
        username=session.get("username", ""),
        last_checked=last_checked,
        last_registered=last_registered,
        registered_all=registered_all,
        category_summary=category_summary,
        total_categories=total_categories,
        total_owned=total_owned,
    )


@app.route("/login", methods=["POST"])
def login():
    name = request.form.get("name", "").strip()
    password = request.form.get("password", "")
    try:
        user = user_db.verify_user(name, password)
        session["user_id"] = user["id"]
        session["username"] = user["name"]
        flash(f"Bem-vindo, {user['name']}!", "success")
    except ValueError as error:
        flash(str(error), "error")
    return redirect(url_for("index"))


@app.route("/signup", methods=["POST"])
def signup():
    name = request.form.get("name", "").strip()
    password = request.form.get("password", "")
    try:
        user_id = user_db.add_user(name, password)
        # copy global categories template into the new user's categories
        try:
            template = db.data.get("categories", {})
            # deep copy
            import copy
            user_db.set_user_categories(user_id, copy.deepcopy(template))
        except Exception:
            pass
        flash("Cadastro realizado com sucesso. Faça login para continuar.", "success")
    except ValueError as error:
        flash(str(error), "error")
    return redirect(url_for("index"))


@app.route("/logout")
def logout():
    session.pop("user_id", None)
    session.pop("username", None)
    flash("Você saiu do sistema.", "success")
    return redirect(url_for("index"))


@app.route("/check", methods=["POST"])
@login_required
def check():
    value = request.form.get("input_text", "").strip()
    try:
        parsed = parse_input(value)
        categories = user_db.get_user_categories(session.get("user_id"))
        missing = {}
        unknown = []
        for category, numbers in parsed.items():
            if category not in categories:
                unknown.append(category)
                continue
            owned = categories[category].get("owned", []) or []
            missing_numbers = [n for n in numbers if n not in owned]
            if missing_numbers:
                missing[category] = missing_numbers
        if unknown:
            raise ValueError(f"Categoria(s) não encontrada(s): {', '.join(unknown)}")
        db.set_setting("last_checked", value)
        result = show_summary(missing)
        flash(result or "Você possui todas as figurinhas informadas.", "success")
    except ValueError as error:
        flash(str(error), "error")
    except Exception as error:
        flash(f"Ocorreu um erro inesperado: {error}", "error")
    return redirect(url_for("index"))


@app.route("/register", methods=["POST"])
@login_required
def register():
    value = request.form.get("input_text", "").strip()
    try:
        parsed = parse_input(value)
        categories = user_db.get_user_categories(session.get("user_id"))
        added = {}
        unknown = []
        for category, numbers in parsed.items():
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
        user_db.set_user_categories(session.get("user_id"), categories)
        if unknown:
            raise ValueError(f"Categoria(s) não encontrada(s): {', '.join(unknown)}")
        db.set_setting("last_registered", value)
        if added:
            flash("Figurinhas adicionadas:\n" + show_summary(added), "success")
        else:
            flash("Nenhuma figurinha nova foi adicionada; todas já estavam registradas.", "success")
    except ValueError as error:
        flash(str(error), "error")
    except Exception as error:
        flash(f"Ocorreu um erro inesperado: {error}", "error")
    return redirect(url_for("index"))


@app.route("/clear", methods=["POST"])
@login_required
def clear():
    value = request.form.get("input_text", "").strip()
    try:
        parsed = parse_input(value)
        removed = {}
        unknown = []
        categories = user_db.get_user_categories(session.get("user_id"))
        for category, numbers in parsed.items():
            if category not in categories:
                unknown.append(category)
                continue
            owned = set(categories[category].get("owned", []) or [])
            removed_numbers = []
            for number in numbers:
                if number in owned:
                    owned.remove(number)
                    removed_numbers.append(number)
            if removed_numbers:
                categories[category]["owned"] = sorted(owned)
                removed[category] = removed_numbers
        user_db.set_user_categories(session.get("user_id"), categories)
        if unknown:
            raise ValueError(f"Categoria(s) não encontrada(s): {', '.join(unknown)}")
        if removed:
            flash("Figurinhas removidas:\n" + show_summary(removed), "success")
        else:
            flash("Nenhuma figurinha foi removida (não estavam registradas).", "success")
    except ValueError as error:
        flash(str(error), "error")
    except Exception as error:
        flash(f"Ocorreu um erro inesperado: {error}", "error")
    return redirect(url_for("index"))


@app.route("/register_all", methods=["POST"])
@login_required
def register_all():
    value = request.form.get("input_text", "").strip()
    try:
        parsed = parse_input(value)
        categories = user_db.get_user_categories(session.get("user_id"))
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
        user_db.set_user_categories(session.get("user_id"), categories)
        db.set_setting("registered_all", datetime.now().isoformat())
        if added_summary:
            flash("Figurinhas adicionadas:\n" + show_summary(added_summary), "success")
        else:
            flash("Nenhuma nova figurinha foi adicionada; todas já estavam registradas.", "success")
    except ValueError as error:
        flash(str(error), "error")
    except Exception as error:
        flash(f"Ocorreu um erro inesperado: {error}", "error")
    return redirect(url_for("index"))


@app.route("/clear_all", methods=["POST"])
@login_required
def clear_all():
    # clear only the logged-in user's categories and settings
    user_id = session.get("user_id")
    if user_id:
        categories = user_db.get_user_categories(user_id)
        for cat in categories.values():
            cat["owned"] = []
        user_db.set_user_categories(user_id, categories)
    db.data["settings"] = {}
    db._save()
    flash("Todas as figurinhas e configurações foram apagadas.", "success")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
