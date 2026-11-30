import sys
import os
sys.path.insert(0, r'C:\\Users\\sa\\Desktop\\bingopiramide777')

from nucleo.cargar_env import cargar_env
cargar_env()

from nucleo.almacen_pg import abrir_almacen
from nucleo.usuarios import Usuarios
from nucleo.salas import Salas
import secrets

def recrear_admin(correo: str, clave: str = '', nombre: str = '') -> dict:
    '''Recrea o restablece una cuenta de administrador.'''
    almacen = abrir_almacen()
    usuarios = Usuarios(almacen)
    salas = Salas(almacen, usuarios=usuarios, anfitrion_casa=correo)
    
    u = usuarios.usuario(correo)
    generada = False
    clave_final = clave
    
    if u is None:
        if not clave:
            clave_final = 'Pepa-' + secrets.token_hex(3)
            generada = True
        usuarios.registrar(correo, clave_final, nombre or correo)
        almacen.cambiar_rol(correo, 'admin')
        usuarios.activar(correo, True)
        usuarios.marcar_verificado(correo)
        print('[OK] Cuenta ADMIN CREADA: ' + correo)
    else:
        if u.rol != 'admin':
            almacen.cambiar_rol(correo, 'admin')
        if clave_final:
            usuarios.cambiar_clave(correo, clave_final)
        usuarios.activar(correo, True)
        usuarios.marcar_verificado(correo)
        print('[OK] Cuenta ADMIN RESTABLECIDA: ' + correo)
    
    usuarios.asegurar_codigo_amigo(correo)
    usuarios.asegurar_codigo_invitacion(correo)
    
    if generada:
        print('  Clave generada: ' + clave_final)
        print('  ATENCION: GUARDA LA CLAVE AHORA - no se vuelve a mostrar')
    
    return {'correo': correo, 'clave': clave_final if generada else '***', 'creada': generada}

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Recrear cuentas de administrador')
    parser.add_argument('--correo', required=False, help='Correo del administrador')
    parser.add_argument('--clave', default='', help='Clave (vacio = generar automatica)')
    parser.add_argument('--nombre', default='', help='Nombre del administrador')
    parser.add_argument('--todas', action='store_true', help='Recrear todas las admins de .env')
    args = parser.parse_args()
    
    if args.todas:
        from nucleo.cargar_env import cargar_env
        cargar_env()
        import os
        principales = [
            (os.environ.get('BINGO_ADMIN_EMAIL', 'bingopiramide777@gmail.com'), 
             os.environ.get('BINGO_ADMIN_CLAVE', '')),
            (os.environ.get('BINGO_ADMIN_EMAIL2', ''), 
             os.environ.get('BINGO_ADMIN_CLAVE2', '')),
            (os.environ.get('BINGO_ADMIN_EMAIL3', ''), 
             os.environ.get('BINGO_ADMIN_CLAVE3', '')),
        ]
        for correo, clave in principales:
            if correo:
                recrear_admin(correo.strip().lower(), clave, '')
    else:
        if not args.correo:
            parser.error('--correo es requerido salvo con --todas')
        recrear_admin(args.correo.strip().lower(), args.clave, args.nombre)