import os
from datetime import date
from flask import Flask, request, redirect, url_for, flash, jsonify, render_template, abort
from flask_migrate import Migrate

from model import db, Todo


def create_app():
    app = Flask(__name__, instance_relative_config=True)

    # Basic config
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")
    os.makedirs(app.instance_path, exist_ok=True)
    db_path = os.path.join(app.instance_path, "app.db")
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{db_path}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # Init extensions
    db.init_app(app)
    Migrate(app, db)

    # Helpers
    def parse_date(value: str | None):
        if not value:
            return None
        value = value.strip()
        if not value:
            return None
        try:
            return date.fromisoformat(value)
        except ValueError:
            return None

    def get_todo(todo_id: int) -> Todo:
        todo = Todo.query.get(todo_id)
        if not todo:
            abort(404)
        return todo

    def json_error(msg: str, status: int = 400):
        return jsonify({"error": msg}), status

    # Web pages (templates)
    @app.get("/")
    def home():
        return redirect(url_for("todos_index"))

    @app.get("/todos")
    def todos_index():
        status = request.args.get("status", "all")
        q = (request.args.get("q") or "").strip()

        query = Todo.query

        if status == "active":
            query = query.filter(Todo.is_completed.is_(False))
        elif status == "completed":
            query = query.filter(Todo.is_completed.is_(True))

        if q:
            query = query.filter(Todo.title.ilike(f"%{q}%"))

        todos = query.order_by(Todo.is_completed.asc(), Todo.due_date.asc().nullslast(), Todo.created_at.desc()).all()

        return render_template("todos/index.html", todos=todos, status=status, q=q, today=date.today())

    @app.route("/todos/new", methods=["GET", "POST"])
    def todos_new():
        if request.method == "POST":
            title = (request.form.get("title") or "").strip()
            description = (request.form.get("description") or "").strip() or None
            due_date_str = (request.form.get("due_date") or "").strip()
            is_completed = request.form.get("is_completed") == "on"

            if not title:
                flash("Title is required.", "warning")
                return render_template("todos/new.html")

            due_date_val = parse_date(due_date_str)
            if due_date_str and not due_date_val:
                flash("Invalid due date. Use YYYY-MM-DD.", "warning")
                return render_template("todos/new.html")

            todo = Todo(
                title=title,
                description=description,
                due_date=due_date_val,
                is_completed=is_completed,
            )
            db.session.add(todo)
            db.session.commit()
            flash("Task created.", "success")
            return redirect(url_for("todos_index"))

        return render_template("todos/new.html")

    @app.get("/todos/<int:todo_id>")
    def todos_detail(todo_id: int):
        todo = get_todo(todo_id)
        return render_template("todos/detail.html", todo=todo)

    @app.route("/todos/<int:todo_id>/edit", methods=["GET", "POST"])
    def todos_edit(todo_id: int):
        todo = get_todo(todo_id)

        if request.method == "POST":
            title = (request.form.get("title") or "").strip()
            description = (request.form.get("description") or "").strip() or None
            due_date_str = (request.form.get("due_date") or "").strip()
            is_completed = request.form.get("is_completed") == "on"

            if not title:
                flash("Title is required.", "warning")
                return render_template("todos/edit.html", todo=todo)

            due_date_val = parse_date(due_date_str)
            if due_date_str and not due_date_val:
                flash("Invalid due date. Use YYYY-MM-DD.", "warning")
                return render_template("todos/edit.html", todo=todo)

            todo.title = title
            todo.description = description
            todo.due_date = due_date_val
            todo.is_completed = is_completed

            db.session.commit()
            flash("Task updated.", "success")
            return redirect(url_for("todos_index"))

        return render_template("todos/edit.html", todo=todo)

    @app.post("/todos/<int:todo_id>/delete")
    def todos_delete(todo_id: int):
        todo = get_todo(todo_id)
        db.session.delete(todo)
        db.session.commit()
        flash("Task deleted.", "warning")
        return redirect(url_for("todos_index"))

    @app.post("/todos/<int:todo_id>/toggle")
    def todos_toggle(todo_id: int):
        todo = get_todo(todo_id)
        todo.is_completed = not todo.is_completed
        db.session.commit()
        return redirect(url_for("todos_index", status=request.args.get("status", "all"), q=request.args.get("q", "")))

    # JSON API endpoints
    @app.get("/api/todos")
    def api_list_todos():
        todos = Todo.query.order_by(Todo.created_at.desc()).all()
        return jsonify([t.to_dict() for t in todos])

    @app.post("/api/todos")
    def api_create_todo():
        data = request.get_json(silent=True) or {}
        title = (data.get("title") or "").strip()
        if not title:
            return json_error("title is required", 400)

        due_date_val = parse_date(data.get("due_date"))
        if data.get("due_date") and not due_date_val:
            return json_error("due_date must be YYYY-MM-DD", 400)

        todo = Todo(
            title=title,
            description=(data.get("description") or None),
            due_date=due_date_val,
            is_completed=bool(data.get("is_completed", False)),
        )
        db.session.add(todo)
        db.session.commit()
        return jsonify(todo.to_dict()), 201

    @app.get("/api/todos/<int:todo_id>")
    def api_get_todo(todo_id: int):
        todo = Todo.query.get(todo_id)
        if not todo:
            return json_error("not found", 404)
        return jsonify(todo.to_dict())

    @app.route("/api/todos/<int:todo_id>", methods=["PUT", "PATCH"])
    def api_update_todo(todo_id: int):
        todo = Todo.query.get(todo_id)
        if not todo:
            return json_error("not found", 404)

        data = request.get_json(silent=True) or {}

        if "title" in data:
            title = (data.get("title") or "").strip()
            if not title:
                return json_error("title cannot be empty", 400)
            todo.title = title

        if "description" in data:
            todo.description = data.get("description") or None

        if "due_date" in data:
            due_date_val = parse_date(data.get("due_date"))
            if data.get("due_date") and not due_date_val:
                return json_error("due_date must be YYYY-MM-DD", 400)
            todo.due_date = due_date_val

        if "is_completed" in data:
            todo.is_completed = bool(data.get("is_completed"))

        db.session.commit()
        return jsonify(todo.to_dict())

    @app.delete("/api/todos/<int:todo_id>")
    def api_delete_todo(todo_id: int):
        todo = Todo.query.get(todo_id)
        if not todo:
            return json_error("not found", 404)
        db.session.delete(todo)
        db.session.commit()
        return jsonify({"deleted": True})

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
