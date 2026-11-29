import os
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from flask_cors import CORS

from config import Config
from routes.research import research_bp

# Load environment variables from .env file (if present)
load_dotenv()


def create_app():
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_object(Config)

    cors_origins = os.getenv("CORS_ORIGINS", "*").strip() or "*"
    CORS(app, resources={r"/api/*": {"origins": cors_origins}})

    # Register API blueprints
    app.register_blueprint(research_bp)

    @app.route("/")
    def home():
        """Render the ResearchMate dashboard homepage."""
        return render_template("index.html")

    @app.errorhandler(404)
    def handle_not_found(error):
        if request.path.startswith("/api/"):
            return jsonify({"status": "error", "error": "API endpoint not found."}), 404
        return render_template("index.html"), 404

    @app.errorhandler(500)
    def handle_server_error(error):
        if request.path.startswith("/api/"):
            return jsonify({"status": "error", "error": "Internal server error."}), 500
        return "Internal Server Error", 500

    return app


app = create_app()


if __name__ == "__main__":
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "5000"))
    app.run(host=host, port=port, debug=app.config["DEBUG"])
