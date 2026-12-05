# Add _verificar_google_token method to Juego class
with open(r'C:\\Users\\sa\\Desktop\\bingopiramide777\\web\\servidor.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Add helper method after the enlace_valido function
old_func = '''def enlace_valido(url: str) -> bool:
    \"\"\"Comprueba que el enlace sea web (http/https) y no algo raro (javascript:).\"\"\"
    if not re.match(r\"^https?://\", url, re.IGNORECASE):
        return False
    resto = re.sub(r\"^https?://\", \"\", url, flags=re.IGNORECASE)
    return bool(re.match(r\"^[^\\s/]+\\.[^\\s/]+\", resto))'''

new_func = '''def enlace_valido(url: str) -> bool:
    \"\"\"Comprueba que el enlace sea web (http/https) y no algo raro (javascript:).\"\"\"
    if not re.match(r\"^https?://\", url, re.IGNORECASE):
        return False
    resto = re.sub(r\"^https?://\", \"\", url, flags=re.IGNORECASE)
    return bool(re.match(r\"^[^\\s/]+\\.[^\\s/]+\", resto))


def _verificar_google_token(id_token: str) -> dict | None:
    \"\"\"Verifica un Google ID Token y devuelve la info del usuario.\"\"\"
    try:
        # Google's public keys endpoint
        url = \"https://www.googleapis.com/oauth2/v3/tokeninfo?id_token=\" + urllib.parse.quote(id_token)
        with urllib.request.urlopen(url, timeout=10) as r:
            data = json.loads(r.read().decode(\"utf-8\"))
        
        # Verificar que el token es para nuestra app (opcional - client_id)
        # client_id = os.environ.get(\"GOOGLE_CLIENT_ID\")
        # if client_id and data.get(\"aud\") != client_id:
        #     return None
        
        # Verificar que no ha expirado
        if int(data.get(\"exp\", 0)) < int(time.time()):
            return None
        
        return {
            \"email\": data.get(\"email\", \"\"),
            \"name\": data.get(\"name\", \"\"),
            \"picture\": data.get(\"picture\", \"\"),
            \"sub\": data.get(\"sub\", \"\"),
        }
    except Exception:
        return None'''

content = content.replace(old_func, new_func)

with open(r'C:\\Users\\sa\\Desktop\\bingopiramide777\\web\\servidor.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Google token verification added')