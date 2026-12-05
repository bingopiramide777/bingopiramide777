with open(r"C:\Users\sa\Desktop\bingopiramide777\render.yaml", "r", encoding="utf-8") as f:
    content = f.read()

old = "    preDeployCommand: python scripts/recrear_admin.py --todas"
new = "    preDeployCommand: python scripts/reset_admins.py"

content = content.replace(old, new)

with open(r"C:\Users\sa\Desktop\bingopiramide777\render.yaml", "w", encoding="utf-8") as f:
    f.write(content)

print("Updated render.yaml")