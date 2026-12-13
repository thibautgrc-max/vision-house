import os
import sqlite3
import secrets
import hmac

from functools import wraps
from decimal import Decimal, InvalidOperation
from flask import (
    Flask, request, session, redirect,
    render_template, flash, abort
)
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

# ==========================================
# VISION HOUSE - CENTRE DE CONTROLE
# VERSION 0.1
# ==========================================

app = Flask(__name__)

app.secret_key = (
    os.environ.get("SECRET_KEY")
    or secrets.token_hex(32)
)

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("HTTPS", "0") == "1"
)

DB = os.getenv("DATABASE_PATH", "vision.db")

# ==========================================
# BASE DE DONNEES CENTRALISEE
# ==========================================

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE,
    password TEXT
);

CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY,
    phase TEXT,
    title TEXT,
    owner TEXT DEFAULT '',
    due TEXT DEFAULT '',
    status TEXT DEFAULT 'À faire',
    note TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    sku TEXT UNIQUE,
    model TEXT,
    color TEXT,
    size TEXT,
    supplier TEXT,
    cost INTEGER CHECK(cost >= 0)
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY,
    product INTEGER REFERENCES products(id),
    qty INTEGER CHECK(qty > 0),
    cost INTEGER CHECK(cost >= 0),
    reference TEXT,
    received INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS movements (
    id INTEGER PRIMARY KEY,
    product INTEGER REFERENCES products(id),
    qty INTEGER,
    kind TEXT,
    reference TEXT,
    created TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sales (
    id INTEGER PRIMARY KEY,
    product INTEGER REFERENCES products(id),
    qty INTEGER CHECK(qty > 0),
    price INTEGER,
    cost INTEGER,
    fee INTEGER,
    live TEXT,
    created TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY,
    label TEXT,
    amount INTEGER,
    category TEXT,
    reference TEXT,
    created TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY,
    kind TEXT,
    body TEXT,
    author TEXT,
    created TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS activity (
    id INTEGER PRIMARY KEY,
    author TEXT,
    body TEXT,
    created TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY
);
"""

# ==========================================
# STRATEGIE VISION HOUSE
# ==========================================

PHASES = [
    "Vêtements",
    "Maison",
    "Technologie",
    "Média transversal"
]

SEED = {

    "Vêtements": [
        "Confirmer les responsabilités des fondateurs",
        "Valider le budget de lancement",
        "Centraliser les catalogues des usines",
        "Sélectionner les modèles féminins neutres",
        "Confirmer couleurs et tailles",
        "Vérifier qualité, étiquetage et conformité",
        "Calculer le coût importé par variante",
        "Valider la commande et les justificatifs",
        "Organiser le transport aérien",
        "Contrôler la réception et les quantités",
        "Définir les prix minimums",
        "Préparer emballages et expéditions",
        "Tester le studio et la connexion",
        "Préparer le premier live de la collection",
        "Analyser marge et écoulement",
        "Décider du réapprovisionnement"
    ],

    "Maison": [
        "Étudier les tables connectées et coiffeuses LED",
        "Comparer les devis et coûts maritimes",
        "Vérifier conformité et service après-vente",
        "Valider la rentabilité avant commande"
    ],

    "Technologie": [
        "Sélectionner les produits démonstratifs",
        "Vérifier conformité électrique et batteries",
        "Tester les échantillons",
        "Valider les coûts et garanties"
    ],

    "Média transversal": [
        "Définir la ligne éditoriale",
        "Créer les comptes Vision House",
        "Préparer trois vidéos de lancement",
        "Planifier les lives",
        "Analyser audience et conversion",
        "Faire le bilan hebdomadaire"
    ]
}

# ==========================================
# INITIALISATION DE LA BASE
# ==========================================

def db():
    connection = sqlite3.connect(DB, timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys=ON")
    return connection


with db() as c:

    c.executescript(SCHEMA)

    if not c.execute(
        "SELECT 1 FROM meta WHERE key='seed'"
    ).fetchone():

        c.executemany(
            "INSERT INTO tasks(phase,title) VALUES (?,?)",
            [
                (phase, task)
                for phase, tasks in SEED.items()
                for task in tasks
            ]
        )

        c.execute(
            "INSERT INTO meta VALUES ('seed')"
        )

# ==========================================
# SECURITE ET AUTHENTIFICATION
# ==========================================

def auth(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if not session.get("user"):
            return redirect("/login")

        return function(*args, **kwargs)

    return wrapper


@app.before_request
def csrf():

    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(24)

    if request.method == "POST":

        if not hmac.compare_digest(
            session["csrf"],
            request.form.get("csrf", "")
        ):
            abort(400)


@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        name = request.form["name"].strip()
        password = request.form["password"]
        invite = request.form.get("invite", "")

        with db() as c:

            user = c.execute(
                "SELECT * FROM users WHERE name=?",
                (name,)
            ).fetchone()

            if user and check_password_hash(
                user["password"], password
            ):

                session.clear()
                session["user"] = name

                return redirect("/")

            if (
                not user
                and os.getenv("INVITE_CODE")
                and hmac.compare_digest(
                    invite,
                    os.environ["INVITE_CODE"]
                )
                and len(password) >= 12
                and name
                and len(name) <= 80
            ):

                c.execute("BEGIN IMMEDIATE")

                count = c.execute(
                    "SELECT count(*) FROM users"
                ).fetchone()[0]

                if count < 2:

                    c.execute(
                        """
                        INSERT INTO users(name,password)
                        VALUES (?,?)
                        """,
                        (
                            name,
                            generate_password_hash(password)
                        )
                    )

                    session.clear()
                    session["user"] = name

                    return redirect("/")

        flash(
            "Identifiants invalides "
            "ou inscription indisponible."
        )

    return render_template("login.html")


@app.post("/logout")
def logout():

    session.clear()

    return redirect("/login")

# ==========================================
# CALCULS FINANCIERS ET STOCKS
# ==========================================

def cents(value):

    amount = Decimal(value)

    if (
        not amount.is_finite()
        or not 0 <= amount <= 100000000
    ):
        raise ValueError("Montant invalide.")

    return int(
        (amount * 100).quantize(Decimal("1"))
    )


def qty(value):

    quantity = int(value)

    if not 0 < quantity <= 1000000:
        raise ValueError("Quantité invalide.")

    return quantity


def stock(c, product):

    return c.execute(
        """
        SELECT COALESCE(sum(qty),0)
        FROM movements
        WHERE product=?
        """,
        (product,)
    ).fetchone()[0]


@app.template_filter("eur")
def eur(value):

    return (
        f"{value / 100:,.2f} €"
        .replace(",", " ")
        .replace(".", ",")
    )

# ==========================================
# TABLEAU DE BORD CENTRAL
# ==========================================

@app.route("/")
@auth
def home():

    with db() as c:

        tables = [
            "tasks",
            "products",
            "orders",
            "sales",
            "expenses",
            "notes",
            "activity"
        ]

        data = {
            table: c.execute(
                f"SELECT * FROM {table} ORDER BY id DESC"
            ).fetchall()
            for table in tables
        }

        data["users"] = c.execute(
            "SELECT name FROM users"
        ).fetchall()

        data["stocks"] = {
            product["id"]: stock(c, product["id"])
            for product in data["products"]
        }

        data["names"] = {
            product["id"]: (
                product["sku"] + " · "
                + product["model"] + " · "
                + product["color"] + " · "
                + product["size"]
            )
            for product in data["products"]
        }

        data["revenue"] = sum(
            sale["qty"] * sale["price"]
            for sale in data["sales"]
        )

        data["margin"] = sum(
            sale["qty"] * (
                sale["price"] - sale["cost"]
            ) - sale["fee"]
            for sale in data["sales"]
        )

        data["spent"] = (
            sum(
                expense["amount"]
                for expense in data["expenses"]
            )
            + sum(
                order["qty"] * order["cost"]
                for order in data["orders"]
            )
        )

        data["done"] = sum(
            task["status"] == "Validée"
            for task in data["tasks"]
        )

    return render_template(
        "index.html",
        phases=PHASES,
        **data
    )

# ==========================================
# MOTEUR DES ACTIONS INTERCONNECTEES
# ==========================================

@app.post("/action/<kind>")
@auth
def action(kind):

    f = request.form
    user = session["user"]

    try:

        with db() as c:

            c.execute("BEGIN IMMEDIATE")

            # ------------------------------
            # GESTION DES MISSIONS
            # ------------------------------

            if kind == "task":

                statuses = [
                    "À faire",
                    "En cours",
                    "À valider",
                    "Validée",
                    "Bloquée"
                ]

                if f["status"] not in statuses:
                    raise ValueError("Statut invalide.")

                if f["owner"] and not c.execute(
                    "SELECT 1 FROM users WHERE name=?",
                    (f["owner"],)
                ).fetchone():

                    raise ValueError(
                        "Responsable inconnu."
                    )

                c.execute(
                    """
                    UPDATE tasks
                    SET owner=?, due=?, status=?, note=?
                    WHERE id=?
                    """,
                    (
                        f["owner"],
                        f["due"],
                        f["status"],
                        f["note"],
                        int(f["id"])
                    )
                )

                msg = "Mission mise à jour #" + f["id"]

            elif kind == "newtask":

                if f["phase"] not in PHASES:
                    raise ValueError("Phase invalide.")

                c.execute(
                    """
                    INSERT INTO tasks(phase,title)
                    VALUES (?,?)
                    """,
                    (
                        f["phase"],
                        f["title"]
                    )
                )

                msg = "Mission créée"

            # ------------------------------
            # CATALOGUE PRODUITS
            # ------------------------------

            elif kind == "product":

                c.execute(
                    """
                    INSERT INTO products(
                        sku, model, color,
                        size, supplier, cost
                    )
                    VALUES (?,?,?,?,?,?)
                    """,
                    (
                        f["sku"],
                        f["model"],
                        f["color"],
                        f["size"],
                        f["supplier"],
                        cents(f["cost"])
                    )
                )

                msg = "Variante créée : " + f["sku"]

            # ------------------------------
            # COMMANDES FOURNISSEURS
            # ------------------------------

            elif kind == "order":

                c.execute(
                    """
                    INSERT INTO orders(
                        product, qty, cost, reference
                    )
                    VALUES (?,?,?,?)
                    """,
                    (
                        int(f["product"]),
                        qty(f["qty"]),
                        cents(f["cost"]),
                        f["reference"]
                    )
                )

                msg = "Commande enregistrée"

            # ------------------------------
            # RECEPTION ET STOCK AUTOMATIQUE
            # ------------------------------

            elif kind == "receive":

                order = c.execute(
                    "SELECT * FROM orders WHERE id=?",
                    (int(f["id"]),)
                ).fetchone()

                if not order or order["received"]:

                    raise ValueError(
                        "Commande inexistante "
                        "ou déjà réceptionnée."
                    )

                c.execute(
                    """
                    UPDATE orders
                    SET received=1
                    WHERE id=?
                    """,
                    (order["id"],)
                )

                c.execute(
                    """
                    INSERT INTO movements(
                        product, qty, kind, reference
                    )
                    VALUES (?,?,?,?)
                    """,
                    (
                        order["product"],
                        order["qty"],
                        "Réception",
                        str(order["id"])
                    )
                )

                msg = (
                    "Commande réceptionnée #"
                    + str(order["id"])
                )

            # ------------------------------
            # VENTES ET DEDUCTION DES STOCKS
            # ------------------------------

            elif kind == "sale":

                product_id = int(f["product"])
                quantity = qty(f["qty"])

                if stock(c, product_id) < quantity:
                    raise ValueError("Stock insuffisant.")

                product = c.execute(
                    "SELECT * FROM products WHERE id=?",
                    (product_id,)
                ).fetchone()

                if not product:
                    raise ValueError("Produit inconnu.")

                price = cents(f["price"])
                fee = cents(f["fee"])

                cursor = c.execute(
                    """
                    INSERT INTO sales(
                        product, qty, price,
                        cost, fee, live
                    )
                    VALUES (?,?,?,?,?,?)
                    """,
                    (
                        product_id,
                        quantity,
                        price,
                        product["cost"],
                        fee,
                        f["live"]
                    )
                )

                c.execute(
                    """
                    INSERT INTO movements(
                        product, qty, kind, reference
                    )
                    VALUES (?,?,?,?)
                    """,
                    (
                        product_id,
                        -quantity,
                        "Vente",
                        str(cursor.lastrowid)
                    )
                )

                msg = f"{quantity} articles vendus"

            # ------------------------------
            # FINANCES ET DEPENSES
            # ------------------------------

            elif kind == "expense":

                c.execute(
                    """
                    INSERT INTO expenses(
                        label, amount,
                        category, reference
                    )
                    VALUES (?,?,?,?)
                    """,
                    (
                        f["label"],
                        cents(f["amount"]),
                        f["category"],
                        f["reference"]
                    )
                )

                msg = "Dépense enregistrée"

            # ------------------------------
            # NOTES ET IDEES PARTAGEES
            # ------------------------------

            elif kind == "note":

                categories = [
                    "Note",
                    "Idée",
                    "Décision",
                    "Contenu",
                    "Blocage"
                ]

                if f["kind"] not in categories:
                    raise ValueError("Catégorie invalide.")

                c.execute(
                    """
                    INSERT INTO notes(kind,body,author)
                    VALUES (?,?,?)
                    """,
                    (
                        f["kind"],
                        f["body"],
                        user
                    )
                )

                msg = "Note partagée"

            else:
                abort(404)

            # ------------------------------
            # JOURNAL D'ACTIVITE
            # ------------------------------

            c.execute(
                """
                INSERT INTO activity(author,body)
                VALUES (?,?)
                """,
                (user, msg)
            )

        flash(msg)

    except (
        ValueError,
        InvalidOperation,
        AssertionError,
        sqlite3.IntegrityError,
        KeyError
    ) as error:

        flash(
            str(error)
            or "Données invalides ou opération déjà effectuée."
        )

    sections = {
        "task": "missions",
        "newtask": "missions",
        "product": "produits",
        "order": "commandes",
        "receive": "commandes",
        "sale": "ventes",
        "expense": "finances",
        "note": "notes"
    }

    return redirect(
        "/#" + sections.get(kind, "")
    )

# ==========================================
# DEMARRAGE DE VISION HOUSE
# ==========================================

if __name__ == "__main__":

    app.run(debug=False)
