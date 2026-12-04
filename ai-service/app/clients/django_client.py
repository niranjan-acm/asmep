import httpx

from app.config import settings


class DjangoClient:
    """Calls the Django API AS THE LOGGED-IN USER (forwarded bearer token).
    The chatbot never touches the database, so RBAC, tenancy and audit always apply."""

    def __init__(self, bearer_token: str):
        self._http = httpx.AsyncClient(
            base_url=settings.django_base_url,
            headers={"Authorization": f"Bearer {bearer_token}"},
            timeout=15.0,
        )

    async def get(self, path: str, **params):
        res = await self._http.get(path, params=params)
        res.raise_for_status()
        return res.json()

    async def post(self, path: str, json: dict):
        res = await self._http.post(path, json=json)
        res.raise_for_status()
        return res.json()

    async def aclose(self) -> None:
        await self._http.aclose()
