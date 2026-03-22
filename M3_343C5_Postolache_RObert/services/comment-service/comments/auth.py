from functools import wraps
from rest_framework.response import Response
from keycloak import KeycloakOpenID
from django.conf import settings

# COnectam la Keycloak
keycloak_openid = KeycloakOpenID(
    server_url=settings.KEYCLOAK_SERVER_URL,
    client_id=settings.KEYCLOAK_CLIENT_ID,
    realm_name=settings.KEYCLOAK_REALM,
    client_secret_key=settings.KEYCLOAK_CLIENT_SECRET
)

def verify_token(token):
    try:
        # Verificam token-ul JWT folosind cheia publica de la Keycloak
        KEYCLOAK_PUBLIC_KEY = "-----BEGIN PUBLIC KEY-----\n" + \
            keycloak_openid.public_key() + \
            "\n-----END PUBLIC KEY-----"

        return keycloak_openid.decode_token(
            token,
            key=KEYCLOAK_PUBLIC_KEY,
            options={"verify_signature": True, "verify_aud": False, "verify_exp": True}
        )
    except Exception as e:
        raise Exception(f'Token invalid: {str(e)}')

def require_auth(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        # Cautam token-ul in header-ul Authorization
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return Response({'error': 'Trebuie să fii logat! (Lipsă Token)'}, status=401)

        token = auth_header.split(' ')[1]
        try:
            # Daca token-ul e bun, punem info despre user in request
            request.user_info = verify_token(token)
            return view_func(request, *args, **kwargs)
        except Exception as e:
            return Response({'error': f'Acces neautorizat: {str(e)}'}, status=401)
    return wrapper