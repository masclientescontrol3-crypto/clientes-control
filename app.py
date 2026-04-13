from flask import Flask, render_template, request, redirect, session
from database import get_connection
from datetime import datetime

app = Flask(__name__)
app.secret_key = "12345"

# -------------------------------
# LOGIN
# -------------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        usuario = request.form["usuario"]
        password = request.form["password"]

        if usuario == "admin" and password == "admin123":
            session["user"] = usuario
            return redirect("/")
        else:
            return "Usuario o contraseña incorrectos"

    return render_template("login.html")

# -------------------------------
# LOGOUT
# -------------------------------
@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/login")

# -------------------------------
# HOME
# -------------------------------
@app.route("/")
def home():
    if "user" not in session:
        return redirect("/login")
    return render_template("index.html")

# -------------------------------
# LISTADO
# -------------------------------
@app.route("/listado")
def listado():
    if "user" not in session:
        return redirect("/login")

    conn = get_connection()
    clientes = conn.execute("""
        SELECT * FROM clientes
        ORDER BY nombre ASC
    """).fetchall()
    conn.close()

    return render_template("listado.html", clientes=clientes)

# -------------------------------
# MASTER CLIENTES
# -------------------------------
@app.route("/master", methods=["GET", "POST"])
def master_clientes():
    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":
        nombre = request.form["nombre"].strip()

        if not nombre:
            return "Error: El nombre es obligatorio"

        data = (
            nombre,
            request.form["empresa"],
            request.form["puesto"],
            request.form["direccion"],
            request.form["colonia"],
            request.form["municipio"],
            request.form["estado"],
            request.form["area_tratar"],
            request.form["telefono1"],
            request.form["email1"]
        )

        conn = get_connection()
        conn.execute("""
            INSERT INTO clientes 
            (nombre, empresa, puesto, direccion, colonia, municipio, estado, area_tratar, telefono1, email1)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, data)
        conn.commit()
        conn.close()

        return redirect("/listado")

    return render_template("master_clientes.html")

# -------------------------------
# EDITAR CLIENTE
# -------------------------------
@app.route("/editar/<int:id>", methods=["GET", "POST"])
def editar(id):
    if "user" not in session:
        return redirect("/login")

    conn = get_connection()

    if request.method == "POST":
        nombre = request.form["nombre"].strip()

        if not nombre:
            return "Error: El nombre es obligatorio"

        data = (
            nombre,
            request.form["empresa"],
            request.form["puesto"],
            request.form["direccion"],
            request.form["colonia"],
            request.form["municipio"],
            request.form["estado"],
            request.form["area_tratar"],
            request.form["telefono1"],
            request.form["email1"],
            id
        )

        conn.execute("""
            UPDATE clientes SET
            nombre=?, empresa=?, puesto=?, direccion=?, colonia=?, municipio=?, estado=?, area_tratar=?, telefono1=?, email1=?
            WHERE id=?
        """, data)
        conn.commit()
        conn.close()

        return redirect("/listado")

    cliente = conn.execute("SELECT * FROM clientes WHERE id=?", (id,)).fetchone()
    conn.close()

    return render_template("editar.html", cliente=cliente)

# -------------------------------
# ELIMINAR CLIENTE
# -------------------------------
@app.route("/eliminar/<int:id>")
def eliminar(id):
    if "user" not in session:
        return redirect("/login")

    conn = get_connection()

    conn.execute("DELETE FROM seguimiento WHERE cliente_id=?", (id,))
    conn.execute("DELETE FROM clientes WHERE id=?", (id,))

    conn.commit()
    conn.close()

    return redirect("/listado")

# -------------------------------
# SEGUIMIENTO
# -------------------------------
@app.route("/seguimiento", methods=["GET", "POST"])
def seguimiento():
    if "user" not in session:
        return redirect("/login")

    conn = get_connection()

    clientes = conn.execute("""
        SELECT id, nombre, empresa, direccion, area_tratar FROM clientes
        ORDER BY nombre ASC
    """).fetchall()

    cliente_id = request.args.get("cliente_id")
    origen = request.args.get("origen")

    if request.method == "POST":
        accion_tipo = request.form.get("accion_tipo")
        cliente_id = request.form.get("cliente_id")
        seguimiento_id = request.form.get("seguimiento_id")

        if accion_tipo == "guardar":
            conn.execute("""
                INSERT INTO seguimiento 
                (cliente_id, fecha, accion, reaccion, proximo_paso, fecha_proximo_paso)
                VALUES (?, datetime('now'), ?, ?, ?, ?)
            """, (
                cliente_id,
                request.form["accion"],
                request.form["reaccion"],
                request.form["proximo_paso"],
                request.form["fecha_proximo_paso"]
            ))

        elif accion_tipo == "modificar" and seguimiento_id:
            conn.execute("""
                UPDATE seguimiento SET
                accion=?, reaccion=?, proximo_paso=?, fecha_proximo_paso=?
                WHERE id=?
            """, (
                request.form["accion"],
                request.form["reaccion"],
                request.form["proximo_paso"],
                request.form["fecha_proximo_paso"],
                seguimiento_id
            ))

        elif accion_tipo == "eliminar" and seguimiento_id:
            conn.execute("DELETE FROM seguimiento WHERE id=?", (seguimiento_id,))

        conn.commit()
        return redirect(f"/seguimiento?cliente_id={cliente_id}&origen={origen}")

    seguimiento = []
    if cliente_id:
        seguimiento = conn.execute("""
            SELECT * FROM seguimiento
            WHERE cliente_id=?
            ORDER BY fecha_proximo_paso DESC
        """, (cliente_id,)).fetchall()

    conn.close()

    return render_template("seguimiento.html",
                           clientes=clientes,
                           seguimiento=seguimiento,
                           cliente_id=cliente_id,
                           origen=origen)

# -------------------------------
# REPORTE
# -------------------------------
@app.route("/reporte", methods=["GET", "POST"])
def reporte():
    if "user" not in session:
        return redirect("/login")

    conn = get_connection()
    resultados = []

    if request.method == "POST":
        fecha_inicio = request.form["fecha_inicio"]
        fecha_fin = request.form["fecha_fin"]

        resultados = conn.execute("""
            SELECT c.id, c.nombre, c.empresa, c.direccion, c.area_tratar,
                   s.accion, s.proximo_paso, s.fecha_proximo_paso
            FROM seguimiento s
            JOIN clientes c ON s.cliente_id = c.id
            WHERE date(s.fecha_proximo_paso) BETWEEN date(?) AND date(?)
            ORDER BY s.fecha_proximo_paso DESC
        """, (fecha_inicio, fecha_fin)).fetchall()

    conn.close()

    return render_template("reporte.html", resultados=resultados)

# -------------------------------
# ESTADO CLIENTES
# -------------------------------
@app.route("/estado_clientes")
def estado_clientes():
    if "user" not in session:
        return redirect("/login")

    conn = get_connection()

    clientes = conn.execute("""
        SELECT c.id, c.nombre, c.empresa, c.direccion, c.area_tratar,
               MAX(s.fecha_proximo_paso) as ultima_fecha
        FROM clientes c
        LEFT JOIN seguimiento s ON c.id = s.cliente_id
        GROUP BY c.id
        ORDER BY c.nombre ASC
    """).fetchall()

    conn.close()

    hoy = datetime.now().strftime("%Y-%m-%d")

    total = len(clientes)
    atrasados = 0

    for c in clientes:
        if not c["ultima_fecha"] or c["ultima_fecha"] < hoy:
            atrasados += 1

    porcentaje = round((atrasados / total) * 100, 2) if total > 0 else 0

    return render_template("estado_clientes.html",
                           clientes=clientes,
                           hoy=hoy,
                           total=total,
                           atrasados=atrasados,
                           porcentaje=porcentaje)

# -------------------------------
# RUN (🔥 ESTE ES EL CAMBIO)
# -------------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)