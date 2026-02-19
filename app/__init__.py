from flask import Flask
from .extensions import db, socketio
from .routes import main
from config import Config

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    socketio.init_app(app)

    app.register_blueprint(main)
    from . import models


    with app.app_context():
        db.create_all()

    return app
