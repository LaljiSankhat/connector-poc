from src.apps.oauth.controllers.oauth import oauth_router
from src.apps.oauth.controllers.custom_oauth_server import custom_oauth_router

__all__ = ["oauth_router", "custom_oauth_router"]
