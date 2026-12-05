# Scripts de Administración - Bingo Pirámide 777

## 1. Recrear Cuentas de Administrador

### Script: scripts/recrear_admin.py

**Uso básico:**
`ash
# Crear/restablecer un admin específico
python scripts/recrear_admin.py --correo "admin@ejemplo.com" --clave "mipassword123"

# Generar clave automática (mínimo 8 caracteres)
python scripts/recrear_admin.py --correo "admin@ejemplo.com"

# Recrear TODOS los admins definidos en .env
python scripts/recrear_admin.py --todas
`

**Parámetros:**
- --correo - Email del administrador (requerido salvo con --todas)
- --clave - Contraseña (vacío = genera una automática tipo 'Pepa-xxxxxx')
- --nombre - Nombre del admin (opcional)
- --todas - Recrea las 3 cuentas admin del .env (BINGO_ADMIN_EMAIL, _EMAIL2, _EMAIL3)

**Ejemplo salida:**
`
[OK] Cuenta ADMIN CREADA: bingopiramide777@gmail.com
  Clave generada: Pepa-e911c6
  ATENCION: GUARDA LA CLAVE AHORA - no se vuelve a mostrar
`

---

## 2. Servidor Persistente (No se cierra al apagar el teléfono)

### Opción A: Script PowerShell (Recomendado)
servidor_service.ps1

`powershell
# Modo simple - ejecuta en background
.\servidor_service.ps1

# Instalar como servicio Windows (requiere NSSM)
.\servidor_service.ps1 -InstallService

# Iniciar/Detener servicio
.\servidor_service.ps1 -StartService
.\servidor_service.ps1 -StopService

# Desinstalar servicio
.\servidor_service.ps1 -RemoveService
`

**Requisitos para servicio:**
- Instalar NSSM: https://nssm.cc/download
- Extraer a C:\Program Files\NSSM\

### Opción B: Batch simple
iniciar_servidor.bat
- Doble clic para ejecutar
- Agregar al Inicio de Windows para auto-arranque

### Opción C: PM2 (si tienes Node.js)
`ash
npm install -g pm2
pm2 start python --name bingo777 -- -m web.servidor
pm2 startup
pm2 save
`

---

## 3. Ver/Ocultar Contraseñas (Ojito 👁️)

**Ya implementado en el panel de administración:**

- En cualquier campo 	ype="password" aparece un botón 👁️
- Click para mostrar/ocultar la contraseña
- Funciona en:
  - Login de administración
  - Formularios de restablecer clave
  - Crear/editar usuarios
  - Cualquier input password del panel

**CSS relevante** (estilos.css líneas 1726-1755):
`css
.campo-clave { position: relative; display: flex; }
.campo-clave input { padding-right: 2.8rem; }
.ojo-clave { position: absolute; right: .45rem; top: 50%; ... }
`

---

## Variables de Entorno (.env) para Admins

`env
# Admin principal
BINGO_ADMIN_EMAIL=bingopiramide777@gmail.com
BINGO_ADMIN_CLAVE=mipassword123

# Admin secundario (opcional)
BINGO_ADMIN_EMAIL2=otro@admin.com
BINGO_ADMIN_CLAVE2=otrapassword

# Admin terciario (opcional)
BINGO_ADMIN_EMAIL3=tercero@admin.com
BINGO_ADMIN_CLAVE3=tercerapassword
`

---

## Logs del Servidor

Se guardan en logs/:
- servidor_YYYYMMDD_HHMMSS.log - Salida estándar
- servidor_error.log - Errores

---

## Resumen Rápido

| Acción | Comando |
|--------|---------|
| Recrear admin principal | python scripts/recrear_admin.py --todas |
| Iniciar servidor persistente | .\servidor_service.ps1 |
| Instalar como servicio | .\servidor_service.ps1 -InstallService |
| Ver logs | 	ype logs\servidor_*.log |

---

*Generado automáticamente - Bingo Pirámide 777*