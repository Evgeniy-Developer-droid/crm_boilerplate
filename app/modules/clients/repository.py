from app.core.repository import BaseRepository
from app.modules.clients.models import Client, Tag


class ClientRepository(BaseRepository[Client]):
    model = Client


class TagRepository(BaseRepository[Tag]):
    model = Tag
