with open(r"C:\Users\sa\Desktop\bingopiramide777\render.yaml", "r", encoding="utf-8") as f:
    content = f.read()

old = """services:
  - type: web
    name: bingopiramide777
    runtime: python
    plan: free
    buildCommand: ""
    startCommand: python3 -m web.servidor"""

new = """services:
  - type: web
    name: bingopiramide777
    runtime: python
    plan: free
    buildCommand: ""
    startCommand: python -m web.servidor
    preDeployCommand: python scripts/recrear_admin.py --todas"""

content = content.replace(old, new)

# Add Supabase and Google OAuth env vars before the disk section
old_disk = """    disk:
      name: datos
      mountPath: /var/data
      sizeGB: 1"""

new_env = """      - key: GEMINI_API_KEY
        sync: false
      - key: IA_PROVEEDOR
        value: gemini
      - key: GOOGLE_CLIENT_ID
        sync: false
      - key: GOOGLE_CLIENT_SECRET
        sync: false
      - key: SUPABASE_URL
        sync: false
      - key: SUPABASE_ANON_KEY
        sync: false
      - key: SUPABASE_SERVICE_ROLE_KEY
        sync: false
    disk:
      name: datos
      mountPath: /var/data
      sizeGB: 1"""

content = content.replace(old_disk, new_env)

with open(r"C:\Users\sa\Desktop\bingopiramide777\render.yaml", "w", encoding="utf-8") as f:
    f.write(content)

print("Updated render.yaml")