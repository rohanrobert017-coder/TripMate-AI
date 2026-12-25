"""
TripMate AI - Flask Starter Application

Run locally inside your activated virtual environment:
    python app.py

Then open http://127.0.0.1:5000 in your browser.
"""

from flask import Flask, jsonify, render_template
from flask_cors import CORS

from agents import PLANNED_AGENTS
from agents.coordinator import CoordinatorAgent
from config import BaseConfig, get_config
from routes.trip_routes import trip_bp
from utils.api_config import format_api_key_messages, validate_api_keys


def create_app(config_class: type[BaseConfig] | None = None) -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(__name__)

    # Load configuration class (defaults to FLASK_ENV in .env or 'development')
    selected_config = config_class or get_config()
    app.config.from_object(selected_config)

    # Enable CORS for configured origins so API endpoints work with web clients
    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})

    # Ensure core directories exist without overwriting any existing files
    app.config["DATA_DIR"].mkdir(parents=True, exist_ok=True)
    app.config["MODELS_DIR"].mkdir(parents=True, exist_ok=True)

    # Validate external API keys safely (non-fatal warnings only; never logs key values)
    api_key_report = validate_api_keys(
        values_override={
            "GEMINI_API_KEY": app.config["GEMINI_API_KEY"],
            "OPENWEATHER_API_KEY": app.config["OPENWEATHER_API_KEY"],
        },
        load_env=False,
    )
    app.extensions["api_key_report"] = api_key_report
    if not app.config["TESTING"]:
        for line in format_api_key_messages(api_key_report):
            if "[WARN]" in line:
                app.logger.warning(line.strip())

    # Initialize the multi-agent Coordinator and register Flask Blueprint routes
    app.extensions["coordinator"] = CoordinatorAgent(
        data_dir=app.config["DATA_DIR"],
        models_dir=app.config["MODELS_DIR"],
        openweather_api_key=app.config["OPENWEATHER_API_KEY"],
        default_days=app.config["DEFAULT_TRIP_DAYS"],
        default_currency=app.config["DEFAULT_CURRENCY"],
        max_recommendations=app.config["MAX_RECOMMENDATIONS"],
    )
    app.register_blueprint(trip_bp)

    @app.get("/")
    def home():
        """Render the TripMate AI starter dashboard."""
        return render_template(
            "index.html",
            app_name=app.config["APP_NAME"],
            app_version=app.config["APP_VERSION"],
            app_tagline=app.config["APP_TAGLINE"],
            env_name=app.config["ENV_NAME"],
            agents=PLANNED_AGENTS,
        )

    @app.get("/api/health")
    def health_check():
        """Confirm the Flask server is running and responsive."""
        return jsonify(
            {
                "status": "ok",
                "app": app.config["APP_NAME"],
                "version": app.config["APP_VERSION"],
                "environment": app.config["ENV_NAME"],
            }
        )

    @app.get("/api/config-status")
    def config_status():
        """Return safe, non-secret configuration details and API key flags."""
        return jsonify(
            {
                "app": app.config["APP_NAME"],
                "environment": app.config["ENV_NAME"],
                "debug": app.config["DEBUG"],
                "defaults": {
                    "currency": app.config["DEFAULT_CURRENCY"],
                    "trip_days": app.config["DEFAULT_TRIP_DAYS"],
                    "max_recommendations": app.config["MAX_RECOMMENDATIONS"],
                },
                "directories": {
                    "data_dir_exists": app.config["DATA_DIR"].exists(),
                    "models_dir_exists": app.config["MODELS_DIR"].exists(),
                },
                "integrations_configured": selected_config.get_integration_status(),
                "api_key_validation": app.extensions["api_key_report"],
                "planned_agents": len(PLANNED_AGENTS),
            }
        )

    @app.get("/api/agents")
    def list_agents():
        """List the planned multi-agent modules and their roles."""
        return jsonify({"agents": PLANNED_AGENTS})

    return app


app = create_app()


if __name__ == "__main__":
    app.run(
        host=app.config["HOST"],
        port=app.config["PORT"],
        debug=app.config["DEBUG"],
    )
