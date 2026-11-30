import sys
import os
sys.path.insert(0, r'C:\\Users\\sa\\Desktop\\bingopiramide777')

from nucleo.cargar_env import cargar_env
cargar_env()

from nucleo.almacen_pg import abrir_almacen
from nucleo.usuarios import Usuarios
import secrets

def limpiar_y_crear_admin():
    almacen = abrir_almacen()
    usuarios = Usuarios(almacen)
    
    # Eliminar admins viejos (desactivar)
    viejos = ['bingopiramide777@gmail.com', 'eliecerdepablos@gmail.com']
    for correo in viejos:
        u = usuarios.usuario(correo)
        if u:
            with almacen.transaccion() as con:
                con.execute('UPDATE usuarios SET activo=0, rol=? WHERE correo=?', ('jugador', correo))
            print(f'Desactivado: {correo}')
    
    # Crear nuevo admin
    nuevo = 'taktak.messenger@gmail.com'
    clave = 'admin123456'
    
    u = usuarios.usuario(nuevo)
    if u is None:
        usuarios.registrar(nuevo, clave, 'Admin Principal')
        almacen.cambiar_rol(nuevo, 'admin')
        usuarios.activar(nuevo, True)
        usuarios.marcar_verificado(nuevo)
        print(f'[OK] Admin CREADO: {nuevo}')
        print(f'    Clave: {clave}')
    else:
        if u.rol != 'admin':
            almacen.cambiar_rol(nuevo, 'admin')
        usuarios.cambiar_clave(nuevo, clave)
        usuarios.activar(nuevo, True)
        usuarios.marcar_verificado(nuevo)
        print(f'[OK] Admin ACTUALIZADO: {nuevo}')
    
    usuarios.asegurar_codigo_amigo(nuevo)
    usuarios.asegurar_codigo_invitacion(nuevo)

if __name__ == '__main__':
    limpiar_y_crear_admin()