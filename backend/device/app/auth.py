import os
import time
from typing import Annotated, Any
import httpx
from authlib.jose import JsonWebToken
from authlib.jose.errors import JoseError
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer
from pydantic import BaseModel, ConfigDict, Field

AUTH0_DOMAIN = os.getenv("DOMAIN")
AUTH0_AUDIENCE = os.getenv("AUDIENCE")
AUTH0_AUTHORIZATION_URL = f"{AUTH0_DOMAIN}/authorize"
AUTH0_TOKEN_URL = f"{AUTH0_DOMAIN}/oauth/token"
JWKS_TTL = 3600
JWT_ALGORITHMS = ["RS256"]

class Principal(BaseModel):
    model_config = ConfigDict(extra="allow")

    sub: str
    email: str | None = None
    scope: str = ""
    permissions: list[str] = Field(default_factory=list)
    roles: list[str] = Field(default_factory=list)
    claims: dict[str, Any] = Field(default_factory=dict)

token_auth_scheme = HTTPBearer()

class TokenVerifier:
    def __init__(
        self,
        domain: str,
        audience: str,
        algorithms: list[str] | None = None,
        jwks_ttl: int = 3600,
    ) -> None:
        self.domain = domain.rstrip("/")
        self.issuer = f"{self.domain}/"
        self.audience = audience
        self.algorithms = algorithms or ["RS256"]
        self.jwks_url = f"{self.domain}/.well-known/jwks.json"
        self.jwks_ttl = jwks_ttl

        self._jwt = JsonWebToken(self.algorithms)
        self._jwks_cache: dict[str, Any] | None = None
        self._jwks_cached_at: float = 0.0

    async def _get_jwks(self) -> dict[str, Any]:
        now = time.time()
        if self._jwks_cache is not None and (now - self._jwks_cached_at) < self.jwks_ttl:
            return self._jwks_cache

        async with httpx.AsyncClient() as client:
            response = await client.get(self.jwks_url, timeout=5)
        
        response.raise_for_status()

        jwks = response.json()
        if not isinstance(jwks, dict) or "keys" not in jwks:
            raise RuntimeError("Invalid JWKS response")

        self._jwks_cache = jwks
        self._jwks_cached_at = now
        return jwks

    async def verify_access_token(self, token: str) -> dict[str, Any]:
        jwks = await self._get_jwks()

        claims = self._jwt.decode(
            token,
            key=jwks,
            claims_options={
                "iss": {
                    "essential": True,
                    "value": self.issuer,
                },
                "aud": {
                    "essential": True,
                    "value": self.audience,
                },
                "sub": {
                    "essential": True,
                },
            }
        )

        # Validates exp and the configured claims above.
        claims.validate()

        payload = dict(claims)
        if "sub" not in payload or not isinstance(payload["sub"], str):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: missing subject",
                headers={"WWW-Authenticate": "Bearer"},
            )

        return payload


verifier = TokenVerifier(
    domain=AUTH0_DOMAIN,
    audience=AUTH0_AUDIENCE,
    algorithms=JWT_ALGORITHMS,
    jwks_ttl=JWKS_TTL,
)

async def get_current_user(
    token: str =  Depends(token_auth_scheme)
) -> Principal:
    try:
        payload = await verifier.verify_access_token(token.credentials)
    except JoseError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Token verification failed: {exc}",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Unable to fetch JWKS: {exc}",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=f"Token verification failed: {exc}",
        headers={"WWW-Authenticate": "Bearer"},
    ) from exc

    # {'iss': 'https://dev-1746pzzjyu67rigy.eu.auth0.com/', 'sub': 'OTnR9Gx7Vj8ZpYuGAqOrNlWQZTHNQK8V@clients', 'aud': 'https://api.dashcam', 'iat': 1773699128, 'exp': 1773785528, 'gty': 'client-credentials', 'azp': 'OTnR9Gx7Vj8ZpYuGAqOrNlWQZTHNQK8V'}

    return Principal(
        sub=payload["sub"],
        email=payload.get("email") if isinstance(payload.get("email"), str) else None,
        scope=payload.get("scope") if isinstance(payload.get("scope"), str) else "",
        permissions=sorted(payload.get("permissions", [])) if isinstance(payload.get("permissions"), list) else [],
        roles=sorted(payload.get("roles", [])) if isinstance(payload.get("roles"), list) else [],
        claims=payload,
    )

CurrentUser = Annotated[Principal, Depends(get_current_user)]
